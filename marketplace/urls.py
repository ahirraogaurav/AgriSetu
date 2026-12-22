from django.urls import path
from . import review_report_views
from . import views
from . import review_views

app_name = "marketplace"


urlpatterns = [

    path(

        "farmer/crops/",

        views.my_crop_listings,

        name="my_crop_listings"

    ),

        path(

        "reviews/<str:review_type>/<int:pk>/report/",

        review_report_views.report_review,

        name="report_review"

    ),

    path(

        "farmer/crops/add/",

        views.add_crop_listing,

        name="add_crop_listing"

    ),
    path(

    "farmer/crops/edit/<int:pk>/",

    views.edit_crop_listing,

    name="edit_crop_listing"

),

path(

    "farmer/crops/publish/<int:pk>/",

    views.publish_crop_listing,

    name="publish_crop_listing"

),

path(

    "farmer/crops/deactivate/<int:pk>/",

    views.deactivate_crop_listing,

    name="deactivate_crop_listing"

),
path(

    "",

    views.marketplace_catalogue,

    name="catalogue"

),

path(

    "crop/<int:pk>/",

    views.crop_detail,

    name="crop_detail"

),
path(

    "farmer/requests/",

    views.buyer_requests,

    name="buyer_requests"

),

path(

    "farmer/requests/accept/<int:pk>/",

    views.accept_buyer_request,

    name="accept_buyer_request"

),

path(

    "farmer/requests/reject/<int:pk>/",

    views.reject_buyer_request,

    name="reject_buyer_request"

),
path(

    "buyer/request/<int:pk>/",

    views.submit_crop_request,

    name="submit_crop_request"

),

path(

    "buyer/requests/",

    views.buyer_purchase_requests,

    name="buyer_purchase_requests"

),

path(

    "buyer/requests/cancel/<int:pk>/",

    views.cancel_purchase_request,

    name="cancel_purchase_request"

),
path(

    "orders/",

    views.my_orders,

    name="my_orders"

),

path(

    "orders/place/<int:pk>/",

    views.place_crop_order_view,

    name="place_crop_order"

),

path(

    "orders/ready/<int:pk>/",

    views.mark_order_ready_view,

    name="mark_order_ready"

),

path(

    "orders/complete/<int:pk>/",

    views.complete_order_view,

    name="complete_order"

),

path(

    "orders/cancel/<int:pk>/",

    views.cancel_order_view,

    name="cancel_order"

),
path(

    "products/",

    views.product_catalogue,

    name="product_catalogue"

),

path(

    "products/<int:pk>/",

    views.product_detail,

    name="product_detail"

),
path(
    "products/cart/",
    views.product_cart,
    name="product_cart"
),

path(
    "products/<int:pk>/add-to-cart/",
    views.add_product_to_cart,
    name="add_product_to_cart"
),

path(
    "products/cart/<int:pk>/update/",
    views.update_product_cart,
    name="update_product_cart"
),

path(
    "products/cart/<int:pk>/remove/",
    views.remove_product_cart_item,
    name="remove_product_cart_item"
),
path(

    "products/checkout/",

    views.product_checkout,

    name="product_checkout"

),

path(

    "products/checkout/success/<int:pk>/",

    views.product_checkout_success,

    name="product_checkout_success"

),
path(

    "products/my-orders/",

    views.my_product_orders,

    name="my_product_orders"

),

path(

    "products/my-orders/<int:pk>/",

    views.customer_product_order_detail,

    name="customer_product_order_detail"

),
path(

    "buyer/requests/<int:pk>/",

    views.buyer_purchase_request_detail,

    name="buyer_purchase_request_detail"

),
path(

    "orders/<int:pk>/",

    views.crop_order_detail,

    name="crop_order_detail"

),
path(

    "orders/<int:pk>/summary/",

    views.crop_order_summary_download,

    name="crop_order_summary_download"

),
    path(

        "orders/<int:pk>/review/",

        review_views.write_crop_review,

        name="write_crop_review"

    ),

    path(

        "products/order-items/<int:pk>/review/",

        review_views.write_product_review,

        name="write_product_review"

    ),
]