"""Regression checks for the signed session token contract."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException

from app.core.config import get_settings
from app.core.security import create_access_token, decode_access_token


def test_session_token_round_trip():
    claims = decode_access_token(create_access_token("analyst@example.com", "Risk Analyst", 7))
    assert (claims["sub"], claims["role"], claims["uid"]) == ("analyst@example.com", "Risk Analyst", 7)


@pytest.mark.parametrize("invalid", ["expired", "missing_exp", "missing_subject", "missing_uid"])
def test_rejects_invalid_session_claims(invalid):
    now = datetime.now(timezone.utc)
    claims = {"sub": "analyst@example.com", "uid": 7, "exp": now + timedelta(minutes=5)}
    if invalid == "expired":
        claims["exp"] = now - timedelta(minutes=5)
    else:
        del claims["sub" if invalid == "missing_subject" else invalid.removeprefix("missing_")]
    token = jwt.encode(claims, get_settings().jwt_secret_key, algorithm="HS256")
    with pytest.raises(HTTPException) as error:
        decode_access_token(token)
    assert error.value.status_code == 401
