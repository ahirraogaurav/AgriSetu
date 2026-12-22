from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import PermissionDenied, ValidationError

from django.db.models import Q

from django.http import Http404

from django.shortcuts import render, redirect, get_object_or_404

from django.urls import reverse

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_http_methods

from accounts.models import CustomUser

from marketplace.models import (

    CropListing,

    CropOrder,

    CropReview,

    ProductListing,

    ProductOrder,

    ProductReview,

    ReviewReport

)

from marketplace.review_forms import ReviewReportForm

from marketplace.services.review_moderation_service import (

    submit_review_report

)


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def report_review(request, review_type, pk):

    user = request.user

    if (

        not user.is_active

        or user.role not in [

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER

        ]

    ):

        raise PermissionDenied

    if review_type == "crop":

        if user.role == CustomUser.Role.SELLER:

            raise PermissionDenied

        reviews = CropReview.objects.filter(

            is_hidden=False,

            order__status=CropOrder.Status.COMPLETED

        ).filter(

            Q(order__purchase_request__listing__farmer=user)

            |

            Q(

                order__purchase_request__listing__status=CropListing.Status.ACTIVE,

                order__purchase_request__listing__quantity_kg__gt=0,

                order__purchase_request__listing__is_admin_suspended=False,

                order__purchase_request__listing__farmer__is_active=True,

                order__purchase_request__listing__farmer__role=CustomUser.Role.FARMER

            )

        ).select_related(

            "order__purchase_request__listing"

        )

        review = get_object_or_404(reviews, pk=pk)

        purchase = review.order.purchase_request

        subject_name = purchase.crop_name

        reviewer_id = purchase.buyer_id

        target = {"crop_review": review}

        if purchase.listing.farmer_id == user.pk:

            back_url = reverse("farmers:dashboard")

        else:

            back_url = reverse(

                "marketplace:crop_detail",

                args=[purchase.listing_id]

            )

    elif review_type == "product":

        reviews = ProductReview.objects.filter(

            is_hidden=False,

            order_item__order__status=ProductOrder.Status.COMPLETED

        ).select_related(

            "order_item__product",

            "order_item__order__checkout"

        )

        if user.role == CustomUser.Role.SELLER:

            reviews = reviews.filter(

                order_item__order__seller=user

            )

        else:

            reviews = reviews.filter(

                order_item__product__status=ProductListing.Status.ACTIVE,

                order_item__product__stock_quantity__gt=0,

                order_item__product__is_admin_suspended=False,

                order_item__product__seller__is_active=True,

                order_item__product__seller__role=CustomUser.Role.SELLER

            )

        review = get_object_or_404(reviews, pk=pk)

        item = review.order_item

        subject_name = item.product_name

        reviewer_id = item.order.checkout.customer_id

        target = {"product_review": review}

        if user.role == CustomUser.Role.SELLER:

            back_url = reverse("sellers:dashboard")

        else:

            back_url = reverse(

                "marketplace:product_detail",

                args=[item.product_id]

            )

    else:

        raise Http404("Review not found.")

    if reviewer_id == user.pk:

        messages.error(

            request,

            "You cannot report your own review."

        )

        return redirect(back_url)

    if ReviewReport.objects.filter(

        reporter=user,

        **target

    ).exists():

        messages.info(

            request,

            "You have already reported this review."

        )

        return redirect(back_url)

    if request.method == "POST":

        form = ReviewReportForm(request.POST)

        if form.is_valid():

            try:

                submit_review_report(

                    reporter=user,

                    review_type=review_type,

                    review_id=pk,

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

                return redirect(back_url)

    else:

        form = ReviewReportForm()

    layouts = {

        CustomUser.Role.FARMER:
            "layouts/farmer_base.html",

        CustomUser.Role.BUYER:
            "layouts/buyer_base.html",

        CustomUser.Role.SELLER:
            "layouts/seller_base.html"

    }

    return render(

        request,

        "marketplace/report_review.html",

        {

            "form": form,

            "subject_name": subject_name,

            "back_url": back_url,

            "layout_template": layouts[user.role]

        }

    )