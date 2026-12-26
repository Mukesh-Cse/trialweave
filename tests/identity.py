"""Exercise the application session boundary with simulated provider responses."""
import os
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

os.environ.update(OIDC_ISSUER="https://issuer.example", OIDC_CALLBACK="https://app.example/callback",
                  OIDC_CLIENT_ID="test", OIDC_CLIENT_SECRET="test", SESSION_SECRET="a" * 40,
                  OIDC_SUBJECTS='{"known":"alice"}')
from identity import configure, reviewer

app = FastAPI()
provider = AsyncMock()
with patch("identity.OAuth.register", return_value=provider):
    configure(app)


@app.get("/")
def private(actor=Depends(reviewer)):
    return actor


with TestClient(app, base_url="https://app.example") as browser:
    assert browser.get("/").status_code == 401
    for subject, issuer in [("stranger", "https://issuer.example"), ("known", "https://other.example")]:
        provider.authorize_access_token.return_value = {"userinfo": {"iss": issuer, "sub": subject}}
        assert browser.get("/callback").status_code == 403
    provider.authorize_access_token.return_value = {"userinfo": {"iss": "https://issuer.example", "sub": "known"}}
    assert browser.get("/callback").json() == "alice"
    assert browser.post("/logout").status_code == 200
    assert browser.get("/").status_code == 401
print("OIDC session, issuer, enrollment and logout checks passed with simulated provider")
