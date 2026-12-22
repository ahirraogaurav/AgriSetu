from django.core.management.base import BaseCommand

from farmers.calendar_reminder_service import send_due_farm_reminders


class Command(BaseCommand):

    help = "Send due farm calendar reminder notifications."


    def handle(self, *args, **options):

        sent_count = send_due_farm_reminders()

        self.stdout.write(

            self.style.SUCCESS(

                f"Farm reminders sent: {sent_count}"

            )

        )
        