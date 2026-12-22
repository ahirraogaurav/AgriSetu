from .catalogue_service import get_available_crop_listings


MAX_COMPARISON_ITEMS = 4


def get_comparison_key(request):

    return f"buyer_crop_comparison_{request.user.pk}"


def get_comparison_ids(request):

    values = request.session.get(

        get_comparison_key(request),

        []

    )

    if not isinstance(values, list):

        return []

    ids = []

    for value in values:

        if (

            type(value) is int

            and value > 0

            and value not in ids

        ):

            ids.append(value)

    return ids[:MAX_COMPARISON_ITEMS]


def get_comparison_listings(request):

    ids = get_comparison_ids(request)

    if not ids:

        return []

    listings = {

        listing.pk: listing

        for listing in get_available_crop_listings().filter(

            pk__in=ids

        )

    }

    return [

        listings[pk]

        for pk in ids

        if pk in listings

    ]


def save_comparison_ids(request, ids):

    request.session[

        get_comparison_key(request)

    ] = ids[:MAX_COMPARISON_ITEMS]


def clear_comparison(request):

    request.session.pop(

        get_comparison_key(request),

        None

    )