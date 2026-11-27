
"""
MongoDB Atlas Client & Collection Manager

MongoDB Atlas is the only supported database.
If MONGO_URI is missing or Atlas is unreachable, the application
raises a clear error instead of falling back to local JSON storage.
"""

import logging
from datetime import datetime
from threading import Lock

from bson import ObjectId
from django.conf import settings
from rest_framework.exceptions import APIException
from rest_framework import status

logger = logging.getLogger(__name__)


class ServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = (
        "Database service is temporarily unavailable. Please try again later."
    )
    default_code = "service_unavailable"


class DatabaseClient:
    """Central MongoDB Atlas provider."""

    _instance = None
    _lock = Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super(DatabaseClient, cls).__new__(cls)

                    # Initialize before assigning the singleton.
                    # If initialization fails, the next call can retry.
                    instance._init_db()

                    cls._instance = instance

        return cls._instance

    def _init_db(self):
        self.mongo_client = None
        self.db = None

        mongo_uri = getattr(settings, "MONGO_URI", "").strip()
        db_name = getattr(
            settings,
            "MONGO_DB_NAME",
            "meeting_intelligence"
        )

        if not mongo_uri:
            raise EnvironmentError(
                "MONGO_URI is not configured. "
                "Set the MONGO_URI environment variable "
                "to your MongoDB Atlas connection string."
            )

        try:
            from pymongo import MongoClient

            self.mongo_client = MongoClient(
                mongo_uri,
                serverSelectionTimeoutMS=5000,
            )

            # Verify that Atlas is reachable.
            self.mongo_client.admin.command("ping")

            self.db = self.mongo_client[db_name]

            logger.info(
                "Successfully connected to MongoDB database: %s",
                db_name
            )

        except Exception as exc:
            if self.mongo_client:
                self.mongo_client.close()

            self.mongo_client = None
            self.db = None

            # Do not log the connection string or exception details.
            logger.error(
                "MongoDB Atlas connection failed. Error type: %s",
                type(exc).__name__,
            )

            raise ServiceUnavailable(
                "The database is currently unavailable. "
                "Check your MongoDB Atlas configuration and try again."
            ) from exc

    def get_collection(self, collection_name: str):
        if self.db is None:
            raise ServiceUnavailable(
                "The database connection is not available."
            )

        return self.db[collection_name]


def get_db() -> DatabaseClient:
    """Return the shared DatabaseClient singleton."""
    return DatabaseClient()


def get_collection(name: str):
    """Return a MongoDB collection by name."""
    return DatabaseClient().get_collection(name)
