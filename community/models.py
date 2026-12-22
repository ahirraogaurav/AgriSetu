from django.conf import settings
from django.db import models
from .storage import community_post_storage

class CommunityProfile(models.Model):

    user = models.OneToOneField(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="community_profile"

    )

    display_name = models.CharField(

        max_length=100

    )

    bio = models.TextField(

        max_length=500,

        blank=True

    )

    interests = models.CharField(

        max_length=250,

        blank=True

    )

    is_visible = models.BooleanField(

        default=False

    )

    show_state = models.BooleanField(

        default=False

    )

    show_district = models.BooleanField(

        default=False

    )

    show_village = models.BooleanField(

        default=False

    )

    allow_connection_requests = models.BooleanField(

        default=False

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    def __str__(self):

        return self.display_name

class CommunityConnection(models.Model):

    class Status(models.TextChoices):

        PENDING = "pending", "Pending"

        ACCEPTED = "accepted", "Accepted"

        DECLINED = "declined", "Declined"

        CANCELLED = "cancelled", "Withdrawn"

        REMOVED = "removed", "Removed"

    member_low = models.ForeignKey(

        CommunityProfile,

        on_delete=models.CASCADE,

        related_name="connections_as_low"

    )

    member_high = models.ForeignKey(

        CommunityProfile,

        on_delete=models.CASCADE,

        related_name="connections_as_high"

    )

    requested_by = models.ForeignKey(

        CommunityProfile,

        on_delete=models.CASCADE,

        related_name="sent_connections"

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.PENDING

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        ordering = ["-updated_at"]

        constraints = [

            models.UniqueConstraint(

                fields=["member_low", "member_high"],

                name="unique_community_connection"

            ),

            models.CheckConstraint(

                condition=models.Q(

                    member_low__lt=models.F("member_high")

                ),

                name="valid_community_connection_pair"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(
                        requested_by=models.F("member_low")
                    )

                    | models.Q(
                        requested_by=models.F("member_high")
                    )

                ),

                name="valid_connection_requester"

            )

        ]

    @property
    def recipient(self):

        if self.requested_by_id == self.member_low_id:

            return self.member_high

        return self.member_low

    @property
    def recipient_id(self):

        if self.requested_by_id == self.member_low_id:

            return self.member_high_id

        return self.member_low_id

    def __str__(self):

        return (

            f"{self.member_low.display_name} - "

            f"{self.member_high.display_name}: "

            f"{self.status}"

        )
class CommunityPost(models.Model):
    group = models.ForeignKey(

    "CommunityGroup",

    on_delete=models.PROTECT,

    related_name="posts",

    null=True,

    blank=True

    )

    class Category(models.TextChoices):

        GENERAL = "general", "General Discussion"

        CROP = "crop", "Crop Farming"

        DISEASE = "disease", "Crop Diseases and Pests"

        FERTILIZER = "fertilizer", "Fertilizers"

        IRRIGATION = "irrigation", "Water and Irrigation"

        EQUIPMENT = "equipment", "Farm Equipment"

        MARKET = "market", "Market and Prices"

        ORGANIC = "organic", "Organic Farming"

        LIVESTOCK = "livestock", "Livestock and Dairy"

        QUESTION = "question", "Questions and Advice"

    class Status(models.TextChoices):

        PUBLISHED = "published", "Published"

        HIDDEN = "hidden", "Hidden"

        DELETED = "deleted", "Deleted"

    author = models.ForeignKey(

        CommunityProfile,

        on_delete=models.CASCADE,

        related_name="posts"

    )

    category = models.CharField(

        max_length=30,

        choices=Category.choices,

        default=Category.GENERAL

    )

    content = models.TextField(

        max_length=2000

    )

    image = models.ImageField(

        storage=community_post_storage,

        upload_to="posts/%Y/%m/",

        blank=True,

        null=True

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.PUBLISHED

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        ordering = ["-created_at", "-pk"]

        indexes = [

            models.Index(

                fields=["status", "-created_at"]

            )

        ]

    def __str__(self):

        return (

            f"{self.author.display_name}: "

            f"{self.content[:50]}"

        )

class CommunityGroup(models.Model):

    name = models.CharField(

        max_length=100

    )

    description = models.TextField(

        max_length=500,

        blank=True

    )

    created_by = models.ForeignKey(

        CommunityProfile,

        on_delete=models.PROTECT,

        related_name="created_groups"

    )

    is_archived = models.BooleanField(

        default=False

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        ordering = ["-created_at"]

    def __str__(self):

        return self.name

class GroupMembership(models.Model):

    class Status(models.TextChoices):

        INVITED = "invited", "Invited"

        ACCEPTED = "accepted", "Member"

        DECLINED = "declined", "Declined"

        LEFT = "left", "Left Group"

    group = models.ForeignKey(

        CommunityGroup,

        on_delete=models.CASCADE,

        related_name="memberships"

    )

    member = models.ForeignKey(

        CommunityProfile,

        on_delete=models.CASCADE,

        related_name="group_memberships"

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.INVITED

    )
    is_admin = models.BooleanField(

    default=False

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        constraints = [

            models.UniqueConstraint(

                fields=["group", "member"],

                name="unique_community_group_member"

            )

        ]

    def __str__(self):

        return (

            f"{self.group.name} - "

            f"{self.member.display_name}"

        )



class CommunityPostLike(models.Model):

    post = models.ForeignKey(

        CommunityPost,

        on_delete=models.CASCADE,

        related_name="likes"

    )

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="community_post_likes"

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        constraints = [

            models.UniqueConstraint(

                fields=["post", "user"],

                name="unique_community_post_like"

            )

        ]

    def __str__(self):

        return f"{self.user_id} liked post {self.post_id}"

class CommunityPostComment(models.Model):

    post = models.ForeignKey(

        CommunityPost,

        on_delete=models.CASCADE,

        related_name="comments"

    )

    author = models.ForeignKey(

        CommunityProfile,

        on_delete=models.CASCADE,

        related_name="post_comments"

    )

    parent = models.ForeignKey(

        "self",

        on_delete=models.CASCADE,

        related_name="replies",

        null=True,

        blank=True

    )

    content = models.TextField(

        max_length=1000

    )

    is_deleted = models.BooleanField(

        default=False

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        ordering = ["created_at"]

    def __str__(self):

        return f"Comment by {self.author.display_name}"
class CommunityReport(models.Model):

    class Reason(models.TextChoices):

        SPAM = "spam", "Spam or unwanted advertising"

        ABUSE = "abuse", "Abusive or inappropriate content"

        MISLEADING = "misleading", "Misleading agricultural information"

        FRAUD = "fraud", "Suspected fraud or scam"

        UNRELATED = "unrelated", "Unrelated content"

        OTHER = "other", "Other reason"


    class Status(models.TextChoices):

        PENDING = "pending", "Pending Review"

        RESOLVED = "resolved", "Resolved"

        DISMISSED = "dismissed", "Dismissed"


    reporter = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="community_reports"

    )

    post = models.ForeignKey(

        CommunityPost,

        on_delete=models.CASCADE,

        related_name="reports"

    )

    comment = models.ForeignKey(

        CommunityPostComment,

        on_delete=models.CASCADE,

        related_name="reports",

        null=True,

        blank=True

    )

    reason = models.CharField(

        max_length=20,

        choices=Reason.choices

    )

    details = models.TextField(

        max_length=500,

        blank=True

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.PENDING

    )

    reviewed_by = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.SET_NULL,

        related_name="reviewed_community_reports",

        null=True,

        blank=True

    )

    reviewed_at = models.DateTimeField(

        null=True,

        blank=True

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at"]

        constraints = [

            models.UniqueConstraint(

                fields=["reporter", "post"],

                condition=models.Q(comment__isnull=True),

                name="unique_community_post_report"

            ),

            models.UniqueConstraint(

                fields=["reporter", "comment"],

                condition=models.Q(comment__isnull=False),

                name="unique_community_comment_report"

            )

        ]

    def __str__(self):

        return f"{self.get_reason_display()} - {self.get_status_display()}"
class CommunityBlock(models.Model):

    blocker = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="community_blocks_created"

    )

    blocked = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="community_blocks_received"

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at"]

        constraints = [

            models.UniqueConstraint(

                fields=["blocker", "blocked"],

                name="unique_community_user_block"

            ),

            models.CheckConstraint(

                condition=~models.Q(
                    blocker=models.F("blocked")
                ),

                name="prevent_community_self_block"

            )

        ]

    def __str__(self):

        return f"{self.blocker_id} blocked {self.blocked_id}"
class CommunityConversation(models.Model):

    connection = models.OneToOneField(

        CommunityConnection,

        on_delete=models.CASCADE,

        related_name="private_conversation"

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    last_message_at = models.DateTimeField(

        null=True,

        blank=True

    )

    class Meta:

        ordering = ["-updated_at"]

    def __str__(self):

        return f"Conversation {self.pk}"

class CommunityDirectMessage(models.Model):

    conversation = models.ForeignKey(

        CommunityConversation,

        on_delete=models.CASCADE,

        related_name="messages"

    )

    sender = models.ForeignKey(

        CommunityProfile,

        on_delete=models.CASCADE,

        related_name="sent_direct_messages"

    )

    content = models.TextField(

        max_length=2000

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    read_at = models.DateTimeField(

        null=True,

        blank=True

    )

    deleted_at = models.DateTimeField(

        null=True,

        blank=True

    )

    class Meta:

        ordering = ["created_at", "pk"]

        indexes = [

            models.Index(

                fields=["conversation", "id"],

                name="community_dm_conv_id_idx"

            ),

            models.Index(

                fields=["conversation", "read_at"],

                name="community_dm_unread_idx"

            )

        ]

        constraints = [

            models.CheckConstraint(

                condition=~models.Q(content=""),

                name="community_dm_not_empty"

            )

        ]

    @property
    def is_read(self):

        return self.read_at is not None

    @property
    def is_deleted(self):

        return self.deleted_at is not None

    def __str__(self):

        return f"Message {self.pk} from {self.sender_id}"