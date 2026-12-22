from types import SimpleNamespace

from django.test import SimpleTestCase

from accounts.models import CustomUser

from assistant.models import AIConversation

from assistant.services.prompt_service import (
    build_system_prompt
)


class AssistantPromptTests(SimpleTestCase):

    def make_user(self, role):

        return SimpleNamespace(

            role=role,

            username="private_test_username",

            email="private_test_email@example.com",

            first_name="PrivateTestName"

        )


    def test_farmer_specific_guidance(self):

        user = self.make_user(
            CustomUser.Role.FARMER
        )

        prompt = build_system_prompt(

            user,

            AIConversation.Language.ENGLISH

        )

        self.assertIn(
            "Crop recommendation",
            prompt
        )

        self.assertIn(
            "Smart irrigation planning",
            prompt
        )

        self.assertIn(
            "Farm diary and calendar",
            prompt
        )


    def test_buyer_specific_guidance(self):

        user = self.make_user(
            CustomUser.Role.BUYER
        )

        prompt = build_system_prompt(

            user,

            AIConversation.Language.ENGLISH

        )

        self.assertIn(
            "Crop comparison",
            prompt
        )

        self.assertIn(
            "Saved crops",
            prompt
        )

        self.assertIn(
            "Purchase requests",
            prompt
        )


    def test_seller_specific_guidance(self):

        user = self.make_user(
            CustomUser.Role.SELLER
        )

        prompt = build_system_prompt(

            user,

            AIConversation.Language.ENGLISH

        )

        self.assertIn(
            "Inventory and stock history",
            prompt
        )

        self.assertIn(
            "Demand forecasting",
            prompt
        )

        self.assertIn(
            "Product recommendations",
            prompt
        )


    def test_selected_language_instruction(self):

        user = self.make_user(
            CustomUser.Role.FARMER
        )

        languages = [

            (
                AIConversation.Language.AUTO,
                "Respond in the language used by the user."
            ),

            (
                AIConversation.Language.ENGLISH,
                "Respond in simple English."
            ),

            (
                AIConversation.Language.HINDI,
                "Respond in simple Hindi using Devanagari script."
            ),

            (
                AIConversation.Language.MARATHI,
                "Respond in simple Marathi using Devanagari script."
            )

        ]

        for language, instruction in languages:

            with self.subTest(language=language):

                prompt = build_system_prompt(
                    user,
                    language
                )

                self.assertIn(
                    instruction,
                    prompt
                )


    def test_invalid_language_falls_back_to_auto(self):

        user = self.make_user(
            CustomUser.Role.BUYER
        )

        prompt = build_system_prompt(

            user,

            "unsupported-language"

        )

        self.assertIn(

            "Respond in the language used by the user.",

            prompt

        )


    def test_personal_information_not_added_to_prompt(self):

        user = self.make_user(
            CustomUser.Role.SELLER
        )

        prompt = build_system_prompt(

            user,

            AIConversation.Language.ENGLISH

        )

        self.assertNotIn(
            user.username,
            prompt
        )

        self.assertNotIn(
            user.email,
            prompt
        )

        self.assertNotIn(
            user.first_name,
            prompt
        )


    def test_agricultural_safety_instructions(self):

        for role in [

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER

        ]:

            with self.subTest(role=role):

                prompt = build_system_prompt(

                    self.make_user(role),

                    AIConversation.Language.ENGLISH

                )

                self.assertIn(

                    "Do not invent pesticide or fertilizer dosages",

                    prompt

                )

                self.assertIn(

                    "Do not invent current mandi prices",

                    prompt

                )

                self.assertIn(

                    "Never request passwords",

                    prompt

                )

                self.assertIn(

                    "Do not fabricate references",

                    prompt

                )