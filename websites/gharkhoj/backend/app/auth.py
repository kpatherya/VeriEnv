from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from .db import get_db
from .models import User

SECRET = os.getenv("GHARKHOJ_SECRET", "gharkhoj-local-benchmark-secret").encode()


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"pbkdf2${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, _ = stored.split("$", 2)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def make_token(user_id: int) -> str:
    body = str(user_id).encode()
    sig = hmac.new(SECRET, body, hashlib.sha256).hexdigest()[:32]
    return base64.urlsafe_b64encode(body).decode().rstrip("=") + "." + sig


def user_id_from_token(token: str) -> int | None:
    try:
        b64, sig = token.split(".", 1)
        body = base64.urlsafe_b64decode(b64 + "=" * (-len(b64) % 4))
    except Exception:
        return None
    good = hmac.new(SECRET, body, hashlib.sha256).hexdigest()[:32]
    if not hmac.compare_digest(good, sig):
        return None
    return int(body.decode())


def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "कृपया पहले लॉग इन करें")
    uid = user_id_from_token(authorization.split(" ", 1)[1].strip())
    user = db.get(User, uid) if uid else None
    if not user:
        raise HTTPException(401, "अमान्य टोकन")
    return user
