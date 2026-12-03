
from services.storage.mongo import get_collection
from .entitlements import get_user_entitlements


def get_meeting_usage_count(user_id):
    """
    Count all uploads from permanent history, including legacy meetings.
    """

    usage_col = get_collection("upload_usage")
    meetings_col = get_collection("meetings")

    user_filter = {
        "userId": str(user_id),
    }

    return max(
        usage_col.count_documents(user_filter),
        meetings_col.count_documents(user_filter),
    )


def check_meeting_limit(user_id):
    """Check whether the user can upload another meeting."""

    entitlements = get_user_entitlements(user_id)
    limit = entitlements["meeting_limit"]

    if limit is None:
        return True, None

    used = get_meeting_usage_count(user_id)

    if used >= limit:
        return False, {
            "error": "Meeting limit reached.",
            "plan": entitlements["plan"],
            "meetingLimit": limit,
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
