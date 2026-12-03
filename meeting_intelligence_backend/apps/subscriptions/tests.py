from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from .permissions import check_meeting_limit, get_meeting_usage_count


class MeetingUsageTests(SimpleTestCase):
    @patch("apps.subscriptions.permissions.get_collection")
    def test_usage_counts_all_uploads_without_a_date_filter(self, get_collection):
        usage_collection = Mock()
        usage_collection.count_documents.return_value = 0
        meetings_collection = Mock()
        meetings_collection.count_documents.return_value = 2
        get_collection.side_effect = [
            usage_collection,
            meetings_collection,
        ]

        used = get_meeting_usage_count("user-1")

        self.assertEqual(used, 2)
        usage_collection.count_documents.assert_called_once_with({
            "userId": "user-1",
        })
        meetings_collection.count_documents.assert_called_once_with({
            "userId": "user-1",
        })

    @patch("apps.subscriptions.permissions.get_collection")
    def test_usage_history_preserves_count_after_meeting_deletion(
        self,
        get_collection,
    ):
        usage_collection = Mock()
        usage_collection.count_documents.return_value = 3
        meetings_collection = Mock()
        meetings_collection.count_documents.return_value = 2
        get_collection.side_effect = [
            usage_collection,
            meetings_collection,
        ]

        used = get_meeting_usage_count("user-1")

        self.assertEqual(used, 3)

    @patch("apps.subscriptions.permissions.get_meeting_usage_count", return_value=5)
    @patch("apps.subscriptions.permissions.get_user_entitlements")
    def test_limit_rejects_uploads_after_all_time_allowance(
        self,
        get_entitlements,
        get_usage_count,
    ):
        get_entitlements.return_value = {
            "plan": "free",
            "meeting_limit": 5,
        }

        allowed, error = check_meeting_limit("user-1")

        self.assertFalse(allowed)
        self.assertEqual(error["meetingLimit"], 5)
        self.assertEqual(error["meetingsUsed"], 5)
        get_usage_count.assert_called_once_with("user-1")
