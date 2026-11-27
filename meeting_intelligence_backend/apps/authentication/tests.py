from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory

from apps.authentication.views import LoginView


class LoginRoleTests(SimpleTestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = {
            "_id": "test-user-id",
            "email": "admin@example.com",
            "role": "admin",
            "status": "active",
            "passwordHash": "test-password-hash",
        }
        self.users = Mock()
        self.users.find_one.return_value = self.user
        self.logs = Mock()

        get_collection = patch("apps.authentication.views.get_collection")
        self.get_collection = get_collection.start()
        self.addCleanup(get_collection.stop)
        self.get_collection.side_effect = (
            lambda name: self.users if name == "users" else self.logs
        )

        verify_password = patch(
            "apps.authentication.views.verify_password",
            return_value=True,
        )
        self.verify_password = verify_password.start()
        self.addCleanup(verify_password.stop)

        generate_tokens = patch(
            "apps.authentication.views.generate_tokens",
            return_value={"access": "access-token", "refresh": "refresh-token"},
        )
        self.generate_tokens = generate_tokens.start()
        self.addCleanup(generate_tokens.stop)

    def login(self, payload):
        request = self.factory.post("/api/auth/login/", payload, format="json")
        return LoginView.as_view()(request)

    def test_admin_login_uses_password_without_extra_secret(self):
        response = self.login({
            "email": self.user["email"],
            "password": "valid-password",
            "role": "admin",
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["role"], "admin")
        self.assertEqual(response.data["tokens"]["access"], "access-token")

    def test_admin_login_rejects_mismatched_requested_role(self):
        response = self.login({
            "email": self.user["email"],
            "password": "valid-password",
            "role": "member",
        })

        self.assertEqual(response.status_code, 403)
        self.generate_tokens.assert_not_called()
