import json
import os
import secrets

from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from starlette.middleware.sessions import SessionMiddleware

issuer = os.getenv("OIDC_ISSUER", "").rstrip("/")
accounts = json.loads(os.environ["REVIEWERS"])
subjects = json.loads(os.getenv("OIDC_SUBJECTS") or "{}")
basic = HTTPBasic(auto_error=False)


def reviewer(request: Request, credentials: HTTPBasicCredentials | None = Depends(basic)):
    if issuer:
        identity = subjects.get(request.session.get("subject"))
        if not identity:
            raise HTTPException(401, "Sign in required")
        return identity
    if credentials:
        password = accounts.get(credentials.username)
        if password and secrets.compare_digest(password.encode(), credentials.password.encode()):
            return credentials.username
    raise HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Basic"})


def configure(app):
    if not issuer:
        return
    secret = os.environ["SESSION_SECRET"]
    callback = os.environ["OIDC_CALLBACK"]
    if (len(secret) < 32 or not subjects or not issuer.startswith("https://")
            or not callback.startswith("https://") or not os.getenv("OIDC_CLIENT_ID")
            or not os.getenv("OIDC_CLIENT_SECRET")):
        raise RuntimeError("Incomplete OIDC configuration")
    app.add_middleware(SessionMiddleware, secret_key=secret, https_only=True,
                       same_site="lax", max_age=3600)
    oauth = OAuth()
    client = oauth.register("institution", client_id=os.environ["OIDC_CLIENT_ID"],
                            client_secret=os.environ["OIDC_CLIENT_SECRET"],
                            server_metadata_url=issuer + "/.well-known/openid-configuration",
                            client_kwargs={"scope": "openid", "code_challenge_method": "S256"})

    @app.get("/login")
    async def login(request: Request):
        return await client.authorize_redirect(request, callback)

    @app.get("/callback")
    async def complete(request: Request):
        try:
            token = await client.authorize_access_token(request)
        except OAuthError as exc:
            raise HTTPException(401, "Sign-in failed") from exc
        claims = token.get("userinfo", {})
        if claims.get("iss") != issuer or claims.get("sub") not in subjects:
            raise HTTPException(403, "Account not enrolled")
        request.session.clear()
        request.session["subject"] = claims["sub"]
        return RedirectResponse("/")

    @app.post("/logout")
    def logout(request: Request):
        request.session.clear()
        return {"signed_out": True}
