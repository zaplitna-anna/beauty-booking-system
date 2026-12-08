from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from users.models import User, ua_phone_validator


class UserSecurityUnitTests(SimpleTestCase):
    def test_password_is_hashed(self):
        user = User(email="test@example.com")
        password = "StrongPassword123!"

        user.set_password(password)

        self.assertNotEqual(user.password, password)
        self.assertTrue(user.check_password(password))

    def test_wrong_password_is_rejected(self):
        user = User(email="test@example.com")
        user.set_password("StrongPassword123!")

        self.assertFalse(user.check_password("WrongPassword123!"))

    def test_valid_ukrainian_phone_is_accepted(self):
        self.assertIsNone(ua_phone_validator("+380501234567"))

    def test_incorrect_phone_is_rejected(self):
        with self.assertRaises(ValidationError):
            ua_phone_validator("0501234567")