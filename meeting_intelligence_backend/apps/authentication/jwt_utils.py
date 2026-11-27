
"""
JWT Authentication & Password Utilities
Generates and validates JWT tokens for Member, Manager, and Admin roles.
"""

import jwt
import hashlib
from datetime import datetime, timedelta
from bson import ObjectId
from bson.errors import InvalidId
from rest_framework.authentication import BaseAuthentication
from rest_framework import exceptions
from django.conf import settings
from services.storage.mongo import get_collection


class AuthenticatedUser:
    def __init__(self, doc):
        self.doc = doc
        self.id = str(doc.get("_id"))
        self.pk = self.id
        self.email = doc.get("email")
        self.name = doc.get("name")
        self.role = doc.get("role", "member")
        self.status = doc.get("status", "active")
        self.is_authenticated = True

    @property
    def is_staff(self):
        return self.role in ("admin", "manager")

    @property
    def is_superuser(self):
        return self.role == "admin"

    def __getitem__(self, item):
        return self.doc.get(item)


def hash_password(password: str) -> str:
    salt = settings.SECRET_KEY[:16]
    return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password


def generate_tokens(user_doc: dict):
    user_id = str(user_doc.get("_id"))
    role = user_doc.get("role", "member")
    email = user_doc.get("email")

    now = datetime.utcnow()
    exp_hours = getattr(settings, "JWT_EXPIRATION_HOURS", 72)

    access_payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(hours=exp_hours),
    }

    refresh_payload = {
        "user_id": user_id,
        "email": email,
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=30),
    }

    access_token = jwt.encode(
        access_payload, settings.JWT_SECRET, algorithm="HS256"
    )

    refresh_token = jwt.encode(
        refresh_payload, settings.JWT_SECRET, algorithm="HS256"
    )

    return {
        "access": access_token,
        "refresh": refresh_token,
        "token_type": "Bearer",
        "expires_in": exp_hours * 3600
    }


def decode_token(token: str):
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=["HS256"]
        )
    except jwt.ExpiredSignatureError:
        raise exceptions.AuthenticationFailed("Token has expired")
    except Exception:
        raise exceptions.AuthenticationFailed("Invalid token")


class JWTAuthentication(BaseAuthentication):

    def authenticate(self, request):
        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return None

        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return None

        token = parts[1]
        payload = decode_token(token)

        if payload.get("type") != "access":
            raise exceptions.AuthenticationFailed(
                "Invalid access token"
            )

        user_id = payload.get("user_id")

        if not user_id:
            raise exceptions.AuthenticationFailed(
                "User ID missing from token"
            )

        users_col = get_collection("users")

        user_query = {"_id": user_id}

        try:
            object_id = ObjectId(user_id)
            user_query = {
                "$or": [
                    {"_id": user_id},
                    {"_id": object_id}
                ]
            }
        except (InvalidId, TypeError):
            pass

        user_doc = users_col.find_one(user_query)

        if not user_doc:
            raise exceptions.AuthenticationFailed(
                "User not found"
            )

        if user_doc.get("status") == "disabled":
            raise exceptions.AuthenticationFailed(
                "User account is disabled"
            )

        user = AuthenticatedUser(user_doc)

        return (user, token)
