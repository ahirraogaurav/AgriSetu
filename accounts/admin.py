from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    @admin.display(
        boolean=True,
        description="Email Verified"
    )
    def email_verified(self, obj):

        return obj.is_email_verified


    def get_readonly_fields(self, request, obj=None):

        fields = list(
            super().get_readonly_fields(request, obj)
        )

        if obj is not None:

            fields.extend([

                "email",

                "email_verified",

                "email_verified_at",

            ])

        return tuple(dict.fromkeys(fields))

    list_display = (
        'username',
        'email',
        'role',
        'phone',
        'is_active',
        'is_staff',
        'date_joined',
        'email_verified',
    )

    list_filter = (
        'role',
        'is_active',
        'is_staff',
    )

    search_fields = (
        'username',
        'email',
        'phone',
    )

    ordering = ('-date_joined',)

    fieldsets = UserAdmin.fieldsets + (

        (
            'AgriSetu Profile',

            {
                'fields': (
                    'role',
                    'phone',
                    'profile_image',
                    'email_verified',
                    'email_verified_at',
                )
            }
        ),

    )

    add_fieldsets = UserAdmin.add_fieldsets + (

        (
            'AgriSetu Role',

            {
                'fields': (
                    'role',
                    'email',
                    'phone',
                )
            }
        ),

    )