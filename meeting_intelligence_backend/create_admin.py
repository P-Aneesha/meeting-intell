import getpass
import os
import re
from datetime import datetime

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from bson import ObjectId

from apps.authentication.jwt_utils import hash_password
from services.storage.mongo import get_collection


def main():
    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass.getpass("Admin password: ")
    confirmation = getpass.getpass("Confirm password: ")

    if len(name) < 2 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise SystemExit("Enter a valid name and email.")
    if len(password) < 8 or password != confirmation:
        raise SystemExit("Password must be at least 8 characters and both entries must match.")

    users = get_collection("users")
    if users.find_one({"email": email}):
        raise SystemExit("An account with this email already exists.")

    users.insert_one({
        "_id": str(ObjectId()),
        "name": name,
        "email": email,
        "passwordHash": hash_password(password),
        "role": "admin",
        "status": "active",
        "createdAt": datetime.utcnow().isoformat(),
        "lastLoginAt": None,
        "totalMeetings": 0,
        "totalMinutesProcessed": 0,
    })
    print("Admin account created successfully.")


if __name__ == "__main__":
    main()
