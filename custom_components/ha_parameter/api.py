"""Async API client for ParaMeter."""

from __future__ import annotations

import base64
import datetime
import hashlib
import html
import json
import re
import secrets
import urllib.parse
from http.cookies import SimpleCookie
from typing import Any

import aiohttp

from .const import (
    ENERGY_BASE,
    EWSAUTH_BASE,
    OIDC_AUTH_URL,
    OIDC_CLIENT_ID,
    OIDC_TOKEN_URL,
    REALESTATE_BASE,
    REDIRECT_URI,
    REQUEST_TIMEOUT,
)


class ParaMeterApiError(Exception):
    """Raised when an API or network error occurs."""


class ParaMeterAuthError(ParaMeterApiError):
    """Raised when authentication fails."""


def _decode_jwt_sub(token: str) -> str:
    """Extract the `sub` claim from a JWT access token without external libraries."""
    parts = token.split(".")
    if len(parts) < 2:
        raise ParaMeterAuthError("Malformed access token.")
    payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
    claims: dict[str, Any] = json.loads(base64.urlsafe_b64decode(payload_b64).decode("utf-8"))
    sub = claims.get("sub")
    if not isinstance(sub, str) or not sub:
        raise ParaMeterAuthError("Access token missing subject claim.")
    return sub


def _extract_cookie_header(headers: Any) -> str:
    """Build a Cookie request header from Set-Cookie response headers."""
    jar: SimpleCookie = SimpleCookie()
    for raw_cookie in headers.getall("Set-Cookie", []):
        jar.load(raw_cookie)
    return "; ".join(f"{name}={morsel.value}" for name, morsel in jar.items())


def _parse_eed_response(
    eed_list: list[dict[str, Any]],
    *,
    reading_date: str,
    tenant_unit_id: str,
    real_estate_id: str,
    area: int,
    real_estate: dict[str, Any],
) -> dict[str, Any]:
    """Parse raw EED API response into structured category and meter data."""
    address = real_estate.get("address") or {}
    streets = address.get("streets") or []
    if streets:
        street_name = streets[0].get("streetName", "")
        house_number = streets[0].get("houseNumber", "")
        street_label = f"{street_name} {house_number}".strip()
    else:
        street_label = tenant_unit_id

    result: dict[str, Any] = {
        "updated_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "reading_date": reading_date,
        "tenant_unit_id": tenant_unit_id,
        "real_estate_id": real_estate_id,
        "area": area,
        "unit_label": street_label or "Unit",
        "address": address,
        "categories": {},
        "meters": {},
    }

    for item in eed_list:
        cost_type = str(item.get("costType", "UNKNOWN")).lower()
        current = item.get("currentConsumptionPeriod") or {}
        last_month = item.get("lastMonthConsumptionPeriod") or {}
        summaries = current.get("deviceConsumptionSummaries") or []
        lm_summaries = last_month.get("deviceConsumptionSummaries") or []

        total_consumption = summaries[0].get("consumption", 0.0) if summaries else 0.0
        total_kwh = summaries[0].get("consumptionAsKwh", 0.0) if summaries else 0.0
        lm_consumption = lm_summaries[0].get("consumption", 0.0) if lm_summaries else 0.0
        lm_kwh = lm_summaries[0].get("consumptionAsKwh", 0.0) if lm_summaries else 0.0

        result["categories"][cost_type] = {
            "consumption": total_consumption,
            "consumption_kwh": total_kwh,
            "last_month_consumption": lm_consumption,
            "last_month_consumption_kwh": lm_kwh,
            "average_consumption": item.get("averageConsumption"),
            "calculated_date": current.get("calculatedDate"),
        }

        lm_by_dev = {
            d.get("deviceNumber"): d
            for d in (last_month.get("deviceConsumptions") or [])
            if d.get("deviceNumber")
        }

        for dev in current.get("deviceConsumptions") or []:
            dev_num = dev.get("deviceNumber")
            if not dev_num:
                continue
            energy = dev.get("energyBaseCalculation") or {}
            formula = energy.get("consumptionKwhFormula") or {}
            begin_est = energy.get("periodBeginEstimatedReadingValue") or {}
            end_est = energy.get("periodEndEstimatedReadingValue") or {}

            lm_dev = lm_by_dev.get(dev_num, {})
            lm_energy = lm_dev.get("energyBaseCalculation") or {}
            lm_formula = lm_energy.get("consumptionKwhFormula") or {}

            result["meters"][dev_num] = {
                "cost_type": cost_type,
                "device_type": dev.get("deviceType"),
                "room": dev.get("roomType"),
                "room_name": dev.get("roomName"),
                "period_begin_value": dev.get("periodBeginValue"),
                "period_end_value": dev.get("periodEndValue"),
                "begin_date": begin_est.get("readingDate"),
                "end_date": end_est.get("readingDate"),
                "consumption": formula.get("consumption", 0.0),
                "consumption_kwh": formula.get("consumptionAsKwh", 0.0),
                "percent_share": dev.get("percentShare", 0),
                "last_month_end_value": lm_dev.get("periodEndValue"),
                "last_month_consumption": lm_formula.get("consumption"),
                "last_month_consumption_kwh": lm_formula.get("consumptionAsKwh"),
            }

    return result


class ParaMeterApiClient:
    """Async client for ParaMeter."""

    def __init__(self, session: aiohttp.ClientSession, username: str, password: str) -> None:
        self._session = session
        self._username = username
        self._password = password

    async def async_get_access_token(self) -> str:
        """Perform OIDC Authorization Code + PKCE login using the shared session."""
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
        code_challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )
        state = secrets.token_urlsafe(16)

        auth_params = urllib.parse.urlencode(
            {
                "client_id": OIDC_CLIENT_ID,
                "redirect_uri": REDIRECT_URI,
                "response_type": "code",
                "scope": "openid",
                "state": state,
                "code_challenge": code_challenge,
                "code_challenge_method": "S256",
            }
        )
        auth_url = f"{OIDC_AUTH_URL}?{auth_params}"
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)

        try:
            async with self._session.get(auth_url, timeout=timeout) as resp:
                if resp.status >= 400:
                    raise ParaMeterApiError(f"Auth page returned HTTP {resp.status}")
                login_html = await resp.text()
                cookie_header = _extract_cookie_header(resp.headers)
        except aiohttp.ClientError as err:
            raise ParaMeterApiError(f"Connection error reaching login page: {err}") from err

        match = re.search(
            r'<form[^>]+action="([^"]+login-actions/authenticate[^"]+)"',
            login_html,
        )
        if not match:
            raise ParaMeterApiError("Could not find login form.")
        action_url = html.unescape(match.group(1))

        form_data = {
            "username": self._username,
            "password": self._password,
            "credentialId": "",
        }
        post_headers: dict[str, str] = {}
        if cookie_header:
            post_headers["Cookie"] = cookie_header

        try:
            async with self._session.post(
                action_url,
                data=form_data,
                headers=post_headers,
                allow_redirects=False,
                timeout=timeout,
            ) as resp:
                if resp.status not in (301, 302, 303, 307, 308):
                    raise ParaMeterAuthError("Invalid email or password.")
                location = resp.headers.get("Location", "")
        except aiohttp.ClientError as err:
            raise ParaMeterApiError(f"Connection error submitting login: {err}") from err

        qs = urllib.parse.parse_qs(urllib.parse.urlparse(location).query)
        if "code" not in qs:
            raise ParaMeterAuthError("Authorization code missing in redirect (check credentials).")

        tok_data = {
            "grant_type": "authorization_code",
            "client_id": OIDC_CLIENT_ID,
            "code": qs["code"][0],
            "redirect_uri": REDIRECT_URI,
            "code_verifier": code_verifier,
        }

        try:
            async with self._session.post(
                OIDC_TOKEN_URL,
                data=tok_data,
                timeout=timeout,
            ) as resp:
                if resp.status >= 400:
                    raise ParaMeterAuthError(f"Token exchange failed (HTTP {resp.status})")
                token_json: dict[str, Any] = await resp.json()
                access_token = token_json.get("access_token")
                if not isinstance(access_token, str) or not access_token:
                    raise ParaMeterAuthError("Token response missing access_token.")
                return access_token
        except aiohttp.ClientError as err:
            raise ParaMeterApiError(f"Connection error exchanging token: {err}") from err

    async def _api_request(
        self,
        url: str,
        token: str,
        area: str | int,
        method: str = "GET",
        payload: dict[str, Any] | None = None,
    ) -> Any:
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Area": str(area),
        }
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        try:
            async with self._session.request(
                method,
                url,
                headers=headers,
                json=payload,
                timeout=timeout,
            ) as resp:
                if resp.status == 401:
                    raise ParaMeterAuthError("Unauthorized (token rejected).")
                if resp.status >= 400:
                    text = await resp.text()
                    raise ParaMeterApiError(f"API error HTTP {resp.status}: {text[:200]}")
                return await resp.json()
        except aiohttp.ClientError as err:
            raise ParaMeterApiError(f"Connection error during API request: {err}") from err

    async def async_get_units(self) -> list[dict[str, Any]]:
        """Return active tenant units for the authenticated user."""
        token = await self.async_get_access_token()
        return await self._async_get_units_with_token(token)

    async def _async_get_units_with_token(self, token: str) -> list[dict[str, Any]]:
        sub = _decode_jwt_sub(token)
        permissions: list[dict[str, Any]] = await self._api_request(
            f"{EWSAUTH_BASE}/v1/ewsauth/user-id/{sub}/group-permissions",
            token,
            area=-1,
        )
        return [p for p in permissions if p.get("active")]

    async def async_get_unit_label(self, token: str, tenant_unit_id: str, area: int) -> str:
        """Fetch street name and house number for a tenant unit."""
        real_estate: dict[str, Any] = await self._api_request(
            f"{REALESTATE_BASE}/v2/ewsrealestate/realestate/tenantunit/{tenant_unit_id}",
            token,
            area=area,
        )
        address = real_estate.get("address") or {}
        streets = address.get("streets") or []
        if streets:
            street_name = streets[0].get("streetName", "")
            house_number = streets[0].get("houseNumber", "")
            label = f"{street_name} {house_number}".strip()
            if label:
                return label
        return ""

    async def _async_fetch_eed_with_fallback(
        self,
        token: str,
        real_estate_id: str,
        tenant_unit_id: str,
        area: int,
        reading_date: str | None,
    ) -> tuple[list[dict[str, Any]], str]:
        """Fetch EED data, falling back up to 3 months if current month is empty."""
        endpoint = (
            f"{ENERGY_BASE}/v2/energyefficiency/real-estate/{real_estate_id}"
            f"/tenant-unit-id/{tenant_unit_id}/calculate-eed"
        )
        if reading_date is not None:
            eed_list: list[dict[str, Any]] = await self._api_request(
                endpoint,
                token,
                area=area,
                method="POST",
                payload={"readingDate": reading_date},
            )
            return eed_list, reading_date

        today_first = datetime.date.today().replace(day=1)
        for months_back in range(4):
            year = today_first.year
            month = today_first.month - months_back
            while month <= 0:
                month += 12
                year -= 1
            candidate_date = f"{year:04d}-{month:02d}-01T00:00:00"
            eed_list = await self._api_request(
                endpoint,
                token,
                area=area,
                method="POST",
                payload={"readingDate": candidate_date},
            )
            if eed_list:
                return eed_list, candidate_date

        return [], today_first.strftime("%Y-%m-01T00:00:00")

    async def async_fetch_data(
        self,
        tenant_unit_id: str | None = None,
        area: int | None = None,
        reading_date: str | None = None,
    ) -> dict[str, Any]:
        """Fetch real estate info, consumption categories, and meter readings."""
        token = await self.async_get_access_token()

        if tenant_unit_id is None or area is None:
            active = await self._async_get_units_with_token(token)
            if not active:
                raise ParaMeterApiError("No active tenant unit found for this account.")
            tenant_unit_id = str(active[0]["tenantUnitId"])
            area = int(active[0]["area"])

        real_estate: dict[str, Any] = await self._api_request(
            f"{REALESTATE_BASE}/v2/ewsrealestate/realestate/tenantunit/{tenant_unit_id}",
            token,
            area=area,
        )
        real_estate_id = str(real_estate["id"])

        eed_list, resolved_date = await self._async_fetch_eed_with_fallback(
            token=token,
            real_estate_id=real_estate_id,
            tenant_unit_id=tenant_unit_id,
            area=area,
            reading_date=reading_date,
        )

        return _parse_eed_response(
            eed_list,
            reading_date=resolved_date,
            tenant_unit_id=tenant_unit_id,
            real_estate_id=real_estate_id,
            area=area,
            real_estate=real_estate,
        )
