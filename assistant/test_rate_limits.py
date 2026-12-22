from datetime import datetime, timezone as dt_timezone

from types import SimpleNamespace

from unittest.mock import patch

from django.test import TestCase, override_settings

from assistant.models import AIUsageBucket

from assistant.services.rate_limit_service import (

    reserve_ai_request,

    AIRateLimitError

)


@override_settings(

    GROQ_USER_MINUTE_LIMIT=2,

    GROQ_USER_DAILY_LIMIT=3,

    GROQ_GLOBAL_MINUTE_LIMIT=10,

    GROQ_GLOBAL_DAILY_LIMIT=20,

    GROQ_USAGE_TIME_ZONE="Asia/Kolkata"

)
class AIRateLimitTests(TestCase):

    def setUp(self):

        self.user = SimpleNamespace(pk=101)

        self.other_user = SimpleNamespace(pk=102)

        self.clock = patch(

            "assistant.services.rate_limit_service.timezone.now",

            return_value=datetime(

                2026, 12, 19, 10, 0,

                tzinfo=dt_timezone.utc

            )

        )

        self.mock_now = self.clock.start()

        self.addCleanup(self.clock.stop)


    def test_request_allowed(self):

        reserve_ai_request(self.user)

        self.assertEqual(

            AIUsageBucket.objects.count(),

            4

        )


    def test_user_minute_limit(self):

        reserve_ai_request(self.user)

        reserve_ai_request(self.user)

        with self.assertRaises(AIRateLimitError):

            reserve_ai_request(self.user)


    def test_users_have_separate_limits(self):

        reserve_ai_request(self.user)

        reserve_ai_request(self.user)

        reserve_ai_request(self.other_user)

        self.assertEqual(

            AIUsageBucket.objects.filter(

                scope=AIUsageBucket.Scope.USER_MINUTE

            ).count(),

            2

        )


    @override_settings(GROQ_USER_MINUTE_LIMIT=10)
    def test_user_daily_limit(self):

        for _ in range(3):

            reserve_ai_request(self.user)

        with self.assertRaises(AIRateLimitError):

            reserve_ai_request(self.user)


    @override_settings(GROQ_GLOBAL_MINUTE_LIMIT=2)
    def test_global_minute_limit(self):

        reserve_ai_request(self.user)

        reserve_ai_request(self.other_user)

        with self.assertRaises(AIRateLimitError):

            reserve_ai_request(

                SimpleNamespace(pk=103)

            )


    def test_rejected_request_does_not_increase_usage(self):

        reserve_ai_request(self.user)

        reserve_ai_request(self.user)

        with self.assertRaises(AIRateLimitError):

            reserve_ai_request(self.user)

        bucket = AIUsageBucket.objects.get(

            scope=AIUsageBucket.Scope.GLOBAL_DAY,

            subject="all"

        )

        self.assertEqual(bucket.request_count, 2)


    def test_minute_limit_resets(self):

        reserve_ai_request(self.user)

        reserve_ai_request(self.user)

        self.mock_now.return_value = datetime(

            2026, 12, 19, 10, 1,

            tzinfo=dt_timezone.utc

        )

        reserve_ai_request(self.user)

        bucket = AIUsageBucket.objects.get(

            scope=AIUsageBucket.Scope.USER_DAY,

            subject=str(self.user.pk)

        )

        self.assertEqual(bucket.request_count, 3)