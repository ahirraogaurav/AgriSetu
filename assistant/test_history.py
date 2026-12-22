from types import SimpleNamespace

from django.test import (
    SimpleTestCase,
    override_settings
)

from assistant.models import AIMessage

from assistant.services.chat_service import (
    limit_message_history
)


class AssistantHistoryTests(SimpleTestCase):

    def make_message(self, role, content):

        return SimpleNamespace(

            role=role,

            content=content

        )


    @override_settings(GROQ_MAX_HISTORY_CHARS=1000)
    def test_complete_history_within_limit(self):

        history = [

            self.make_message(
                AIMessage.Role.USER,
                "Question one"
            ),

            self.make_message(
                AIMessage.Role.ASSISTANT,
                "Answer one"
            )

        ]

        result = limit_message_history(history)

        self.assertEqual(
            result,
            history
        )


    @override_settings(GROQ_MAX_HISTORY_CHARS=8)
    def test_old_messages_removed(self):

        history = [

            self.make_message(
                AIMessage.Role.USER,
                "1111"
            ),

            self.make_message(
                AIMessage.Role.ASSISTANT,
                "2222"
            ),

            self.make_message(
                AIMessage.Role.USER,
                "3333"
            ),

            self.make_message(
                AIMessage.Role.ASSISTANT,
                "4444"
            )

        ]

        result = limit_message_history(history)

        self.assertEqual(

            [message.content for message in result],

            ["3333", "4444"]

        )


    @override_settings(GROQ_MAX_HISTORY_CHARS=12)
    def test_orphan_assistant_reply_removed(self):

        history = [

            self.make_message(
                AIMessage.Role.USER,
                "1111"
            ),

            self.make_message(
                AIMessage.Role.ASSISTANT,
                "2222"
            ),

            self.make_message(
                AIMessage.Role.USER,
                "3333"
            ),

            self.make_message(
                AIMessage.Role.ASSISTANT,
                "4444"
            )

        ]

        result = limit_message_history(history)

        self.assertEqual(

            [message.content for message in result],

            ["3333", "4444"]

        )

        self.assertEqual(

            result[0].role,

            AIMessage.Role.USER

        )


    @override_settings(GROQ_MAX_HISTORY_CHARS=5)
    def test_oversized_recent_message_excluded(self):

        history = [

            self.make_message(
                AIMessage.Role.USER,
                "Hi"
            ),

            self.make_message(
                AIMessage.Role.ASSISTANT,
                "This answer exceeds the limit."
            )

        ]

        result = limit_message_history(history)

        self.assertEqual(
            result,
            []
        )


    @override_settings(GROQ_MAX_HISTORY_CHARS=0)
    def test_history_can_be_disabled(self):

        history = [

            self.make_message(
                AIMessage.Role.USER,
                "Agricultural question"
            )

        ]

        result = limit_message_history(history)

        self.assertEqual(
            result,
            []
        )


    @override_settings(GROQ_MAX_HISTORY_CHARS=8)
    def test_original_history_not_modified(self):

        history = [

            self.make_message(
                AIMessage.Role.USER,
                "1111"
            ),

            self.make_message(
                AIMessage.Role.ASSISTANT,
                "2222"
            ),

            self.make_message(
                AIMessage.Role.USER,
                "3333"
            ),

            self.make_message(
                AIMessage.Role.ASSISTANT,
                "4444"
            )

        ]

        original_contents = [

            message.content

            for message in history

        ]

        limit_message_history(history)

        self.assertEqual(

            [message.content for message in history],

            original_contents

        )

        self.assertEqual(
            len(history),
            4
        )
        