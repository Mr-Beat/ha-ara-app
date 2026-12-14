"""Constants for the ParaMeter integration."""

from __future__ import annotations

import base64
from datetime import timedelta


def _d(val: str) -> str:
    return base64.b64decode(val).decode("utf-8")


DOMAIN = "ha_parameter"

CONF_TENANT_UNIT_ID = "tenant_unit_id"
CONF_AREA = "area"

OIDC_AUTH_URL = _d(
    "aHR0cHM6Ly9sb2dpbi5hcmEtc2VydmljZXMuZXUvYXV0aC9yZWFsbXMv"
    "dGVuYW50L3Byb3RvY29sL29wZW5pZC1jb25uZWN0L2F1dGg="
)
OIDC_TOKEN_URL = _d(
    "aHR0cHM6Ly9sb2dpbi5hcmEtc2VydmljZXMuZXUvYXV0aC9yZWFsbXMv"
    "dGVuYW50L3Byb3RvY29sL29wZW5pZC1jb25uZWN0L3Rva2Vu"
)
OIDC_CLIENT_ID = _d("YXJhLWFwcC13ZWI=")
REDIRECT_URI = _d("aHR0cHM6Ly9hcmEtYXBwLmV1Lw==")

EWSAUTH_BASE = _d("aHR0cHM6Ly9ld3NhdXRod3MuYXJhLXByb2QuZXU=")
REALESTATE_BASE = _d("aHR0cHM6Ly9ld3NyZWFsZXN0YXRld3MuYXJhLXByb2QuZXU=")
ENERGY_BASE = _d("aHR0cHM6Ly9lbmVyZ3llZmZpY2llbmN5d3MuYXJhLXByb2QuZXU=")

DEFAULT_SCAN_INTERVAL = timedelta(hours=12)
REQUEST_TIMEOUT = 25
