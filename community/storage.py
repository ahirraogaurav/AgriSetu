from pathlib import Path

from django.conf import settings

from django.core.files.storage import FileSystemStorage


def community_post_storage():

    return FileSystemStorage(

        location=Path(settings.BASE_DIR)

        / "private_media"

        / "community_posts"

    )