from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import (

    PermissionDenied,

    ValidationError

)

from django.shortcuts import (

    render,

    redirect,

    get_object_or_404

)

from django.urls import reverse

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_http_methods

from accounts.models import CustomUser

from marketplace.models import (

    CropOrder,

    CropReview,

    ProductOrder,

    ProductOrderItem,

    ProductReview

)

from marketplace.review_forms import PurchaseReviewForm

from marketplace.services.review_service import (

    submit_crop_review,

    submit_product_review

)


def render_purchase_review(request, order, item=None):

    is_product = item is not None

    if is_product:

        back_url = reverse(

            "marketplace:customer_product_order_detail",

            args=[order.pk]

        )

        subject_name = item.product_name

        completed_status = ProductOrder.Status.COMPLETED

        review_exists = ProductReview.objects.filter(

            order_item=item

        ).exists()

    else:

        back_url = reverse(

            "marketplace:crop_order_detail",

            args=[order.pk]

        )

        subject_name = order.crop_name

        completed_status = CropOrder.Status.COMPLETED

        review_exists = CropReview.objects.filter(

            order=order

        ).exists()

    if order.status != completed_status:

        messages.error(

            request,

            "You can only review completed orders."

        )

        return redirect(back_url)

    if review_exists:

        messages.info(

            request,

            "You have already reviewed this purchase."

        )

        return redirect(back_url)

    if request.method == "POST":

        form = PurchaseReviewForm(request.POST)

        if form.is_valid():

            try:

                if is_product:

                    submit_product_review(

                        reviewer=request.user,

                        order_item_id=item.pk,

                        rating=form.cleaned_data["rating"],

                        comment=form.cleaned_data["comment"]

                    )

                else:

                    submit_crop_review(

                        reviewer=request.user,

                        order_id=order.pk,

                        rating=form.cleaned_data["rating"],

                        comment=form.cleaned_data["comment"]

                    )

            except ValidationError as error:

                form.add_error(None, error)

            else:

                messages.success(

                    request,

                    "Thank you! Your review has been submitted successfully."

                )

                return redirect(back_url)

    else:

        form = PurchaseReviewForm()

    layout_template = (

        "layouts/buyer_base.html"

        if request.user.role == CustomUser.Role.BUYER

        else "layouts/farmer_base.html"

    )

    return render(

        request,

        "marketplace/write_review.html",

        {

            "form": form,

            "order": order,

            "subject_name": subject_name,

            "back_url": back_url,

            "layout_template": layout_template,

            "orders_active": not is_product,

            "product_orders_active": is_product

        }

    )


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def write_crop_review(request, pk):

    if request.user.role != CustomUser.Role.BUYER:

        raise PermissionDenied

    order = get_object_or_404(

        CropOrder.objects.select_related(

            "purchase_request"

        ),

        pk=pk,

        purchase_request__buyer=request.user

    )

    return render_purchase_review(

        request,

        order

    )


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def write_product_review(request, pk):

    if request.user.role not in [

        CustomUser.Role.BUYER,

        CustomUser.Role.FARMER

    ]:

        raise PermissionDenied

    item = get_object_or_404(

        ProductOrderItem.objects.select_related(

            "order",

            "order__checkout"

        ),

        pk=pk,

        order__checkout__customer=request.user

    )

    return render_purchase_review(

        request,

        item.order,

        item=item

    )