from django.urls import path
from . import sales_views
from . import views
from . import report_views
from . import report_views
from . import sales_report_views
from . import demand_views
from . import recommendation_views
from . import settings_views
app_name = "sellers"


urlpatterns = [

    path(

        "dashboard/",

        views.dashboard,

        name="dashboard"

    ),
    path(

    "products/<int:pk>/",

    views.product_detail,

    name="product_detail"

),

    path(

        "profile/",

        views.profile,

        name="profile"

    ),

    path(

        "profile/edit/",

        views.edit_profile,

        name="edit_profile"

    ),
path(

    "products/",

    views.my_products,

    name="my_products"

),

path(

    "products/add/",

    views.add_product,

    name="add_product"

),

path(

    "products/<int:pk>/edit/",

    views.edit_product,

    name="edit_product"

),

path(

    "products/<int:pk>/publish/",

    views.publish_product,

    name="publish_product"

),

path(

    "products/<int:pk>/deactivate/",

    views.deactivate_product,

    name="deactivate_product"

),
path(

    "inventory/",

    views.inventory,

    name="inventory"

),

path(

    "inventory/<int:pk>/adjust/",

    views.adjust_product_stock,

    name="adjust_stock"

),

path(

    "inventory/history/",

    views.stock_history,

    name="stock_history"

),

path(

    "inventory/<int:pk>/history/",

    views.stock_history,

    name="product_stock_history"

),
path(

    "orders/",

    views.product_orders,

    name="product_orders"

),

path(

    "orders/<int:pk>/",

    views.product_order_detail,

    name="product_order_detail"

),

path(

    "orders/<int:pk>/status/",

    views.update_product_order_status,

    name="update_product_order_status"

),
path(

    "inventory/export/",

    report_views.export_inventory_csv,

    name="export_inventory_csv"

),

path(

    "inventory/history/export/",

    report_views.export_stock_history_csv,

    name="export_stock_history_csv"

),

path(

    "inventory/<int:pk>/history/export/",

    report_views.export_stock_history_csv,

    name="export_product_stock_history_csv"

),
path(

    "orders/<int:pk>/summary/download/",

    report_views.download_product_order_summary,

    name="download_product_order_summary"

),
path(

    "sales/reports/",

    sales_views.sales_reports,

    name="sales_reports"

),
path(

    "sales/reports/download/csv/",

    sales_report_views.download_sales_csv,

    name="download_sales_csv"

),

path(

    "sales/reports/download/pdf/",

    sales_report_views.download_sales_pdf,

    name="download_sales_pdf"

),
path(

    "demand-forecasting/",

    demand_views.demand_forecasting,

    name="demand_forecasting"

),
path(

    "product-recommendations/",

    recommendation_views.product_recommendations,

    name="product_recommendations"

),
path(

    "settings/",

    settings_views.seller_settings,

    name="settings"

),
]