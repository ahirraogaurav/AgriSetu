from django.core.exceptions import PermissionDenied
from .block_service import exclude_blocked_users
from accounts.models import CustomUser
import re

from .models import CommunityProfile

def get_community_layout(user):

    if not user.is_authenticated or not user.is_active:

        raise PermissionDenied

    layouts = {

        CustomUser.Role.FARMER:
            "layouts/farmer_base.html",

        CustomUser.Role.BUYER:
            "layouts/buyer_base.html",

        CustomUser.Role.SELLER:
            "layouts/seller_base.html"

    }

    layout = layouts.get(user.role)

    if layout is None:

        raise PermissionDenied

    return layout


def get_role_profile(user):

    profile_names = {

        CustomUser.Role.FARMER: "farmer_profile",

        CustomUser.Role.BUYER: "buyer_profile",

        CustomUser.Role.SELLER: "seller_profile"

    }

    profile_name = profile_names.get(user.role)

    if not profile_name:

        return None

    return getattr(user, profile_name, None)


def get_user_location(user):

    profile = get_role_profile(user)

    return {

        "state": getattr(profile, "state", "") or "",

        "district": getattr(profile, "district", "") or "",

        "village": getattr(profile, "village", "") or ""

    }


def get_public_location(community_profile):

    if not community_profile.is_visible:

        return ""

    location = get_user_location(
        community_profile.user
    )

    visible_location = []

    if community_profile.show_village:

        if location["village"]:

            visible_location.append(location["village"])

    if community_profile.show_district:

        if location["district"]:

            visible_location.append(location["district"])

    if community_profile.show_state:

        if location["state"]:

            visible_location.append(location["state"])

    return ", ".join(visible_location)
COMMUNITY_ROLES = [

    CustomUser.Role.FARMER,

    CustomUser.Role.BUYER,

    CustomUser.Role.SELLER

]


def normalize_text(value):

    return " ".join(

        str(value or "").casefold().split()

    )


def extract_interests(value):

    return {

        normalize_text(item)

        for item in re.split(r"[,;]", value or "")

        if item.strip()

    }


def visible_community_profiles():

    return CommunityProfile.objects.filter(

        is_visible=True,

        user__is_active=True,

        user__role__in=COMMUNITY_ROLES

    ).select_related(

        "user",

        "user__farmer_profile",

        "user__buyer_profile",

        "user__seller_profile"

    )


def get_shared_location(profile):

    location = {

        "state": "",

        "district": "",

        "village": ""

    }

    if not profile.is_visible:

        return location

    actual_location = get_user_location(profile.user)

    if profile.show_state:

        location["state"] = actual_location["state"]

        if profile.show_district:

            location["district"] = actual_location["district"]

            if profile.show_village:

                location["village"] = actual_location["village"]

    return location


def get_location_rank(viewer_location, member_location):

    viewer = {

        key: normalize_text(value)

        for key, value in viewer_location.items()

    }

    member = {

        key: normalize_text(value)

        for key, value in member_location.items()

    }

    same_state = (

        viewer.get("state")

        and viewer.get("state") == member.get("state")

    )

    same_district = (

        same_state

        and viewer.get("district")

        and viewer.get("district") == member.get("district")

    )

    same_village = (

        same_district

        and viewer.get("village")

        and viewer.get("village") == member.get("village")

    )

    if same_village:

        return 3, "Same Village"

    if same_district:

        return 2, "Same District"

    if same_state:

        return 1, "Same State"

    return 0, ""


def build_member_card(

    profile,

    viewer_location=None,

    viewer_interests=None

):

    shared_location = get_shared_location(profile)

    rank, match_label = get_location_rank(

        viewer_location or {},

        shared_location

    )

    public_location = ", ".join(

        shared_location[key]

        for key in ["village", "district", "state"]

        if shared_location[key]

    )

    member_interests = extract_interests(profile.interests)

    common_interests = (

        (viewer_interests or set())

        & member_interests

    )

    icons = {

        CustomUser.Role.FARMER: "bi-flower1",

        CustomUser.Role.BUYER: "bi-bag",

        CustomUser.Role.SELLER: "bi-shop"

    }

    return {

        "profile_id": profile.pk,

        "display_name": profile.display_name,

        "bio": profile.bio,

        "interests": profile.interests,

        "role": profile.user.role,

        "role_label": profile.user.get_role_display(),

        "icon": icons.get(

            profile.user.role,

            "bi-person"

        ),

        "public_location": public_location,

        "location_rank": rank,

        "match_label": match_label,

        "shared_interests": ", ".join(
            sorted(common_interests)
        ),

        "interest_count": len(common_interests),

        "allow_connection_requests": (
            profile.allow_connection_requests
        )

    }


def discover_members(user, query="", role=""):

    get_community_layout(user)

    viewer_location = get_user_location(user)

    viewer_profile = CommunityProfile.objects.filter(

        user=user

    ).first()

    viewer_interests = extract_interests(

        viewer_profile.interests

        if viewer_profile

        else ""

    )

    members = visible_community_profiles().exclude(

        user=user

    )
    members = exclude_blocked_users(

    queryset=members,

    user=user,

    user_field="user_id"

)

    if role in COMMUNITY_ROLES:

        members = members.filter(user__role=role)

    query = normalize_text(query)[:100]

    results = []

    for profile in members:

        member = build_member_card(

            profile,

            viewer_location,

            viewer_interests

        )

        searchable_text = normalize_text(

            " ".join([

                member["display_name"],

                member["role_label"],

                member["bio"],

                member["interests"],

                member["public_location"]

            ])

        )

        if query and query not in searchable_text:

            continue

        results.append(member)

    results.sort(

        key=lambda member: (

            -member["location_rank"],

            -member["interest_count"],

            normalize_text(member["display_name"]),

            member["profile_id"]

        )

    )

    return results