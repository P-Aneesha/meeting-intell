
"""
Authentication Views
Handles Register, Login, Refresh, Logout, Password Reset, Profile
"""

from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated

from services.storage.mongo import get_collection
from .jwt_utils import (
    hash_password,
    verify_password,
    generate_tokens,
    decode_token,
)


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data
        name = data.get("name", "").strip()
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")
        confirm_password = data.get("confirmPassword", "")
        phone = data.get("phone", "")
        profile_picture = data.get("profilePicture", "")

        if not name or not email or not password:
            return Response(
                {"error": "Name, email, and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if confirm_password and password != confirm_password:
            return Response(
                {"error": "Passwords do not match."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        users_col = get_collection("users")

        if users_col.find_one({"email": email}):
            return Response(
                {"error": "An account with this email already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user_count = users_col.count_documents({})
        role = "admin" if user_count == 0 else "member"

        user_doc = {
            "_id": str(ObjectId()),
            "name": name,
            "email": email,
            "passwordHash": hash_password(password),
            "role": role,
            "status": "active",
            "phone": phone,
            "profilePicture": profile_picture,
            "totalMeetings": 0,
            "totalMinutesProcessed": 0,
            "createdAt": datetime.utcnow().isoformat(),
            "lastLoginAt": datetime.utcnow().isoformat(),
            "plan": "free",
            "subscriptionStatus": "free",
            "razorpaySubscriptionId": None,
        }

        users_col.insert_one(user_doc)
        tokens = generate_tokens(user_doc)

        get_collection("system_logs").insert_one({
            "event": "user_registered",
            "userId": user_doc["_id"],
            "email": email,
            "timestamp": datetime.utcnow().isoformat(),
        })

        return Response(
            {
                "message": "Registration successful",
                "user": {
                    "id": user_doc["_id"],
                    "name": user_doc["name"],
                    "email": user_doc["email"],
                    "role": user_doc["role"],
                    "status": user_doc["status"],
                    "phone": user_doc["phone"],
                    "profilePicture": user_doc["profilePicture"],
                },
                "tokens": tokens,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")

        if not email or not password:
            return Response(
                {"error": "Email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        users_col = get_collection("users")
        user = users_col.find_one({"email": email})

        password_matches = (
            verify_password(password, user.get("passwordHash", ""))
            if user
            else False
        )

        if not user or not password_matches:
            get_collection("system_logs").insert_one({
                "event": "failed_login",
                "email": email,
                "timestamp": datetime.utcnow().isoformat(),
            })

            return Response(
                {"error": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if user.get("status") == "disabled":
            return Response(
                {
                    "error": (
                        "Your account has been deactivated. "
                        "Please contact support."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        requested_role = request.data.get("role")
        user_role = user.get("role", "member")

        if requested_role and requested_role != user_role:
            return Response(
                {"error": "Select the role assigned to this account."},
                status=status.HTTP_403_FORBIDDEN,
            )

        users_col.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "lastLoginAt": datetime.utcnow().isoformat()
                }
            },
        )

        tokens = generate_tokens(user)

        get_collection("system_logs").insert_one({
            "event": "login",
            "userId": str(user["_id"]),
            "email": email,
            "timestamp": datetime.utcnow().isoformat(),
        })

        return Response({
            "message": "Login successful",
            "user": {
                "id": str(user["_id"]),
                "name": user.get("name"),
                "email": user.get("email"),
                "role": user.get("role", "member"),
                "status": user.get("status", "active"),
                "phone": user.get("phone", ""),
                "profilePicture": user.get("profilePicture", ""),
                "totalMeetings": user.get("totalMeetings", 0),
                "totalMinutesProcessed": user.get(
                    "totalMinutesProcessed", 0
                ),
                "plan": user.get("plan", "free"),
                "subscriptionStatus": user.get(
                    "subscriptionStatus", "free"
                ),
                "razorpaySubscriptionId": user.get(
                    "razorpaySubscriptionId"
                ),
            },
            "tokens": tokens,
        })


class RefreshView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"error": "Refresh token required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payload = decode_token(refresh_token)

            if payload.get("type") != "refresh":
                return Response(
                    {"error": "Invalid token type"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            users_col = get_collection("users")
            user = users_col.find_one({
                "_id": payload.get("user_id")
            })

            if not user or user.get("status") == "disabled":
                return Response(
                    {"error": "User not active"},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            return Response(generate_tokens(user))

        except Exception:
            return Response(
                {"error": "Invalid or expired refresh token"},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        return Response({"message": "Successfully logged out"})


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        users_col = get_collection("users")
        user_doc = users_col.find_one({"_id": str(request.user.id)})

        if not user_doc:
            return Response(
                {"error": "User not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response({
            "id": str(user_doc["_id"]),
            "name": user_doc.get("name"),
            "email": user_doc.get("email"),
            "role": user_doc.get("role", "member"),
            "status": user_doc.get("status", "active"),
            "phone": user_doc.get("phone", ""),
            "profilePicture": user_doc.get("profilePicture", ""),
            "totalMeetings": user_doc.get("totalMeetings", 0),
            "totalMinutesProcessed": user_doc.get(
                "totalMinutesProcessed", 0
            ),
            "createdAt": user_doc.get("createdAt"),
            "lastLoginAt": user_doc.get("lastLoginAt"),
            "plan": user_doc.get("plan", "free"),
            "subscriptionStatus": user_doc.get(
                "subscriptionStatus", "free"
            ),
            "razorpaySubscriptionId": user_doc.get(
                "razorpaySubscriptionId"
            ),
        })


class ProfileUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        users_col = get_collection("users")
        user_id = str(request.user.id)
        user_query = {"_id": user_id}

        try:
            user_query = {
                "$or": [
                    {"_id": user_id},
                    {"_id": ObjectId(user_id)},
                ],
            }
        except (InvalidId, TypeError):
            pass

        updates = {}

        if "name" in request.data:
            name = request.data.get("name", "").strip()
            if len(name) < 2:
                return Response(
                    {"error": "Please enter your full name."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            updates["name"] = name

        if "profilePicture" in request.data:
            picture = request.data.get("profilePicture")
            if picture is not None and not isinstance(picture, str):
                return Response(
                    {"error": "Invalid profile picture."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if picture and len(picture) > 500000:
                return Response(
                    {"error": "Profile picture is too large."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            updates["profilePicture"] = picture or ""

        if not updates:
            return Response(
                {"error": "No profile changes provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = users_col.update_one(
            user_query,
            {"$set": updates},
        )

        if result.matched_count == 0:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        user = users_col.find_one(user_query)

        return Response({
            "message": "Profile updated successfully.",
            "user": {
                "id": str(user["_id"]),
                "name": user.get("name", ""),
                "email": user.get("email", ""),
                "role": user.get("role", "member"),
                "status": user.get("status", "active"),
                "phone": user.get("phone", ""),
                "profilePicture": user.get("profilePicture", ""),
                "totalMeetings": user.get("totalMeetings", 0),
                "totalMinutesProcessed": user.get("totalMinutesProcessed", 0),
                "plan": user.get("plan", "free"),
                "subscriptionStatus": user.get("subscriptionStatus", "free"),
                "razorpaySubscriptionId": user.get("razorpaySubscriptionId"),
            },
        })


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        return Response({
            "message": (
                "If this email is registered, a password reset link "
                "has been dispatched."
            )
        })


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        new_password = request.data.get("password")

        if not email or not new_password:
            return Response(
                {"error": "Email and new password required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        users_col = get_collection("users")
        user = users_col.find_one({"email": email})

        if not user:
            return Response(
                {"error": "Account not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        users_col.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "passwordHash": hash_password(new_password)
                }
            },
        )

        return Response({"message": "Password reset successfully"})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        current_password = request.data.get("current_password", "")
        new_password = request.data.get("new_password", "")

        if not current_password or not new_password:
            return Response(
                {"error": "Current password and new password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        users_col = get_collection("users")
        user_id = str(request.user.id)

        user = users_col.find_one({"_id": user_id})

        if not user:
            return Response(
                {"error": "User account not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not verify_password(
            current_password,
            user.get("passwordHash", ""),
        ):
            return Response(
                {"error": "Your current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(new_password) < 8:
            return Response(
                {"error": "Password must contain at least 8 characters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if (
            not any(char.isalpha() for char in new_password)
            or not any(char.isdigit() for char in new_password)
        ):
            return Response(
                {"error": "Password must contain at least one letter and one number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if current_password == new_password:
            return Response(
                {"error": "New password must be different from the current password."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        new_password_hash = hash_password(new_password)

        result = users_col.update_one(
            {"_id": user_id},
            {
                "$set": {
                    "passwordHash": new_password_hash,
                }
            },
        )

        if result.matched_count == 0:
            return Response(
                {"error": "Unable to update password."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        get_collection("system_logs").insert_one({
            "event": "password_changed",
            "userId": user_id,
            "email": user.get("email"),
            "timestamp": datetime.utcnow().isoformat(),
        })

        return Response(
            {"message": "Password changed successfully."},
            status=status.HTTP_200_OK,
        )
