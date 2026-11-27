
from datetime import datetime, timezone

from services.storage.mongo import get_collection
from .entitlements import get_user_entitlements


def get_monthly_meeting_count(user_id):
    """
    Count uploads from permanent upload history.
    Deleting a meeting does not reduce this count.
    """

    usage_col = get_collection("upload_usage")

    now = datetime.now(timezone.utc)

    month_start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    return usage_col.count_documents({
        "userId": str(user_id),
        "createdAt": {
            "$gte": month_start,
            "$lt": now,
        },
    })


def check_meeting_limit(user_id):
    """Check whether the user can upload another meeting."""

    entitlements = get_user_entitlements(user_id)
    limit = entitlements["monthly_meetings"]

    if limit is None:
        return True, None

    used = get_monthly_meeting_count(user_id)

    if used >= limit:
        return False, {
            "error": "Monthly meeting limit reached.",
            "plan": entitlements["plan"],
            "monthlyLimit": limit,
            "meetingsUsed": used,
            "upgradeRequired": True,
        }

    return True, None


def check_duration_limit(user_id, duration_minutes):
    """Check whether recording duration is within the plan limit."""

    entitlements = get_user_entitlements(user_id)
    limit = entitlements["max_duration_minutes"]

    if limit is None:
        return True, None

    if duration_minutes > limit:
        return False, {
            "error": "Recording duration exceeds your plan limit.",
            "plan": entitlements["plan"],
            "maximumDurationMinutes": limit,
            "uploadedDurationMinutes": duration_minutes,
            "upgradeRequired": True,
        }

    return True, None


def check_upload_size(user_id, file_size_bytes):
    """Check whether uploaded file size is within the plan limit."""

    entitlements = get_user_entitlements(user_id)
    limit_mb = entitlements["max_upload_size_mb"]

    if limit_mb is None:
        return True, None

    uploaded_mb = file_size_bytes / (1024 * 1024)

    if uploaded_mb > limit_mb:
        return False, {
            "error": "Uploaded file exceeds your plan's maximum file size.",
            "plan": entitlements["plan"],
            "maximumUploadSizeMB": limit_mb,
            "uploadedSizeMB": round(uploaded_mb, 2),
            "upgradeRequired": True,
        }

    return True, None
