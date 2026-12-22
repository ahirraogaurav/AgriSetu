from django.core.exceptions import ValidationError
from django.db.models import Avg, Count
from django.db import transaction
from django.db.models import Exists, OuterRef, F
from marketplace.models import ReviewReport
from django.db.models import (

    Avg,

    Count,

    OuterRef,

    Subquery,

    IntegerField,

    FloatField,

    Value

)

from django.db.models.functions import Coalesce
from accounts.models import CustomUser

from marketplace.models import (

    CropOrder,

    CropReview,

    ProductOrder,

    ProductOrderItem,

    ProductReview

)


def validate_reviewer(reviewer, allowed_roles):

    if (

        not reviewer.is_authenticated

        or not reviewer.is_active

        or reviewer.role not in allowed_roles

    ):

        raise ValidationError(

            "You are not allowed to submit this review."

        )


def validate_review_data(rating, comment):

    if (

        isinstance(rating, bool)

        or not isinstance(rating, int)

        or rating < 1

        or rating > 5

    ):

        raise ValidationError(

            "Rating must be between 1 and 5."

        )

    if not isinstance(comment, str):

        raise ValidationError(

            "Invalid review comment."

        )

    comment = comment.strip()

    if len(comment) > 1000:

        raise ValidationError(

            "Review comments cannot exceed 1000 characters."

        )

    return rating, comment


@transaction.atomic
def submit_crop_review(

    reviewer,

    order_id,

    rating,

    comment=""

):

    validate_reviewer(

        reviewer,

        [CustomUser.Role.BUYER]

    )

    rating, comment = validate_review_data(

        rating,

        comment

    )

    order = CropOrder.objects.select_for_update().filter(

        pk=order_id,

        purchase_request__buyer=reviewer

    ).first()

    if order is None:

        raise ValidationError(

            "Crop order not found."

        )

    if order.status != CropOrder.Status.COMPLETED:

        raise ValidationError(

            "You can only review completed crop orders."

        )

    review, created = CropReview.objects.get_or_create(

        order=order,

        defaults={

            "rating": rating,

            "comment": comment

        }

    )

    if not created:

        raise ValidationError(

            "You have already reviewed this crop order."

        )

    return review


@transaction.atomic
def submit_product_review(

    reviewer,

    order_item_id,

    rating,

    comment=""

):

    validate_reviewer(

        reviewer,

        [

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER

        ]

    )

    rating, comment = validate_review_data(

        rating,

        comment

    )

    order_item = ProductOrderItem.objects.select_for_update().select_related(

        "order"

    ).filter(

        pk=order_item_id,

        order__checkout__customer=reviewer

    ).first()

    if order_item is None:

        raise ValidationError(

            "Purchased product not found."

        )

    if order_item.order.status != ProductOrder.Status.COMPLETED:

        raise ValidationError(

            "You can only review completed product orders."

        )

    review, created = ProductReview.objects.get_or_create(

        order_item=order_item,

        defaults={

            "rating": rating,

            "comment": comment

        }

    )

    if not created:

        raise ValidationError(

            "You have already reviewed this purchased product."

        )

    return review

def build_review_summary(reviews, limit=10):

    statistics = reviews.aggregate(

        average_rating=Avg("rating"),

        review_count=Count("pk")

    )

    return {

        "average_rating": statistics["average_rating"],

        "review_count": statistics["review_count"],

        "latest_reviews": list(

            reviews.order_by(

                "-created_at",

                "-pk"

            )[:limit]

        )

    }


def get_crop_review_summary(listing, viewer_id=None):

    reviews = CropReview.objects.filter(

        order__purchase_request__listing=listing,

        order__status=CropOrder.Status.COMPLETED,

        is_hidden=False

    )
    reviews = annotate_review_reporting(
        reviews=reviews,
        viewer_id=viewer_id,
        review_type="crop"
    )

    return build_review_summary(reviews)


def get_product_review_summary(product, viewer_id=None):

    reviews = ProductReview.objects.filter(

        order_item__product=product,

        order_item__order__status=ProductOrder.Status.COMPLETED,

        is_hidden=False

    )
    reviews = annotate_review_reporting(
        reviews=reviews,
        viewer_id=viewer_id,
        review_type="product"
    )

    return build_review_summary(reviews)

def annotate_review_ratings(queryset, reviews, group_field):

    statistics = reviews.order_by().values(

        group_field

    ).annotate(

        average=Avg("rating"),

        total=Count("pk")

    )

    return queryset.annotate(

        visible_average_rating=Subquery(

            statistics.values("average")[:1],

            output_field=FloatField()

        ),

        visible_review_count=Coalesce(

            Subquery(

                statistics.values("total")[:1],

                output_field=IntegerField()

            ),

            Value(0),

            output_field=IntegerField()

        )

    )


def annotate_crop_ratings(listings):

    reviews = CropReview.objects.filter(

        order__purchase_request__listing_id=OuterRef("pk"),

        order__status=CropOrder.Status.COMPLETED,

        is_hidden=False

    )

    return annotate_review_ratings(

        listings,

        reviews,

        "order__purchase_request__listing_id"

    )


def annotate_product_ratings(products):

    reviews = ProductReview.objects.filter(

        order_item__product_id=OuterRef("pk"),

        order_item__order__status=ProductOrder.Status.COMPLETED,

        is_hidden=False

    )

    return annotate_review_ratings(

        products,

        reviews,

        "order_item__product_id"

    )

def get_farmer_rating_summary(farmer_id):

    reviews = CropReview.objects.filter(

        order__purchase_request__listing__farmer_id=farmer_id,

        order__status=CropOrder.Status.COMPLETED,

        is_hidden=False

    )

    return reviews.aggregate(

        average_rating=Avg("rating"),

        review_count=Count("pk")

    )


def get_seller_rating_summary(seller_id):

    reviews = ProductReview.objects.filter(

        order_item__order__seller_id=seller_id,

        order_item__order__status=ProductOrder.Status.COMPLETED,

        is_hidden=False

    )

    return reviews.aggregate(

        average_rating=Avg("rating"),

        review_count=Count("pk")

    )

def get_farmer_received_reviews(farmer_id):

    reviews = CropReview.objects.filter(

        order__purchase_request__listing__farmer_id=farmer_id,

        order__status=CropOrder.Status.COMPLETED,

        is_hidden=False

    ).select_related(

        "order__purchase_request"

    )

    summary = build_review_summary(

        reviews,

        limit=5

    )

    summary["latest_reviews"] = [

        {

            "subject_name": review.order.purchase_request.crop_name,

            "rating": review.rating,

            "comment": review.comment,

            "created_at": review.created_at,
            "review_id": review.pk,

"review_type": "crop",

        }

        for review in summary["latest_reviews"]

    ]

    return summary


def get_farmer_received_reviews(farmer_id):

    reviews = CropReview.objects.filter(

        order__purchase_request__listing__farmer_id=farmer_id,
        order__status=CropOrder.Status.COMPLETED,
        is_hidden=False

    ).select_related(

        "order__purchase_request"

    )

    reviews = annotate_review_reporting(

        reviews=reviews,
        viewer_id=farmer_id,
        review_type="crop"

    )

    summary = build_review_summary(

        reviews,
        limit=5

    )

    summary["latest_reviews"] = [

        {

            "subject_name": review.order.purchase_request.crop_name,

            "rating": review.rating,

            "comment": review.comment,

            "created_at": review.created_at,

            "review_id": review.pk,

            "review_type": "crop",

            "viewer_has_reported": review.viewer_has_reported,

        }

        for review in summary["latest_reviews"]

    ]

    return summary

def get_seller_received_reviews(seller_id):

    reviews = ProductReview.objects.filter(

        order_item__order__seller_id=seller_id,
        order_item__order__status=ProductOrder.Status.COMPLETED,
        is_hidden=False

    ).select_related(

        "order_item"

    )

    reviews = annotate_review_reporting(

        reviews=reviews,
        viewer_id=seller_id,
        review_type="product"

    )

    summary = build_review_summary(

        reviews,
        limit=5

    )

    summary["latest_reviews"] = [

        {

            "subject_name": review.order_item.product_name,

            "rating": review.rating,

            "comment": review.comment,

            "created_at": review.created_at,

            "review_id": review.pk,

            "review_type": "product",

            "viewer_has_reported": review.viewer_has_reported,

        }

        for review in summary["latest_reviews"]

    ]

    return summary
def annotate_review_reporting(
    reviews,
    viewer_id,
    review_type
):

    if review_type == "crop":

        target_field = "crop_review_id"

        author_field = "order__purchase_request__buyer_id"

    elif review_type == "product":

        target_field = "product_review_id"

        author_field = "order_item__order__checkout__customer_id"

    else:

        raise ValueError("Invalid review type.")

    reported_reviews = ReviewReport.objects.filter(

        reporter_id=viewer_id,

        **{
            target_field: OuterRef("pk")
        }

    )

    return reviews.annotate(

        review_author_id=F(author_field),

        viewer_has_reported=Exists(reported_reviews)

    )