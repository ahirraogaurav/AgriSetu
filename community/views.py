from django.contrib import messages
from django.http import FileResponse, Http404
from django.db.models import Count, Q
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from .post_service import group_posts
from django.db import transaction
from django.utils import timezone
from .forms import CommunityReportForm
from .models import CommunityReport
from .post_service import with_post_likes
from django.http import FileResponse, Http404
from django.views.decorators.http import require_POST
from .block_service import get_blocked_users
from .models import CommunityBlock
from django.http import JsonResponse
from django.db.models import Q
from .block_service import exclude_blocked_users
from .models import (
    CommunityProfile,
    CommunityConnection,
    GroupMembership,
)

from .services import (
    get_community_layout,
    get_user_location,
    get_public_location,
)
from django.urls import reverse

from django.views.decorators.cache import never_cache

from django.utils import timezone
from .forms import (

    CommunityMessageForm,

    CommunityMessageReadForm

)

from .messaging_service import (

    start_private_conversation,

    get_private_conversation,

    get_private_conversations,

    send_direct_message,

    get_conversation_messages,

    can_send_private_message,

    mark_conversation_read,

    delete_direct_message,

    get_unread_message_count

)
from .block_service import (
    block_user,
    unblock_user
)
from .report_service import (
    public_reports_for_staff,
    review_public_report
)
from .comment_service import with_comment_count
from .forms import GroupReportReviewForm

from .report_service import review_group_report
from .report_service import (

    get_report_target,

    create_community_report

)
from django.http import JsonResponse
from .comment_service import (

    get_owned_discussion_comment,

    get_comment_publishing_profile,

    update_post_comment,

    delete_post_comment

)
from .group_service import (

    update_community_group,

    remove_group_member,

    leave_community_group

)
from django.db.models import Prefetch

from django.urls import reverse

from .forms import CommunityCommentForm

from .comment_service import (

    get_discussion_post,

    visible_post_comments,

    create_post_comment,

    with_comment_count

)
from .post_service import (

    with_post_likes,

    set_post_like

)
from .post_service import (

    with_post_likes,

    set_post_like

)
from .group_service import (

    group_manager_ids,

    set_group_admin

)
from .forms import CommunityPostForm

from .group_service import get_group_publishing_profile
from .group_service import group_farmer_count
from .group_service import respond_to_group_invitation
from .models import CommunityConnection

from .forms import CommunityGroupInvitationForm

from .group_service import (
    invite_group_member,
    group_farmer_count,
)
from .forms import CommunityGroupForm

from .group_service import create_community_group
from accounts.models import CustomUser

from .models import CommunityGroup, GroupMembership

from .group_service import (
    MINIMUM_FARMERS,
    member_group_ids,
)
from django.utils import timezone

from .models import CommunityPost

from .forms import CommunityPostForm

from .post_service import (

    public_posts,

    own_posts,

    posts_accessible_to_user,

    get_publishing_profile

)
from django.contrib.auth.decorators import login_required

from django.shortcuts import render, redirect

from django.views.decorators.http import (
    require_GET,
    require_http_methods,
)
from django.core.paginator import Paginator

from django.shortcuts import get_object_or_404

from accounts.models import CustomUser

from .services import (

    COMMUNITY_ROLES,

    discover_members,

    visible_community_profiles,

    build_member_card

)
from .models import CommunityProfile

from .forms import CommunityProfileForm

from .services import (
    get_community_layout,
    get_user_location,
    get_public_location,
)


@login_required
@require_GET
def home(request):

    layout_template = get_community_layout(
        request.user
    )

    profile = CommunityProfile.objects.filter(
        user=request.user
    ).first()

    location = get_user_location(
        request.user
    )

    public_location = (
        get_public_location(profile)
        if profile
        else ""
    )

    total_connections = 0

    total_groups = 0

    pending_invitations = 0

    if profile:

        total_connections = CommunityConnection.objects.filter(
            Q(member_low=profile)
            |
            Q(member_high=profile),
            status=CommunityConnection.Status.ACCEPTED
        ).count()

        total_groups = GroupMembership.objects.filter(
            member=profile,
            group__is_archived=False,
            status=GroupMembership.Status.ACCEPTED
        ).count()

        pending_invitations = GroupMembership.objects.filter(
            member=profile,
            group__is_archived=False,
            status=GroupMembership.Status.INVITED
        ).count()

    return render(
        request,
        "community/home.html",
        {
            "layout_template": layout_template,

            "community_active": True,

            "profile": profile,

            "location": location,

            "public_location": public_location,

            "total_connections": total_connections,

            "total_groups": total_groups,

            "pending_invitations": pending_invitations,
        }
    )


@login_required
@require_http_methods(["GET", "POST"])
def edit_profile(request):

    layout_template = get_community_layout(
        request.user
    )

    profile = CommunityProfile.objects.filter(
        user=request.user
    ).first()

    if profile is None:

        profile = CommunityProfile(
            user=request.user
        )

    user_location = get_user_location(
        request.user
    )

    if request.method == "POST":

        form = CommunityProfileForm(
            request.POST,
            instance=profile,
            user=request.user
        )

        if form.is_valid():

            community_profile = form.save(
                commit=False
            )

            community_profile.user = request.user

            community_profile.save()

            messages.success(

                request,

                "Community profile updated successfully."

            )

            return redirect("community:home")

    else:

        form = CommunityProfileForm(
            instance=profile,
            user=request.user
        )

    return render(

        request,

        "community/edit_profile.html",

        {

            "layout_template": layout_template,

            "form": form,

            "profile": profile,

            "user_location": user_location,

            "community_active": True

        }

    )
@login_required
@require_GET
def members(request):

    layout_template = get_community_layout(
        request.user
    )

    query = request.GET.get("q", "").strip()[:100]

    selected_role = request.GET.get("role", "")

    if selected_role not in COMMUNITY_ROLES:

        selected_role = ""

    member_list = discover_members(

        user=request.user,

        query=query,

        role=selected_role

    )

    paginator = Paginator(member_list, 12)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    role_options = [

        {

            "label": label,

            "value": value,

            "selected": selected_role == value

        }

        for value, label in CustomUser.Role.choices

        if value in COMMUNITY_ROLES

    ]

    return render(

        request,

        "community/members.html",

        {

            "layout_template": layout_template,

            "page_obj": page_obj,

            "total_members": paginator.count,

            "query": query,

            "selected_role": selected_role,

            "role_options": role_options,

            "community_active": True

        }

    )
@login_required
@require_GET
def member_detail(request, pk):

    layout_template = get_community_layout(
        request.user
    )

    accessible_profiles = exclude_blocked_users(

        queryset=visible_community_profiles(),

        user=request.user,

        user_field="user_id"

    )

    profile = get_object_or_404(

        accessible_profiles,

        pk=pk

    )

    member = build_member_card(profile)

    connection_controls = get_connection_controls(

        request.user,

        profile

    )
    is_blocked_by_me = CommunityBlock.objects.filter(

        blocker=request.user,

        blocked__community_profile__pk=pk

    ).exists()

    can_block_member = (

        CommunityProfile.objects.filter(
            user=request.user
        ).exists()

        and not CommunityProfile.objects.filter(
            pk=pk,
            user=request.user
        ).exists()

    )

    return render(

        request,

        "community/member_detail.html",

        {

            "layout_template": layout_template,

            "member": member,

            "connection_controls": connection_controls,

            "community_active": True,
            "block_profile_id": pk,

            "is_blocked_by_me": is_blocked_by_me,

            "can_block_member": can_block_member,

        }

    )
from django.db.models import Q

from django.core.exceptions import ValidationError

from django.views.decorators.http import require_POST

from .models import CommunityConnection

from .connection_service import (

    send_connection_request,

    change_connection_status,

    get_connection_actions,

    get_connection_controls,

    is_available_member

)
@login_required
@require_POST
def connect(request, pk):

    get_community_layout(request.user)

    profile = get_object_or_404(

        visible_community_profiles(),

        pk=pk

    )

    try:

        send_connection_request(

            sender=request.user,

            target_profile_id=profile.pk

        )

        messages.success(

            request,

            "Connection request sent successfully."

        )

    except ValidationError as error:

        messages.error(

            request,

            " ".join(error.messages)

        )

    return redirect(

        "community:member_detail",

        pk=profile.pk

    )
@login_required
@require_POST
def connection_action(request, pk):

    get_community_layout(request.user)

    action = request.POST.get("action", "")

    try:

        connection = change_connection_status(

            user=request.user,

            connection_id=pk,

            action=action

        )

        messages.success(

            request,

            f"Connection status: {connection.get_status_display()}"

        )

    except ValidationError as error:

        messages.error(

            request,

            " ".join(error.messages)

        )

    return redirect("community:connections")
@login_required
@require_GET
def connections(request):

    layout_template = get_community_layout(
        request.user
    )

    profile = CommunityProfile.objects.filter(

        user=request.user

    ).first()

    if profile is None:

        messages.info(

            request,

            "Create your community profile first."

        )

        return redirect("community:edit_profile")

    all_connections = CommunityConnection.objects.filter(

        Q(member_low=profile) |

        Q(member_high=profile)

    ).select_related(

        "member_low__user",

        "member_high__user"

    ).order_by("-updated_at", "-pk")

    received = all_connections.filter(

        status=CommunityConnection.Status.PENDING

    ).exclude(requested_by=profile)

    sent = all_connections.filter(

        status=CommunityConnection.Status.PENDING,

        requested_by=profile

    )

    accepted = all_connections.filter(

        status=CommunityConnection.Status.ACCEPTED

    )

    selected_tab = request.GET.get("tab", "connected")

    querysets = {

        "connected": accepted,

        "received": received,

        "sent": sent

    }

    if selected_tab not in querysets:

        selected_tab = "connected"

    paginator = Paginator(

        querysets[selected_tab],

        12

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    connection_rows = []

    for connection in page_obj:

        other_profile = (

            connection.member_high

            if connection.member_low_id == profile.pk

            else connection.member_low

        )

        available = is_available_member(other_profile)

        connection_rows.append({

            "id": connection.pk,

            "display_name": (

                other_profile.display_name

                if available

                else "Unavailable member"

            ),

            "role": (

                other_profile.user.get_role_display()

                if available

                else ""

            ),

            "profile_id": (

                other_profile.pk

                if available

                else None

            ),

            "status": connection.status,

            "status_label": connection.get_status_display(),

            "updated_at": connection.updated_at,

            "actions": get_connection_actions(

                connection,

                profile,

                other_profile

            )

        })

    return render(

        request,

        "community/connections.html",

        {

            "layout_template": layout_template,

            "connection_rows": connection_rows,

            "page_obj": page_obj,

            "total_connections": accepted.count(),

            "received_count": received.count(),

            "sent_count": sent.count(),

            "selected_tab": selected_tab,

            "connected_active": selected_tab == "connected",

            "received_active": selected_tab == "received",

            "sent_active": selected_tab == "sent",

            "community_active": True

        }

    )
@login_required
@require_GET
def feed(request):

    layout_template = get_community_layout(
        request.user
    )

    mode = request.GET.get("mode", "all")

    if mode not in ["all", "mine"]:

        mode = "all"

    selected_category = request.GET.get(

        "category", ""

    )

    query = request.GET.get("q", "").strip()[:100]

    if mode == "mine":

        posts = own_posts(request.user).filter(

            group__isnull=True

        )

    else:

        posts = public_posts(request.user)

    if selected_category not in CommunityPost.Category.values:

        selected_category = ""

    if selected_category:

        posts = posts.filter(

            category=selected_category

        )

    if query:

        posts = posts.filter(

            Q(content__icontains=query)

            |

            Q(author__display_name__icontains=query)

            |

            Q(author__interests__icontains=query)

        )


    # LIKE AND COMMENT COUNTS

    posts = with_post_likes(

        posts,

        request.user

    )

    posts = with_comment_count(posts)


   # PAGINATION

    posts = posts.order_by(
        "-created_at",
        "-pk"
    )

    paginator = Paginator(posts, 10)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    page_obj.object_list = list(page_obj.object_list)


    # POST OWNERSHIP AND PERMISSIONS

    for post in page_obj.object_list:

        post.is_owner = (

            post.author.user_id == request.user.pk

        )

        post.can_edit = (

            post.is_owner

            and post.status == CommunityPost.Status.PUBLISHED

        )

        post.is_private = (

            not post.author.is_visible

            or post.status == CommunityPost.Status.HIDDEN

        )


    # CATEGORY FILTER OPTIONS

    category_options = [

        {

            "value": value,

            "label": label,

            "selected": value == selected_category

        }

        for value, label in CommunityPost.Category.choices

    ]


    # PUBLISHING PERMISSION

    can_publish = CommunityProfile.objects.filter(

        user=request.user,

        is_visible=True

    ).exists()


    return render(

        request,

        "community/feed.html",

        {

            "layout_template": layout_template,

            "page_obj": page_obj,

            "query": query,

            "mode": mode,

            "all_active": mode == "all",

            "mine_active": mode == "mine",

            "selected_category": selected_category,

            "category_options": category_options,

            "can_publish": can_publish,

            "community_active": True

        }

    )
@login_required
@require_http_methods(["GET", "POST"])
def create_post(request):

    layout_template = get_community_layout(
        request.user
    )

    try:

        profile = get_publishing_profile(request.user)

    except ValidationError as error:

        messages.error(

            request,

            " ".join(error.messages)

        )

        return redirect("community:edit_profile")

    if request.method == "POST":

        form = CommunityPostForm(

            request.POST,

            request.FILES

        )

        if form.is_valid():

            post = form.save(commit=False)

            post.author = profile

            post.status = CommunityPost.Status.PUBLISHED

            post.save()

            messages.success(

                request,

                "Your post has been published."

            )

            return redirect("community:feed")

    else:

        form = CommunityPostForm()

    return render(

        request,

        "community/post_form.html",

        {

            "layout_template": layout_template,

            "form": form,

            "page_title": "Create Community Post",

            "button_text": "Publish Post",

            "community_active": True

        }

    )
@login_required
@require_http_methods(["GET", "POST"])
def edit_post(request, pk):

    layout_template = get_community_layout(
        request.user
    )

    post = get_object_or_404(

        own_posts(request.user),

        pk=pk,

        status=CommunityPost.Status.PUBLISHED

    )

    if request.method == "POST":

        form = CommunityPostForm(

            request.POST,

            request.FILES,

            instance=post

        )

        if form.is_valid():

            form.save()

            messages.success(

                request,

                "Post updated successfully."

            )

            return redirect("community:feed")

    else:

        form = CommunityPostForm(instance=post)

    return render(

        request,

        "community/post_form.html",

        {

            "layout_template": layout_template,

            "form": form,

            "post": post,

            "page_title": "Edit Community Post",

            "button_text": "Save Changes",

            "community_active": True

        }

    )
@login_required
@require_POST
def delete_post(request, pk):

    post = get_object_or_404(

        own_posts(request.user).filter(

    group__isnull=True

    ),

        pk=pk

    )

    CommunityPost.objects.filter(

        pk=post.pk,

        author__user=request.user

    ).update(

        status=CommunityPost.Status.DELETED,

        updated_at=timezone.now()

    )

    messages.success(

        request,

        "Post deleted successfully."

    )

    return redirect("community:feed")
@login_required
@require_GET
def post_image(request, pk):

    post = get_object_or_404(

        posts_accessible_to_user(request.user),

        pk=pk

    )

    if not post.image:

        raise Http404("Image not found.")

    try:

        image_file = post.image.open("rb")

    except FileNotFoundError:

        raise Http404("Image not found.")

    response = FileResponse(

        image_file,

        content_type="image/jpeg"

    )

    response["Cache-Control"] = "private, no-store"

    response["X-Content-Type-Options"] = "nosniff"

    return response
@login_required
@require_GET
def my_groups(request):

    layout_template = get_community_layout(
        request.user
    )

    accepted_members = Q(

        memberships__status=GroupMembership.Status.ACCEPTED,

        memberships__member__user__is_active=True,

        memberships__member__user__role__in=[
            CustomUser.Role.FARMER,
            CustomUser.Role.BUYER,
            CustomUser.Role.SELLER,
        ]

    )

    groups = list(

        CommunityGroup.objects.filter(

            pk__in=member_group_ids(request.user),

            is_archived=False

        ).select_related(

            "created_by",
            "created_by__user"

        ).annotate(

            member_count=Count(

                "memberships",

                filter=accepted_members,

                distinct=True

            ),

            farmer_count=Count(

                "memberships",

                filter=accepted_members & Q(

                    memberships__member__user__role=
                        CustomUser.Role.FARMER

                ),

                distinct=True

            )

        ).order_by("-created_at")

    )

    active_groups = 0

    for group in groups:

        group.is_ready = (
            group.farmer_count >= MINIMUM_FARMERS
        )

        group.farmers_needed = max(

            0,

            MINIMUM_FARMERS - group.farmer_count

        )

        group.progress = min(

            100,

            round(
                group.farmer_count / MINIMUM_FARMERS * 100
            )

        )

        group.is_owner = (

            group.created_by.user_id == request.user.pk

        )

        if group.is_ready:

            active_groups += 1

    invitations = GroupMembership.objects.filter(

        member__user=request.user,

        status=GroupMembership.Status.INVITED,

        group__is_archived=False

    ).select_related(

        "group",

        "group__created_by",

        "group__created_by__user"

    ).order_by("-updated_at")

    return render(

        request,

        "community/my_groups.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "groups": groups,

            "invitations": invitations,

            "total_groups": len(groups),

            "active_groups": active_groups,

            "total_invitations": invitations.count(),

            "minimum_farmers": MINIMUM_FARMERS

        }

    )
@login_required
@require_http_methods(["GET", "POST"])
def create_group(request):

    layout_template = get_community_layout(

        request.user

    )

    profile = CommunityProfile.objects.filter(

        user=request.user,

        is_visible=True

    ).first()

    if profile is None:

        messages.warning(

            request,

            "Please enable your community profile before creating a group."

        )

        return redirect("community:edit_profile")

    if request.method == "POST":

        form = CommunityGroupForm(request.POST)

        if form.is_valid():

            try:

                group = create_community_group(

                    user=request.user,

                    name=form.cleaned_data["name"],

                    description=form.cleaned_data["description"]

                )

            except ValidationError as error:

                form.add_error(None, error)

            else:

                messages.success(

                    request,

                    f'Group "{group.name}" created successfully. Invite farmers to activate your group.'

                )

                return redirect("community:my_groups")

    else:

        form = CommunityGroupForm()

    return render(

        request,

        "community/create_group.html",

        {

            "form": form,

            "layout_template": layout_template,

            "community_active": True,

            "minimum_farmers": MINIMUM_FARMERS,

            "is_farmer": (

                request.user.role == CustomUser.Role.FARMER

            )

        }

    )
@login_required
@require_http_methods(["GET", "POST"])
def invite_group_members(request, group_id):

    layout_template = get_community_layout(

        request.user

    )

    group = get_object_or_404(

        CommunityGroup.objects.filter(

            pk__in=group_manager_ids(request.user),

            is_archived=False

        ),

        pk=group_id

    )

    owner_profile = get_object_or_404(

    GroupMembership.objects.select_related("member"),

    group=group,

    member__user=request.user,

    status=GroupMembership.Status.ACCEPTED

    ).member

    if request.method == "POST":

        form = CommunityGroupInvitationForm(

            request.POST

        )

        if form.is_valid():

            try:

                invite_group_member(

                    user=request.user,

                    group_id=group.pk,

                    profile_id=form.cleaned_data["profile_id"]

                )

            except ValidationError as error:

                messages.error(

                    request,

                    "; ".join(error.messages)

                )

            else:

                messages.success(

                    request,

                    "Group invitation sent successfully."

                )

        else:

            messages.error(

                request,

                "Invalid member selection."

            )

        return redirect(

            "community:invite_group_members",

            group_id=group.pk

        )

    accepted_connections = CommunityConnection.objects.filter(

        status=CommunityConnection.Status.ACCEPTED

    )

    connected_profiles = CommunityProfile.objects.filter(

        Q(

            pk__in=accepted_connections.filter(

                member_low=owner_profile

            ).values("member_high_id")

        )

        |

        Q(

            pk__in=accepted_connections.filter(

                member_high=owner_profile

            ).values("member_low_id")

        )

    )

    existing_members = GroupMembership.objects.filter(

        group=group,

        status__in=[

            GroupMembership.Status.INVITED,

            GroupMembership.Status.ACCEPTED

        ]

    ).values("member_id")

    available_members = connected_profiles.filter(

        is_visible=True,

        user__is_active=True,

        user__role__in=[

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER,

        ]

    ).exclude(

        pk__in=existing_members

    ).exclude(

        pk=owner_profile.pk

    ).select_related("user").order_by(

        "display_name"

    )

    available_members = list(available_members)

    available_members.sort(

        key=lambda member: (

            member.user.role != CustomUser.Role.FARMER,

            member.display_name.lower()

        )

    )

    sent_invitations = GroupMembership.objects.filter(

        group=group,

        status=GroupMembership.Status.INVITED,

        member__is_visible=True,

        member__user__is_active=True

    ).select_related(

        "member",

        "member__user"

    ).order_by("-updated_at")

    farmer_count = group_farmer_count(group)

    return render(

        request,

        "community/invite_group_members.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "group": group,

            "available_members": available_members,

            "sent_invitations": sent_invitations,

            "farmer_count": farmer_count,

            "minimum_farmers": MINIMUM_FARMERS,

            "farmers_needed": max(

                0,

                MINIMUM_FARMERS - farmer_count

            ),

            "progress_percent": min(

                100,

                round(

                    farmer_count / MINIMUM_FARMERS * 100

                )

            )

        }

    )
@login_required
@require_POST
def group_invitation_action(request, membership_id):

    get_community_layout(
        request.user
    )

    action = request.POST.get(
        "action", ""
    )

    if action not in ["accept", "decline"]:

        messages.error(

            request,

            "Invalid invitation action."

        )

        return redirect("community:my_groups")

    try:

        membership = respond_to_group_invitation(

            user=request.user,

            membership_id=membership_id,

            action=action

        )

    except ValidationError as error:

        messages.error(

            request,

            "; ".join(error.messages)

        )

    else:

        if action == "accept":

            messages.success(

                request,

                f'You have joined "{membership.group.name}" successfully.'

            )

        else:

            messages.info(

                request,

                "Group invitation declined."

            )

    return redirect("community:my_groups")

@login_required
@require_GET
def group_detail(request, group_id):

    layout_template = get_community_layout(

        request.user

    )

    membership = get_object_or_404(

        GroupMembership.objects.select_related(

            "group",

            "group__created_by",

            "member"

        ),

        group_id=group_id,

        group__is_archived=False,

        member__user=request.user,

        status=GroupMembership.Status.ACCEPTED

    )

    group = membership.group

    is_owner = (

        group.created_by.user_id == request.user.pk

    )

    farmer_count = group_farmer_count(group)

    is_ready = (

        farmer_count >= MINIMUM_FARMERS

    )

    can_publish = (

        is_ready

        and membership.member.is_visible

    )


    # GROUP MEMBERS

    accepted_members = GroupMembership.objects.filter(

        group=group,

        status=GroupMembership.Status.ACCEPTED,

        member__user__is_active=True,

        member__user__role__in=COMMUNITY_ROLES

    )

    total_members = accepted_members.count()

    members = accepted_members.filter(

        member__is_visible=True

    ).select_related(

        "member",

        "member__user"

    ).order_by(

        "member__display_name"

    )


    # PRIVATE GROUP POSTS

    posts = group_posts(

        request.user,

        group

    ).order_by("-created_at")


    # LIKE AND COMMENT COUNTS

    posts = with_post_likes(

        posts,

        request.user

    )

    posts = with_comment_count(posts)


    # PAGINATION

    paginator = Paginator(posts, 10)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    page_obj.object_list = list(page_obj.object_list)


    # POST PERMISSIONS

    for post in page_obj.object_list:

        post.is_owner = (

            post.author.user_id == request.user.pk

        )

        post.can_edit = (

            post.is_owner

            and post.status == CommunityPost.Status.PUBLISHED

        )

        post.is_private = (

            not post.author.is_visible

            or post.status == CommunityPost.Status.HIDDEN

        )


    return render(

        request,

        "community/group_detail.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "group": group,

            "members": members,

            "is_owner": is_owner,

            "can_manage": is_owner or membership.is_admin,

            "is_ready": is_ready,

            "can_publish": can_publish,

            "total_members": total_members,

            "farmer_count": farmer_count,

            "minimum_farmers": MINIMUM_FARMERS,

            "farmers_needed": max(

                0,

                MINIMUM_FARMERS - farmer_count

            ),

            "page_obj": page_obj,

            "total_posts": paginator.count

        }

    )
@login_required
@require_http_methods(["GET", "POST"])
def group_post_form(request, group_id, post_id=None):

    layout_template = get_community_layout(

        request.user

    )

    with transaction.atomic():

        group_queryset = CommunityGroup.objects.filter(

            pk__in=member_group_ids(request.user),

            is_archived=False

        )

        if request.method == "POST":

            group_queryset = group_queryset.select_for_update()

        group = get_object_or_404(

            group_queryset,

            pk=group_id

        )

        try:

            profile = get_group_publishing_profile(

                request.user,

                group

            )

        except ValidationError as error:

            messages.error(

                request,

                "; ".join(error.messages)

            )

            return redirect(

                "community:group_detail",

                group_id=group.pk

            )

        post = None

        if post_id is not None:

            post = get_object_or_404(

                CommunityPost,

                pk=post_id,

                group=group,

                author=profile,

                status=CommunityPost.Status.PUBLISHED

            )

        if request.method == "POST":

            form = CommunityPostForm(

                request.POST,

                request.FILES,

                instance=post

            )

            if form.is_valid():

                saved_post = form.save(commit=False)

                saved_post.author = profile

                saved_post.group = group

                saved_post.status = CommunityPost.Status.PUBLISHED

                saved_post.save()

                if post_id is None:

                    messages.success(

                        request,

                        "Your group post was published successfully."

                    )

                else:

                    messages.success(

                        request,

                        "Your group post was updated successfully."

                    )

                return redirect(

                    "community:group_detail",

                    group_id=group.pk

                )

        else:

            form = CommunityPostForm(

                instance=post

            )

    return render(

        request,

        "community/group_post_form.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "group": group,

            "form": form,

            "post": post,

            "page_title": (

                "Edit Group Post"

                if post_id is not None

                else "Create Group Post"

            ),

            "button_text": (

                "Save Changes"

                if post_id is not None

                else "Publish Post"

            )

        }

    )
@login_required
@require_POST
def delete_group_post(request, group_id, post_id):

    get_community_layout(request.user)

    with transaction.atomic():

        group = get_object_or_404(

            CommunityGroup.objects.select_for_update().filter(

                pk__in=member_group_ids(request.user),

                is_archived=False

            ),

            pk=group_id

        )

        post = get_object_or_404(

            own_posts(request.user).filter(

                group=group

            ),

            pk=post_id

        )

        CommunityPost.objects.filter(

            pk=post.pk

        ).update(

            status=CommunityPost.Status.DELETED,

            updated_at=timezone.now()

        )

    messages.success(

        request,

        "Group post deleted successfully."

    )

    return redirect(

        "community:group_detail",

        group_id=group.pk

    )
@login_required
@require_http_methods(["GET", "POST"])
def manage_group(request, group_id):

    layout_template = get_community_layout(

        request.user

    )

    group = get_object_or_404(

        CommunityGroup.objects.filter(

            pk__in=member_group_ids(request.user),

            is_archived=False

        ),

        pk=group_id

    )

    if not group_manager_ids(request.user).filter(

        group_id=group.pk

    ).exists():

        messages.warning(

            request,

            "You do not currently have admin permission to manage this group."

        )

        return redirect(

            "community:group_detail",

            group_id=group.pk

        )

    if request.method == "POST":

        form = CommunityGroupForm(

            request.POST

        )

        if form.is_valid():

            try:

                update_community_group(

                    user=request.user,

                    group_id=group.pk,

                    name=form.cleaned_data["name"],

                    description=form.cleaned_data["description"]

                )

            except ValidationError as error:

                form.add_error(None, error)

            else:

                messages.success(

                    request,

                    "Group information updated successfully."

                )

                return redirect(

                    "community:manage_group",

                    group_id=group.pk

                )

    else:

        form = CommunityGroupForm(

            initial={

                "name": group.name,

                "description": group.description

            }

        )

    members = GroupMembership.objects.filter(

        group=group,

        status=GroupMembership.Status.ACCEPTED

    ).select_related(

        "member",

        "member__user"

    ).order_by("created_at")

    return render(

        request,

        "community/manage_group.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "group": group,

            "form": form,

            "members": members,

            "farmer_count": group_farmer_count(group),

            "minimum_farmers": MINIMUM_FARMERS,
            "is_owner": group.created_by.user_id == request.user.pk,
        }

    )
@login_required
@require_POST
def remove_group_member_action(request, group_id, membership_id):

    get_community_layout(request.user)

    group = get_object_or_404(

        CommunityGroup.objects.filter(

           pk__in=group_manager_ids(request.user),

            is_archived=False

        ),

        pk=group_id

    )

    try:

        remove_group_member(

            user=request.user,

            group_id=group.pk,

            membership_id=membership_id

        )

    except ValidationError as error:

        messages.error(

            request,

            "; ".join(error.messages)

        )

    else:

        messages.success(

            request,

            "Member removed from the group."

        )

    return redirect(

        "community:manage_group",

        group_id=group.pk

    )
@login_required
@require_POST
def leave_group(request, group_id):

    get_community_layout(request.user)

    try:

        leave_community_group(

            user=request.user,

            group_id=group_id

        )

    except ValidationError as error:

        messages.error(

            request,

            "; ".join(error.messages)

        )

    else:

        messages.success(

            request,

            "You have left the group successfully."

        )

    return redirect("community:my_groups")
@login_required
@require_POST
def group_admin_action(request, group_id, membership_id):

    get_community_layout(request.user)

    group = get_object_or_404(

        CommunityGroup,

        pk=group_id,

        created_by__user=request.user,

        is_archived=False

    )

    action = request.POST.get("action", "")

    if action not in ["promote", "demote"]:

        messages.error(request, "Invalid admin action.")

        return redirect(

            "community:manage_group",

            group_id=group.pk

        )

    try:

        set_group_admin(

            user=request.user,

            group_id=group.pk,

            membership_id=membership_id,

            make_admin=(action == "promote")

        )

    except ValidationError as error:

        messages.error(

            request,

            "; ".join(error.messages)

        )

    else:

        if action == "promote":

            messages.success(

                request,

                "Member promoted to group admin."

            )

        else:

            messages.success(

                request,

                "Group admin permission removed."

            )

    return redirect(

        "community:manage_group",

        group_id=group.pk

    )
@login_required
@require_POST
def post_like_action(request, pk):

    get_community_layout(request.user)

    action = request.POST.get("action", "")

    is_ajax = (

        request.headers.get("X-Requested-With") == "XMLHttpRequest"

        or "application/json" in request.headers.get("Accept", "")

    )

    try:

        post = set_post_like(

            user=request.user,

            post_id=pk,

            action=action

        )

    except ValidationError as error:

        if is_ajax:

            return JsonResponse(

                {

                    "success": False,

                    "message": "; ".join(error.messages)

                },

                status=400

            )

        messages.error(

            request,

            "; ".join(error.messages)

        )

        return redirect("community:feed")


    if is_ajax:

        return JsonResponse({

            "success": True,

            "liked": post.likes.filter(

                user=request.user

            ).exists(),

            "like_count": post.likes.count()

        })


    if post.group_id is not None:

        return redirect(

            "community:group_detail",

            group_id=post.group_id

        )

    return redirect("community:feed")
@login_required
@require_http_methods(["GET", "POST"])
def post_discussion(request, pk):

    layout_template = get_community_layout(

        request.user

    )

    post = get_discussion_post(

        request.user,

        pk

    )

    can_comment = CommunityProfile.objects.filter(

        user=request.user,

        is_visible=True

    ).exists()

    if post.group_id is not None:

        can_comment = (

            can_comment

            and group_farmer_count(post.group) >= MINIMUM_FARMERS

        )

        back_url = reverse(

            "community:group_detail",

            args=[post.group_id]

        )

    else:

        back_url = reverse("community:feed")


    if request.method == "POST":

        form = CommunityCommentForm(request.POST)

        if not can_comment:

            messages.error(

                request,

                "You cannot publish comments at this time."

            )

        elif form.is_valid():

            try:

                create_post_comment(

                    user=request.user,

                    post_id=post.pk,

                    content=form.cleaned_data["content"],

                    parent_id=form.cleaned_data["parent_id"]

                )

            except ValidationError as error:

                messages.error(

                    request,

                    "; ".join(error.messages)

                )

            else:

                messages.success(

                    request,

                    "Comment posted successfully."

                )

        else:

            messages.error(

                request,

                "Please enter a valid comment of up to 1000 characters."

            )

        return redirect(

            "community:post_discussion",

            pk=post.pk

        )


    comments = visible_post_comments(post)

    top_comments = comments.filter(

        parent__isnull=True

    ).prefetch_related(

        Prefetch(

            "replies",

            queryset=comments.filter(

                parent__isnull=False

            ).order_by("created_at"),

            to_attr="visible_replies"

        )

    ).order_by("-created_at")

    paginator = Paginator(top_comments, 10)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "community/post_discussion.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "post": post,

            "page_obj": page_obj,

            "can_comment": can_comment,

            "comment_count": comments.count(),

            "back_url": back_url

        }

    )
@login_required
@require_http_methods(["GET", "POST"])
def edit_comment(request, post_id, comment_id):

    layout_template = get_community_layout(

        request.user

    )

    comment = get_owned_discussion_comment(

        request.user,

        post_id,

        comment_id

    )

    try:

        get_comment_publishing_profile(

            request.user,

            comment.post

        )

    except ValidationError as error:

        messages.error(

            request,

            "; ".join(error.messages)

        )

        return redirect(

            "community:post_discussion",

            pk=post_id

        )


    if request.method == "POST":

        form = CommunityCommentForm(request.POST)

        if form.is_valid():

            try:

                update_post_comment(

                    user=request.user,

                    post_id=post_id,

                    comment_id=comment_id,

                    content=form.cleaned_data["content"]

                )

            except ValidationError as error:

                form.add_error(None, error)

            else:

                messages.success(

                    request,

                    "Comment updated successfully."

                )

                return redirect(

                    "community:post_discussion",

                    pk=post_id

                )

    else:

        form = CommunityCommentForm(

            initial={

                "content": comment.content

            }

        )

    return render(

        request,

        "community/edit_comment.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "comment": comment,

            "form": form,

            "post_id": post_id

        }

    )
@login_required
@require_POST
def delete_comment(request, post_id, comment_id):

    get_community_layout(request.user)

    delete_post_comment(

        user=request.user,

        post_id=post_id,

        comment_id=comment_id

    )

    messages.success(

        request,

        "Comment deleted successfully."

    )

    return redirect(

        "community:post_discussion",

        pk=post_id

    )
@login_required
@require_http_methods(["GET", "POST"])
def report_content(request, post_id, comment_id=None):

    layout_template = get_community_layout(

        request.user

    )

    post, comment = get_report_target(

        request.user,

        post_id,

        comment_id

    )

    author = (

        comment.author

        if comment is not None

        else post.author

    )

    if author.user_id == request.user.pk:

        messages.warning(

            request,

            "You cannot report your own content."

        )

        return redirect(

            "community:post_discussion",

            pk=post.pk

        )

    if request.method == "POST":

        form = CommunityReportForm(

            request.POST

        )

        if form.is_valid():

            try:

                create_community_report(

                    user=request.user,

                    post_id=post.pk,

                    comment_id=comment_id,

                    reason=form.cleaned_data["reason"],

                    details=form.cleaned_data["details"]

                )

            except ValidationError as error:

                form.add_error(None, error)

            else:

                messages.success(

                    request,

                    "Your report has been submitted for review."

                )

                return redirect(

                    "community:post_discussion",

                    pk=post.pk

                )

    else:

        form = CommunityReportForm()

    return render(

        request,

        "community/report_content.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "form": form,

            "post": post,

            "comment": comment,

            "report_type": (

                "Comment"

                if comment is not None

                else "Post"

            )

        }

    )

@login_required
@require_http_methods(["GET", "POST"])
def group_reports(request, group_id):

    layout_template = get_community_layout(

        request.user

    )

    group = get_object_or_404(

        CommunityGroup.objects.filter(

            pk__in=member_group_ids(request.user),

            is_archived=False

        ),

        pk=group_id

    )

    if not group_manager_ids(request.user).filter(

        group_id=group.pk

    ).exists():

        messages.warning(

            request,

            "You do not have permission to review group reports."

        )

        return redirect(

            "community:group_detail",

            group_id=group.pk

        )


    if request.method == "POST":

        form = GroupReportReviewForm(request.POST)

        if form.is_valid():

            try:

                review_group_report(

                    user=request.user,

                    group_id=group.pk,

                    report_id=form.cleaned_data["report_id"],

                    action=form.cleaned_data["action"]

                )

            except ValidationError as error:

                messages.error(

                    request,

                    "; ".join(error.messages)

                )

            else:

                messages.success(

                    request,

                    "Report reviewed successfully."

                )

        else:

            messages.error(

                request,

                "Invalid moderation request."

            )

        return redirect(

            "community:group_reports",

            group_id=group.pk

        )


    reports = CommunityReport.objects.filter(

        post__group=group

    ).select_related(

        "post",

        "post__author__user",

        "comment",

        "comment__author__user"

    )

    pending_count = reports.filter(

        status=CommunityReport.Status.PENDING

    ).count()

    resolved_count = reports.filter(

        status=CommunityReport.Status.RESOLVED

    ).count()

    dismissed_count = reports.filter(

        status=CommunityReport.Status.DISMISSED

    ).count()

    selected_status = request.GET.get(

        "status",

        "pending"

    )

    if selected_status not in [

        "pending",

        "resolved",

        "dismissed",

        "all"

    ]:

        selected_status = "pending"

    if selected_status != "all":

        reports = reports.filter(

            status=selected_status

        )

    paginator = Paginator(

        reports.order_by("-created_at"),

        10

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    page_obj.object_list = list(page_obj.object_list)

    for report in page_obj.object_list:

        target_author = (

            report.comment.author

            if report.comment_id is not None

            else report.post.author

        )

        report.can_review = (

            report.status == CommunityReport.Status.PENDING

            and target_author.user_id != request.user.pk

        )

    return render(

        request,

        "community/group_reports.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "group": group,

            "page_obj": page_obj,

            "pending_count": pending_count,

            "resolved_count": resolved_count,

            "dismissed_count": dismissed_count,

            "selected_status": selected_status

        }

    )
@login_required(login_url="admin:login")
@require_http_methods(["GET", "POST"])
def public_report_review(request):

    reports = public_reports_for_staff(request.user)

    if request.method == "POST":

        form = GroupReportReviewForm(request.POST)

        if form.is_valid():

            try:

                review_public_report(
                    user=request.user,
                    report_id=form.cleaned_data["report_id"],
                    action=form.cleaned_data["action"]
                )

            except ValidationError as error:

                messages.error(
                    request,
                    "; ".join(error.messages)
                )

            else:

                messages.success(
                    request,
                    "Report reviewed successfully."
                )

        else:

            messages.error(
                request,
                "Invalid moderation request."
            )

        return redirect("community:public_report_review")

    total_reports = reports.count()

    pending_reports = reports.filter(
        status=CommunityReport.Status.PENDING
    ).count()

    resolved_reports = reports.filter(
        status=CommunityReport.Status.RESOLVED
    ).count()

    dismissed_reports = reports.filter(
        status=CommunityReport.Status.DISMISSED
    ).count()

    selected_status = request.GET.get("status", "pending")

    if selected_status not in [
        "all", "pending", "resolved", "dismissed"
    ]:

        selected_status = "pending"

    if selected_status != "all":

        reports = reports.filter(status=selected_status)

    reports = reports.select_related(
        "post",
        "post__author",
        "comment",
        "comment__author",
        "reviewed_by"
    ).order_by("-created_at", "-pk")

    paginator = Paginator(reports, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    for report in page_obj:

        author = (
            report.comment.author
            if report.comment_id
            else report.post.author
        )

        report.can_review = (
            report.status == CommunityReport.Status.PENDING
            and author.user_id != request.user.pk
        )

    status_options = [

        {

            "value": value,

            "label": label,

            "selected": selected_status == value

        }

        for value, label in [

            ("all", "All Reports"),

            ("pending", "Pending"),

            ("resolved", "Resolved"),

            ("dismissed", "Dismissed")

        ]

    ]

    template_name = (

        "administration/community_reports.html"

        if request.user.is_superuser

        else "community/public_report_review.html"

    )

    return render(

        request,

        template_name,

        {

            "page_obj": page_obj,

            "total_reports": total_reports,

            "pending_reports": pending_reports,

            "resolved_reports": resolved_reports,

            "dismissed_reports": dismissed_reports,

            "selected_status": selected_status,

            "status_options": status_options,

            "admin_community_active": True

        }

    )


@login_required(login_url="admin:login")
@require_GET
def public_report_image(request, report_id):

    report = get_object_or_404(
        public_reports_for_staff(request.user).select_related("post"),
        pk=report_id
    )

    if not report.post.image:

        raise Http404

    try:

        image = report.post.image.open("rb")

    except FileNotFoundError:

        raise Http404

    response = FileResponse(
        image,
        content_type="image/jpeg"
    )

    response["Cache-Control"] = "private, no-store"

    response["X-Content-Type-Options"] = "nosniff"

    return response
@login_required
@require_POST
def member_block_action(request, pk):

    get_community_layout(request.user)

    action = request.POST.get("action", "")

    if action == "block":

        member = get_object_or_404(

            CommunityProfile.objects.filter(
                is_visible=True,
                user__is_active=True,
                user__role__in=COMMUNITY_ROLES
            ),

            pk=pk

        )

        try:

            block_user(
                user=request.user,
                target_user_id=member.user_id
            )

        except ValidationError as error:

            messages.error(
                request,
                "; ".join(error.messages)
            )

        else:

            messages.success(
                request,
                "Community member blocked successfully."
            )

    elif action == "unblock":

        member = get_object_or_404(

            CommunityProfile.objects.filter(

                user__community_blocks_received__blocker=request.user

            ),

            pk=pk

        )

        unblock_user(
            user=request.user,
            target_user_id=member.user_id
        )

        messages.success(
            request,
            "Community member unblocked successfully."
        )

    else:

        messages.error(
            request,
            "Invalid action."
        )

        return redirect("community:members")

    if (
        member.is_visible
        and member.user.is_active
        and member.user.role in COMMUNITY_ROLES
    ):

        return redirect(
            "community:member_detail",
            pk=member.pk
        )

    return redirect("community:blocked_members")
@login_required
@require_GET
def blocked_members(request):

    layout_template = get_community_layout(request.user)

    blocks = get_blocked_users(
        request.user
    ).select_related(
        "blocked__community_profile"
    )

    paginator = Paginator(blocks, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    for block in page_obj:

        profile = getattr(
            block.blocked,
            "community_profile",
            None
        )

        if (
            profile
            and profile.is_visible
            and block.blocked.is_active
            and block.blocked.role in COMMUNITY_ROLES
        ):

            block.display_name = profile.display_name

            block.role_label = (
                block.blocked.get_role_display()
            )

        else:

            block.display_name = "Unavailable community member"

            block.role_label = "Profile unavailable"

    return render(

        request,

        "community/blocked_members.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "page_obj": page_obj,

            "total_blocked": paginator.count

        }

    )


@login_required
@require_POST
def unblock_blocked_member(request, block_id):

    get_community_layout(request.user)

    block = get_object_or_404(

        CommunityBlock,

        pk=block_id,

        blocker=request.user

    )

    unblock_user(

        user=request.user,

        target_user_id=block.blocked_id

    )

    messages.success(

        request,

        "Community member unblocked successfully."

    )

    return redirect(

        "community:blocked_members"

    )
@login_required
@never_cache
@require_GET
def private_inbox(request):

    layout_template = get_community_layout(
        request.user
    )

    try:

        conversations = get_private_conversations(
            request.user
        )

        unread_messages = get_unread_message_count(
            request.user
        )

    except ValidationError as error:

        messages.warning(

            request,

            "; ".join(error.messages)

        )

        return redirect(
            "community:edit_profile"
        )

    paginator = Paginator(conversations, 15)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    for conversation in page_obj:

        connection = conversation.connection

        if connection.member_low.user_id == request.user.pk:

            other = connection.member_high

        else:

            other = connection.member_low

        if (

            other.is_visible

            and other.user.is_active

            and other.user.role in COMMUNITY_ROLES

        ):

            conversation.other_name = other.display_name

            conversation.other_role = (
                other.user.get_role_display()
            )

        else:

            conversation.other_name = "Unavailable community member"

            conversation.other_role = "Profile unavailable"

    return render(

        request,

        "community/private_inbox.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "page_obj": page_obj,

            "total_conversations": paginator.count,

            "unread_messages": unread_messages

        }

    )
@login_required
@require_POST
def start_message_conversation(request, pk):

    try:

        conversation = start_private_conversation(

            user=request.user,

            target_profile_id=pk

        )

    except ValidationError as error:

        messages.error(

            request,

            "; ".join(error.messages)

        )

        return redirect(
            "community:members"
        )

    return redirect(

        "community:private_conversation",

        conversation_id=conversation.pk

    )
@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def private_conversation(request, conversation_id):

    layout_template = get_community_layout(
        request.user
    )

    try:

        conversation = get_private_conversation(

            request.user,

            conversation_id

        )

    except ValidationError as error:

        messages.warning(

            request,

            "; ".join(error.messages)

        )

        return redirect(
            "community:edit_profile"
        )

    if request.method == "POST":

        form = CommunityMessageForm(
            request.POST
        )

        if form.is_valid():

            try:

                send_direct_message(

                    user=request.user,

                    conversation_id=conversation.pk,

                    content=form.cleaned_data["content"]

                )

            except ValidationError as error:

                form.add_error(None, error)

            else:

                return redirect(

                    "community:private_conversation",

                    conversation_id=conversation.pk

                )

    else:

        form = CommunityMessageForm()

    connection = conversation.connection

    if connection.member_low.user_id == request.user.pk:

        other = connection.member_high

    else:

        other = connection.member_low

    if (

        other.is_visible

        and other.user.is_active

        and other.user.role in COMMUNITY_ROLES

    ):

        other_name = other.display_name

        other_role = other.user.get_role_display()

        other_profile_id = other.pk

    else:

        other_name = "Unavailable community member"

        other_role = "Profile unavailable"

        other_profile_id = None

    chat_messages = get_conversation_messages(

        request.user,

        conversation.pk

    ).order_by("-pk")

    paginator = Paginator(chat_messages, 30)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    page_obj.object_list = list(

        reversed(list(page_obj.object_list))

    )

    for chat_message in page_obj.object_list:

        chat_message.is_mine = (

            chat_message.sender.user_id == request.user.pk

        )

    latest_message_id = max(

        (message.pk for message in page_obj.object_list),

        default=0

    )

    can_send = can_send_private_message(

        request.user,

        conversation.pk

    )

    return render(

        request,

        "community/private_conversation.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "conversation": conversation,

            "other_name": other_name,

            "other_role": other_role,

            "other_profile_id": other_profile_id,

            "page_obj": page_obj,

            "form": form,

            "can_send": can_send,

            "latest_message_id": latest_message_id,

            "total_messages": paginator.count

        }

    )
@login_required
@require_POST
def mark_private_messages_read(

    request,

    conversation_id

):

    conversation = get_private_conversation(

        request.user,

        conversation_id

    )

    form = CommunityMessageReadForm(
        request.POST
    )

    if form.is_valid():

        mark_conversation_read(

            user=request.user,

            conversation_id=conversation.pk,

            through_message_id=form.cleaned_data[
                "through_message_id"
            ]

        )

    else:

        messages.error(

            request,

            "Invalid message reference."

        )

    return redirect(

        "community:private_conversation",

        conversation_id=conversation.pk

    )
@login_required
@require_POST
def delete_private_message(request, conversation_id, message_id):

    try:

        delete_direct_message(

            user=request.user,

            conversation_id=conversation_id,

            message_id=message_id

        )

    except ValidationError as error:

        messages.warning(

            request,

            "; ".join(error.messages)

        )

        return redirect("community:private_inbox")

    messages.success(

        request,

        "Message deleted successfully."

    )

    return redirect(

        "community:private_conversation",

        conversation_id=conversation_id

    )
def get_chat_member(conversation, user):

    connection = conversation.connection

    if connection.member_low.user_id == user.pk:

        other_member = connection.member_high

    else:

        other_member = connection.member_low

    if (

        other_member.is_visible

        and other_member.user.is_active

        and other_member.user.role in COMMUNITY_ROLES

    ):

        return {

            "name": other_member.display_name,

            "role": other_member.user.get_role_display(),

            "profile_id": other_member.pk

        }

    return {

        "name": "Unavailable community member",

        "role": "Profile unavailable",

        "profile_id": None

    }
@login_required
@require_GET
def private_inbox(request):

    layout_template = get_community_layout(

        request.user

    )

    try:

        conversations = get_private_conversations(

            request.user

        )

        unread_messages = get_unread_message_count(

            request.user

        )

    except ValidationError as error:

        messages.warning(

            request,

            "; ".join(error.messages)

        )

        return redirect("community:edit_profile")

    paginator = Paginator(conversations, 15)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    for conversation in page_obj:

        conversation.other_member = get_chat_member(

            conversation,

            request.user

        )

    return render(

        request,

        "community/private_inbox.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "messages_active": True,

            "page_obj": page_obj,

            "total_conversations": paginator.count,

            "unread_messages": unread_messages

        }

    )
@login_required
@require_POST
def start_message_conversation(request, pk):

    try:

        conversation = start_private_conversation(

            user=request.user,

            target_profile_id=pk

        )

    except ValidationError as error:

        messages.error(

            request,

            "; ".join(error.messages)

        )

        return redirect("community:members")

    return redirect(

        "community:private_conversation",

        conversation_id=conversation.pk

    )
@login_required
@require_http_methods(["GET", "POST"])
def private_conversation(request, conversation_id):

    layout_template = get_community_layout(

        request.user

    )

    try:

        conversation = get_private_conversation(

            request.user,

            conversation_id

        )

    except ValidationError as error:

        messages.warning(

            request,

            "; ".join(error.messages)

        )

        return redirect("community:edit_profile")

    if request.method == "POST":

        form = CommunityMessageForm(request.POST)

        if form.is_valid():

            try:

                send_direct_message(

                    user=request.user,

                    conversation_id=conversation.pk,

                    content=form.cleaned_data["content"]

                )

            except ValidationError as error:

                form.add_error(None, error)

            else:

                return redirect(

                    "community:private_conversation",

                    conversation_id=conversation.pk

                )

    else:

        form = CommunityMessageForm()

    chat_messages = get_conversation_messages(

        request.user,

        conversation.pk

    ).order_by("-pk")

    paginator = Paginator(chat_messages, 30)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    page_obj.object_list = list(

        reversed(list(page_obj.object_list))

    )

    latest_visible_message_id = 0

    for chat_message in page_obj.object_list:

        chat_message.is_mine = (

            chat_message.sender.user_id == request.user.pk

        )

        latest_visible_message_id = max(

            latest_visible_message_id,

            chat_message.pk

        )

    other_member = get_chat_member(

        conversation,

        request.user

    )

    can_send = can_send_private_message(

        request.user,

        conversation.pk

    )

    return render(

        request,

        "community/private_conversation.html",

        {

            "layout_template": layout_template,

            "community_active": True,

            "messages_active": True,

            "conversation": conversation,

            "other_member": other_member,

            "page_obj": page_obj,

            "form": form,

            "can_send": can_send,

            "latest_visible_message_id": latest_visible_message_id

        }

    )
@login_required
@require_POST
def delete_private_message(

    request,

    conversation_id,

    message_id

):

    try:

        delete_direct_message(

            user=request.user,

            conversation_id=conversation_id,

            message_id=message_id

        )

    except ValidationError as error:

        messages.warning(

            request,

            "; ".join(error.messages)

        )

        return redirect("community:private_inbox")

    messages.success(

        request,

        "Message deleted successfully."

    )

    return redirect(

        "community:private_conversation",

        conversation_id=conversation_id

    )
@login_required
@require_POST
def mark_private_messages_read(request, conversation_id):

    form = CommunityMessageReadForm(request.POST)

    if form.is_valid():

        try:

            mark_conversation_read(

                user=request.user,

                conversation_id=conversation_id,

                through_message_id=form.cleaned_data["through_message_id"]

            )

        except ValidationError as error:

            messages.warning(

                request,

                "; ".join(error.messages)

            )

            return redirect("community:private_inbox")

    else:

        messages.error(

            request,

            "Invalid message reference."

        )

    return redirect(

        "community:private_conversation",

        conversation_id=conversation_id

    )
@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def private_chat_live(request, conversation_id):

    try:

        conversation = get_private_conversation(

            request.user,

            conversation_id

        )

        if request.method == "POST":

            action = request.POST.get("action", "")

            if action == "send":

                form = CommunityMessageForm(request.POST)

                if not form.is_valid():

                    return JsonResponse({

                        "status": "error",

                        "message": "Enter a valid message of up to 2000 characters."

                    }, status=400)

                send_direct_message(

                    user=request.user,

                    conversation_id=conversation.pk,

                    content=form.cleaned_data["content"]

                )

            elif action == "read":

                form = CommunityMessageReadForm(request.POST)

                if not form.is_valid():

                    return JsonResponse({

                        "status": "error",

                        "message": "Invalid message reference."

                    }, status=400)

                mark_conversation_read(

                    user=request.user,

                    conversation_id=conversation.pk,

                    through_message_id=form.cleaned_data["through_message_id"]

                )

                return JsonResponse({

                    "status": "success"

                })

            else:

                return JsonResponse({

                    "status": "error",

                    "message": "Invalid messaging action."

                }, status=400)

        rows = list(

            get_conversation_messages(

                request.user,

                conversation.pk

            ).order_by("-pk")[:31]

        )

        has_older = len(rows) > 30

        chat_messages = list(reversed(rows[:30]))

        message_data = []

        latest_id = 0

        has_unread = False

        for message in chat_messages:

            is_mine = (

                message.sender.user_id == request.user.pk

            )

            if not is_mine and message.read_at is None:

                has_unread = True

            latest_id = max(latest_id, message.pk)

            message_data.append({

                "id": message.pk,

                "content": message.content,

                "created_at": timezone.localtime(

                    message.created_at

                ).strftime("%d %b, %I:%M %p"),

                "is_mine": is_mine,

                "is_read": message.read_at is not None,

                "delete_url": (

                    reverse(

                        "community:delete_private_message",

                        kwargs={

                            "conversation_id": conversation.pk,

                            "message_id": message.pk

                        }

                    )

                    if is_mine else None

                )

            })

        return JsonResponse({

            "status": "success",

            "messages": message_data,

            "latest_id": latest_id,

            "has_older": has_older,

            "has_unread": has_unread,

            "can_send": can_send_private_message(

                request.user,

                conversation.pk

            )

        })

    except ValidationError as error:

        return JsonResponse({

            "status": "error",

            "message": "; ".join(error.messages)

        }, status=400)
@login_required
@never_cache
@require_GET
def private_unread_count(request):

    get_community_layout(request.user)

    try:

        unread_count = get_unread_message_count(

            request.user

        )

    except ValidationError:

        unread_count = 0

    return JsonResponse({

        "status": "success",

        "unread_count": unread_count

    })