from django.db import IntegrityError, transaction

from django.test import TestCase

from accounts.models import CustomUser


class UniqueEmailTests(TestCase):

    def setUp(self):

        CustomUser.objects.create_user(

            username="test_farmer",

            email="farmer@example.com",

            password="AgriTest@2026!",

            role=CustomUser.Role.FARMER

        )

    def test_duplicate_email_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CustomUser.objects.create_user(

                    username="test_buyer",

                    email="farmer@example.com",

                    password="AgriTest@2026!",

                    role=CustomUser.Role.BUYER

                )

    def test_case_insensitive_duplicate_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CustomUser.objects.create_user(

                    username="test_seller",

                    email="FARMER@example.com",

                    password="AgriTest@2026!",

                    role=CustomUser.Role.SELLER

                )

    def test_empty_email_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CustomUser.objects.create_user(

                    username="empty_email",

                    email="",

                    password="AgriTest@2026!",

                    role=CustomUser.Role.FARMER

                )