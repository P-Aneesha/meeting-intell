
"""
Admin Dashboard API Views
Provides Admin Analytics, User Management, Meeting Oversight, Job Queues, and System Audit Logs.

All endpoints require authentication and are restricted to admin users.
"""

from datetime import datetime, timezone, timedelta

from bson import ObjectId
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from services.storage.mongo import get_collection
from apps.authentication.jwt_utils import hash_password


def make_json_safe(value):
    """Convert MongoDB-specific values into JSON-safe values."""
    if isinstance(value, ObjectId):
        return str(value)

    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [make_json_safe(item) for item in value]

    return value


def require_admin(request):
    """
    Return an error response if the user is not an admin.
    Returns None if the user is authorized.
    """
    user = request.user
    is_admin = (
        getattr(user, "role", "") == "admin"
        or getattr(user, "is_staff", False)
        or getattr(user, "is_superuser", False)
    )

    if not is_admin:
        return Response(
            {"error": "Administrator access required."},
            status=status.HTTP_403_FORBIDDEN,
        )

    return None


class AdminDashboardStatsView(APIView):
    """
    GET /api/admin/dashboard/ -> Main admin overview cards
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        error = require_admin(request)
        if error:
            return error

        users_col = get_collection("users")
        meetings_col = get_collection("meetings")

        total_users = users_col.count_documents({})
        active_users = users_col.count_documents({"status": "active"})

        total_meetings = meetings_col.count_documents({})
        successful = meetings_col.count_documents({"status": "completed"})
        failed = meetings_col.count_documents({"status": "failed"})
        processing = meetings_col.count_documents({"status": "processing"})

        all_meetings = list(meetings_col.find({}, {"duration": 1}))

        total_seconds = sum(
            float(m.get("duration", 0) or 0)
            for m in all_meetings
        )

        total_hours = round(total_seconds / 3600, 1)

        now = datetime.now(timezone.utc)
        today_start = now.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        ).isoformat()

        new_users_today = users_col.count_documents({
            "createdAt": {"$gte": today_start}
        })

        meetings_today = meetings_col.count_documents({
            "createdAt": {"$gte": today_start}
        })

        successful_today = meetings_col.count_documents({
            "createdAt": {"$gte": today_start},
            "status": "completed",
        })

        failed_today = meetings_col.count_documents({
            "createdAt": {"$gte": today_start},
            "status": "failed",
        })

        today_meetings_list = list(
            meetings_col.find(
                {
                    "createdAt": {"$gte": today_start},
                    "status": "completed"
                },
                {"duration": 1}
            )
        )

        today_seconds = sum(
            float(m.get("duration", 0) or 0)
            for m in today_meetings_list
        )

        today_hours = round(today_seconds / 3600, 1)

        return Response({
            "overview": {
                "totalUsers": total_users,
                "activeUsers": active_users,
                "totalMeetings": total_meetings,
                "successfulTranscriptions": successful,
                "failedTranscriptions": failed,
                "processing": processing,
                "totalAudioProcessedHours": total_hours,
            },
            "todayUsage": {
                "newUsers": new_users_today,
                "meetings": meetings_today,
                "successful": successful_today,
                "failed": failed_today,
                "audioProcessedHours": today_hours,
            },
        })


class AdminUsersView(APIView):
    """
    GET  /api/admin/users/ -> User management table
    POST /api/admin/users/ -> Admin user creation
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        error = require_admin(request)
        if error:
            return error

        users_col = get_collection("users")
        meetings_col = get_collection("meetings")

        users = list(users_col.find({}, sort=[("createdAt", -1)]))
        meetings = list(meetings_col.find({}))

        user_stats = {}

        for meeting in meetings:
            user_id = str(meeting.get("userId") or "")

            if not user_id:
                continue

            if user_id not in user_stats:
                user_stats[user_id] = {
                    "meetings": 0,
                    "seconds": 0
                }

            user_stats[user_id]["meetings"] += 1

            if str(meeting.get("status", "")).lower() == "completed":
                user_stats[user_id]["seconds"] += float(
                    meeting.get("duration", 0) or 0
                )

        sanitized = []

        for user in users:
            user_id = str(user.get("_id", ""))

            stats = user_stats.get(
                user_id,
                {
                    "meetings": 0,
                    "seconds": 0
                }
            )

            u_copy = make_json_safe(dict(user))

            u_copy.pop("passwordHash", None)
            u_copy.pop("password_hash", None)

            u_copy["id"] = user_id
            u_copy["meetings"] = stats["meetings"]
            u_copy["minutes"] = round(stats["seconds"] / 60)
            u_copy["joined"] = user.get("createdAt")
            u_copy["lastLogin"] = user.get("lastLoginAt")

            sanitized.append(u_copy)

        return Response({
            "totalUsers": len(sanitized),
            "users": sanitized,
        })

    def post(self, request):
        error = require_admin(request)
        if error:
            return error

        data = request.data

        name = data.get("name", "").strip()
        email = data.get("email", "").strip().lower()
        password = data.get("password", "").strip() or "Password123!"
        role = data.get("role", "member").strip()
        plan = data.get("plan", "free").strip()

        if not name or not email:
            return Response(
                {"error": "Name and email are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        users_col = get_collection("users")

        if users_col.find_one({"email": email}):
            return Response(
                {"error": "A user with this email already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now_iso = datetime.now(timezone.utc).isoformat()

        user_doc = {
            "_id": str(ObjectId()),
            "name": name,
            "email": email,
            "passwordHash": hash_password(password),
            "role": role,
            "status": "active",
            "phone": "",
            "profilePicture": "",
            "totalMeetings": 0,
            "totalMinutesProcessed": 0,
            "createdAt": now_iso,
            "lastLoginAt": None,
            "plan": plan,
            "subscriptionStatus": "active" if plan in ("pro", "team") else "free",
            "razorpaySubscriptionId": None,
        }

        users_col.insert_one(user_doc)

        result = make_json_safe(dict(user_doc))
        result.pop("passwordHash", None)

        result["id"] = str(user_doc["_id"])
        result["meetings"] = 0
        result["minutes"] = 0
        result["joined"] = now_iso
        result["lastLogin"] = None

        return Response(
            result,
            status=status.HTTP_201_CREATED
        )


class AdminUserDetailView(APIView):
    """
    PATCH  /api/admin/users/:id/ -> Change status (active/disabled), role, plan, name
    DELETE /api/admin/users/:id/ -> Delete user account
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, user_id):
        error = require_admin(request)
        if error:
            return error

        users_col = get_collection("users")

        user = users_col.find_one({"_id": user_id})

        if not user:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        updates = {}

        if "role" in request.data:
            updates["role"] = request.data["role"]

        if "status" in request.data:
            updates["status"] = request.data["status"]

        if "plan" in request.data:
            updates["plan"] = request.data["plan"]

            if request.data["plan"] in ("pro", "team"):
                updates["subscriptionStatus"] = "active"
            else:
                updates["subscriptionStatus"] = "free"

        if "name" in request.data:
            updates["name"] = request.data["name"]

        if updates:
            users_col.update_one(
                {"_id": user_id},
                {"$set": updates}
            )

        updated = users_col.find_one({"_id": user_id})

        result = make_json_safe(dict(updated))
        result.pop("passwordHash", None)
        result.pop("password_hash", None)

        result["id"] = str(updated.get("_id", ""))
        result["meetings"] = updated.get("totalMeetings", 0)
        result["minutes"] = updated.get("totalMinutesProcessed", 0)
        result["joined"] = updated.get("createdAt")
        result["lastLogin"] = updated.get("lastLoginAt")

        return Response(result)

    def delete(self, request, user_id):
        error = require_admin(request)
        if error:
            return error

        users_col = get_collection("users")

        res = users_col.delete_one({"_id": user_id})

        if res.deleted_count == 0:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response({
            "message": "User deleted successfully."
        })


class AdminMeetingsView(APIView):
    """
    GET /api/admin/meetings/ -> Platform-wide meetings list
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        error = require_admin(request)
        if error:
            return error

        meetings_col = get_collection("meetings")
        users_col = get_collection("users")

        meetings = list(
            meetings_col.find({}, sort=[("createdAt", -1)])
        )

        user_ids = list({
            str(m.get("userId"))
            for m in meetings
            if m.get("userId")
        })

        user_map = {}

        if user_ids:
            for u in users_col.find({"_id": {"$in": user_ids}}):
                user_map[str(u["_id"])] = (
                    u.get("name")
                    or u.get("email")
                    or "Unknown"
                )

        safe_meetings = []

        for m in meetings:
            sm = make_json_safe(dict(m))

            sm["id"] = str(m.get("_id", ""))

            uid = str(m.get("userId", ""))

            sm["owner"] = user_map.get(uid, "Unknown")
            sm["date"] = (m.get("createdAt") or "")[:10]
            sm["speakers"] = m.get("speakerCount", 0)

            seconds = float(m.get("duration", 0) or 0)
            sm["duration"] = round(seconds / 60)

            sm["error"] = m.get("failureReason") or ""
            sm["stage"] = m.get("failureStage") or ""

            safe_meetings.append(sm)

        return Response({
            "totalMeetings": len(safe_meetings),
            "meetings": safe_meetings,
        })


class AdminAnalyticsView(APIView):
    """
    GET /api/admin/analytics/ -> Processing, user, and AI stats
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        error = require_admin(request)
        if error:
            return error

        users_col = get_collection("users")
        meetings_col = get_collection("meetings")
        chat_col = get_collection("chat_messages")

        now = datetime.now(timezone.utc)

        today_start = now.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        ).isoformat()

        week_start = (now - timedelta(days=7)).isoformat()

        month_start = now.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        ).isoformat()

        total_registered = users_col.count_documents({})
        new_today = users_col.count_documents({
            "createdAt": {"$gte": today_start}
        })

        new_this_week = users_col.count_documents({
            "createdAt": {"$gte": week_start}
        })

        new_this_month = users_col.count_documents({
            "createdAt": {"$gte": month_start}
        })

        active_users = users_col.count_documents({
            "status": "active"
        })

        disabled_users = users_col.count_documents({
            "status": "disabled"
        })

        total_meetings = meetings_col.count_documents({})
        successful = meetings_col.count_documents({
            "status": "completed"
        })

        failed = meetings_col.count_documents({
            "status": "failed"
        })

        processing = meetings_col.count_documents({
            "status": "processing"
        })

        all_meetings_list = list(
            meetings_col.find(
                {"status": "completed"},
                {"duration": 1}
            )
        )

        durations = [
            float(m.get("duration", 0) or 0)
            for m in all_meetings_list
        ]

        avg_duration_min = (
            round(sum(durations) / len(durations) / 60, 1)
            if durations else 0
        )

        ask_ai_queries = chat_col.count_documents({})

        return Response({
            "userAnalytics": {
                "totalRegistered": total_registered,
                "newToday": new_today,
                "newThisWeek": new_this_week,
                "newThisMonth": new_this_month,
                "activeUsers": active_users,
                "disabledUsers": disabled_users,
            },
            "processingAnalytics": {
                "totalMeetings": total_meetings,
                "successful": successful,
                "failed": failed,
                "processing": processing,
                "averageMeetingDurationMinutes": avg_duration_min,
            },
            "aiAnalytics": {
                "askMeetingQueries": ask_ai_queries,
                "aiSummariesGenerated": successful,
            },
        })


class AdminJobsView(APIView):
    """
    GET /api/admin/jobs/ -> Processing job queues
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        error = require_admin(request)
        if error:
            return error

        jobs_col = get_collection("processing_jobs")

        jobs = list(
            jobs_col.find({}, sort=[("startedAt", -1)])
        )

        safe_jobs = [
            make_json_safe(j)
            for j in jobs
        ]

        return Response({
            "totalJobs": len(safe_jobs),
            "jobs": safe_jobs,
        })


class AdminLogsView(APIView):
    """
    GET    /api/admin/logs/ -> System audit event logs
    DELETE /api/admin/logs/ -> Clear audit event logs
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        error = require_admin(request)
        if error:
            return error

        logs_col = get_collection("system_logs")

        logs = list(
            logs_col.find(
                {},
                sort=[("timestamp", -1)]
            ).limit(500)
        )

        safe_logs = []

        for log in logs:
            sl = make_json_safe(dict(log))

            sl["id"] = str(log.get("_id", ""))
            sl["time"] = log.get("timestamp") or log.get("createdAt")

            event = str(log.get("event") or "")
            email = log.get("email")

            sl["level"] = log.get("level") or (
                "warning" if event.startswith("failed_") else "info"
            )

            sl["source"] = log.get("source") or (
                "auth"
                if event in {
                    "user_registered",
                    "failed_login",
                    "login",
                    "password_changed",
                }
                else "system"
            )

            sl["actor"] = (
                log.get("actor")
                or email
                or log.get("userId")
                or "System"
            )

            sl["message"] = log.get("message") or (
                f"{event.replace('_', ' ').capitalize()} ({email})"
                if event and email
                else event.replace("_", " ").capitalize() or "System event"
            )

            safe_logs.append(sl)

        return Response({
            "totalLogs": len(safe_logs),
            "logs": safe_logs,
        })

    def delete(self, request):
        error = require_admin(request)
        if error:
            return error

        logs_col = get_collection("system_logs")
        logs_col.delete_many({})

        return Response({
            "message": "Audit logs cleared successfully."
        })
