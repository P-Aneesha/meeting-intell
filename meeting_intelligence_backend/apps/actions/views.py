
"""
Action Items API Views
Powers the All Action Items page with status toggling, filtering,
assignee tracking, deadline detection, and statistics.

All endpoints require authentication.
Members can access only their own action items linked to their meetings.
Admins can access all action items.
"""

from datetime import datetime

from bson import ObjectId
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from services.storage.mongo import get_collection


def make_json_safe(value):
    """Convert MongoDB values into JSON-serializable values."""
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


def is_admin_user(user):
    """Check whether the authenticated user is an administrator."""
    return (
        getattr(user, "role", "") == "admin"
        or getattr(user, "is_staff", False)
        or getattr(user, "is_superuser", False)
    )


def get_action_item_query(user):
    """
    Return the action-item query for the current user.

    Members:
        Only their own action items linked to existing meetings.

    Admins:
        Action items linked to existing meetings across users.
    """
    meetings_col = get_collection("meetings")
    actions_col = get_collection("action_items")

    if is_admin_user(user):
        meeting_ids = [
            meeting["_id"]
            for meeting in meetings_col.find({}, {"_id": 1})
        ]
    else:
        user_id = str(user.id)

        meeting_ids = [
            meeting["_id"]
            for meeting in meetings_col.find(
                {"userId": user_id},
                {"_id": 1},
            )
        ]

    return {
        "meetingId": {"$in": meeting_ids}
    }


class ActionItemListCreateView(APIView):
    """
    GET  /api/actions/ -> List action items, statistics, and filters
    POST /api/actions/ -> Create a new action item
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        actions_col = get_collection("action_items")

        # Restrict records to existing meetings belonging to the user.
        base_query = get_action_item_query(request.user)

        query = dict(base_query)

        status_param = request.query_params.get("status")
        if status_param and status_param.lower() != "all":
            query["status"] = status_param.lower()

        meeting_id = request.query_params.get("meetingId")
        if meeting_id:
            query["meetingId"] = meeting_id

        assignee = request.query_params.get("assignee")
        if assignee:
            query["assignee"] = {
                "$regex": assignee,
                "$options": "i",
            }

        search = request.query_params.get("search")
        if search:
            query["task"] = {
                "$regex": search,
                "$options": "i",
            }

        items = list(
            actions_col.find(query).sort("createdAt", -1)
        )

        # Statistics use the same meeting and ownership restrictions.
        all_items = list(actions_col.find(base_query))

        total = len(all_items)

        pending = sum(
            1 for item in all_items
            if str(item.get("status", "")).lower() == "pending"
        )

        in_progress = sum(
            1 for item in all_items
            if str(item.get("status", "")).lower()
            in ("in_progress", "in progress")
        )

        completed = sum(
            1 for item in all_items
            if str(item.get("status", "")).lower() == "completed"
        )

        return Response({
            "stats": {
                "total": total,
                "pending": pending,
                "inProgress": in_progress,
                "completed": completed,
            },
            "items": [
                make_json_safe(item)
                for item in items
            ],
        })

    def post(self, request):
        data = request.data
        user_id = str(request.user.id)

        task = str(data.get("task", "")).strip()
        assignee = str(data.get("assignee", "")).strip() or "Unassigned"
        deadline = data.get("deadline", "TBD")
        calendar_date = data.get("calendarDate", "")
        meeting_id = str(data.get("meetingId", "")).strip()
        meeting_title = data.get("meetingTitle", "General Meeting")
        item_status = data.get("status", "pending")

        if not task:
            return Response(
                {"error": "Task title is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not meeting_id:
            return Response(
                {"error": "A valid meeting ID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        meetings_col = get_collection("meetings")

        meeting = meetings_col.find_one({
            "_id": meeting_id
        })

        if not meeting:
            return Response(
                {"error": "Meeting not found. Action items cannot be created for nonexistent meetings."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Verify meeting ownership.
        if not is_admin_user(request.user):
            if str(meeting.get("userId", "")) != user_id:
                return Response(
                    {"error": "You do not have permission to add action items to this meeting."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if not data.get("meetingTitle"):
            meeting_title = meeting.get("title", meeting_title)

        action_id = str(ObjectId())
        now = datetime.utcnow().isoformat()

        action_doc = {
            "_id": action_id,
            "meetingId": meeting_id,
            "meetingTitle": meeting_title,
            "userId": str(meeting.get("userId", user_id)),
            "task": task,
            "assignee": assignee,
            "deadline": deadline,
            "calendarDate": calendar_date,
            "isInferred": data.get("isInferred", False),
            "status": item_status,
            "createdAt": now,
            "updatedAt": now,
        }

        actions_col = get_collection("action_items")
        actions_col.insert_one(action_doc)

        return Response(
            {
                "message": "Action item created successfully.",
                "item": make_json_safe(action_doc),
            },
            status=status.HTTP_201_CREATED,
        )


class ActionItemDetailView(APIView):
    """
    GET    /api/actions/<id>/ -> Retrieve action item
    PATCH  /api/actions/<id>/ -> Update action item
    DELETE /api/actions/<id>/ -> Delete action item
    """

    permission_classes = [IsAuthenticated]

    def _get_item_or_error(self, action_id, user):
        """Fetch action item and verify meeting ownership."""

        actions_col = get_collection("action_items")
        meetings_col = get_collection("meetings")

        item = actions_col.find_one({
            "_id": action_id
        })

        if not item:
            return None, Response(
                {"error": "Action item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        meeting = meetings_col.find_one({
            "_id": item.get("meetingId")
        })

        if not meeting:
            return None, Response(
                {"error": "The meeting associated with this action item does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not is_admin_user(user):
            if str(meeting.get("userId", "")) != str(user.id):
                return None, Response(
                    {"error": "You do not have permission to access this action item."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        return item, None

    def get(self, request, action_id):
        item, error = self._get_item_or_error(
            action_id,
            request.user,
        )

        if error:
            return error

        return Response(make_json_safe(item))

    def patch(self, request, action_id):
        item, error = self._get_item_or_error(
            action_id,
            request.user,
        )

        if error:
            return error

        actions_col = get_collection("action_items")

        updates = {
            "updatedAt": datetime.utcnow().isoformat()
        }

        allowed_fields = [
            "status",
            "task",
            "assignee",
            "deadline",
            "calendarDate",
            "isInferred",
        ]

        for field in allowed_fields:
            if field in request.data:
                updates[field] = request.data[field]

        actions_col.update_one(
            {"_id": action_id},
            {"$set": updates},
        )

        updated_item = actions_col.find_one({
            "_id": action_id
        })

        return Response({
            "message": "Action item updated successfully.",
            "item": make_json_safe(updated_item),
        })

    def delete(self, request, action_id):
        item, error = self._get_item_or_error(
            action_id,
            request.user,
        )

        if error:
            return error

        actions_col = get_collection("action_items")

        result = actions_col.delete_one({
            "_id": action_id
        })

        if result.deleted_count == 0:
            return Response(
                {"error": "Action item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response({
            "message": "Action item deleted successfully."
        })
