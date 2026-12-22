from django.db.models import F

from django.utils import timezone

from accounts.models import CustomUser


def mark_test_users_verified():

    CustomUser.objects.filter(

        email_verified_at__isnull=True

    ).exclude(

        email=""

    ).update(

        verified_email=F("email"),

        email_verified_at=timezone.now()

    )


def mark_test_user_verified(user):

    user.verified_email = user.email.strip()

    user.email_verified_at = timezone.now()

    user.save(

        update_fields=[

            "verified_email",

            "email_verified_at",

        ]

    )

    return user