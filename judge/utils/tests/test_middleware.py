from django.test import TestCase
from django.urls import reverse

from judge.models.tests.util import create_user


class OneSessionPerUserTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user(username="one_session")

    def is_logged_in(self, client):
        return client.get(reverse("about")).wsgi_request.user.is_authenticated

    def test_logging_in_elsewhere_ends_the_older_session(self):
        first, second = self.client_class(), self.client_class()
        first.force_login(self.user)
        self.assertTrue(self.is_logged_in(first))

        second.force_login(self.user)
        self.assertTrue(self.is_logged_in(second))
        self.assertFalse(self.is_logged_in(first))
        self.assertTrue(self.is_logged_in(second))
