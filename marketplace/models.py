from decimal import Decimal

from django.db import models

from django.conf import settings
from django.core.validators import (

    MinValueValidator,

    MaxValueValidator

)
from django.core.exceptions import ValidationError

from django.core.validators import MinValueValidator

from django.utils import timezone

from accounts.models import CustomUser
from decimal import Decimal

from django.db import models
from django.conf import settings

from django.core.exceptions import ValidationError

from django.core.validators import MinValueValidator

from accounts.models import CustomUser

class CropListing(models.Model):
    @property
    def is_active(self):

        return self.status == self.Status.ACTIVE


    @property
    def can_publish(self):

        return (

            not self.is_admin_suspended

            and self.status != self.Status.ACTIVE

            and self.quantity_kg is not None

            and self.quantity_kg > 0

        )

    class Category(models.TextChoices):

        GRAINS = "grains", "Grains"

        PULSES = "pulses", "Pulses"

        VEGETABLES = "vegetables", "Vegetables"

        FRUITS = "fruits", "Fruits"

        OILSEEDS = "oilseeds", "Oilseeds"

        SPICES = "spices", "Spices"

        OTHER = "other", "Other"


    class Status(models.TextChoices):

        DRAFT = "draft", "Draft"

        ACTIVE = "active", "Active"

        INACTIVE = "inactive", "Inactive"

        SOLD_OUT = "sold_out", "Sold Out"


    farmer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="crop_listings",

        limit_choices_to={

            "role": CustomUser.Role.FARMER

        }

    )

    crop_name = models.CharField(
        max_length=100
    )

    category = models.CharField(

        max_length=25,

        choices=Category.choices

    )

    variety = models.CharField(

        max_length=100,

        blank=True

    )

    quantity_kg = models.DecimalField(

        max_digits=12,

        decimal_places=2,

        validators=[

            MinValueValidator(Decimal("0.00"))

        ]

    )

    price_per_kg = models.DecimalField(

        max_digits=10,

        decimal_places=2,

        validators=[

            MinValueValidator(Decimal("0.01"))

        ]

    )

    harvest_date = models.DateField(

        null=True,

        blank=True

    )

    state = models.CharField(
        max_length=100
    )

    district = models.CharField(
        max_length=100
    )

    village = models.CharField(
        max_length=100
    )

    description = models.TextField(

        max_length=2000,

        blank=True

    )

    image = models.ImageField(

        upload_to="marketplace/crops/%Y/%m/",

        blank=True

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.DRAFT

    )
    is_admin_suspended = models.BooleanField(

        default=False,

        db_index=True,

        editable=False

    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )


    class Meta:

        ordering = ["-created_at"]

        indexes = [

            models.Index(
                fields=["status", "category"]
            ),

            models.Index(
                fields=["farmer", "status"]
            )

        ]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(quantity_kg__gte=0),

                name="crop_quantity_nonnegative"

            ),

            models.CheckConstraint(

                condition=models.Q(price_per_kg__gt=0),

                name="crop_price_positive"

            ),

            models.CheckConstraint(

                condition=(

                    ~models.Q(status="active")

                    | models.Q(quantity_kg__gt=0)

                ),

                name="active_crop_available_stock"

            ),
            models.CheckConstraint(

                condition=~models.Q(

                    is_admin_suspended=True,

                    status="active"

                ),

                name="suspended_crop_not_active"

            ),

        ]


    def clean(self):
        if (

            self.is_admin_suspended

            and self.status == self.Status.ACTIVE

        ):

            raise ValidationError(

                "This crop listing has been suspended by an administrator."

            )

        if self.farmer_id:

            if self.farmer.role != CustomUser.Role.FARMER:

                raise ValidationError(

                    {"farmer": "Only farmers can list crops."}

                )

        if (

            self.harvest_date

            and self.harvest_date > timezone.localdate()

        ):

            raise ValidationError({

                "harvest_date": (
                    "Harvest date cannot be in the future."
                )

            })

        if (

            self.status == self.Status.ACTIVE

            and self.quantity_kg is not None

            and self.quantity_kg <= 0

        ):

            raise ValidationError({

                "quantity_kg": (
                    "Active listings require available stock."
                )

            })


    @property
    def total_stock_value(self):

        return self.quantity_kg * self.price_per_kg


    def __str__(self):

        return f"{self.crop_name} - {self.farmer}"
class CropRequest(models.Model):
    @property
    def can_cancel(self):

        return self.status in [

            self.Status.PENDING,

            self.Status.ACCEPTED

        ]
    @property
    def is_ordered(self):

        return self.status == self.Status.ORDERED

    class Status(models.TextChoices):

        PENDING = "pending", "Pending"

        ACCEPTED = "accepted", "Accepted"

        REJECTED = "rejected", "Rejected"

        CANCELLED = "cancelled", "Cancelled"

        ORDERED = "ordered", "Converted to Order"


    listing = models.ForeignKey(

        CropListing,

        on_delete=models.PROTECT,

        related_name="buyer_requests"

    )

    buyer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.PROTECT,

        related_name="crop_purchase_requests",

        limit_choices_to={

            "role": CustomUser.Role.BUYER

        }

    )

    crop_name = models.CharField(

        max_length=100

    )

    quantity_kg = models.DecimalField(

        max_digits=12,

        decimal_places=2,

        validators=[

            MinValueValidator(Decimal("0.01"))

        ]

    )

    price_per_kg = models.DecimalField(

        max_digits=10,

        decimal_places=2,

        validators=[

            MinValueValidator(Decimal("0.01"))

        ]

    )

    message = models.TextField(

        max_length=1000,

        blank=True

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.PENDING

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    responded_at = models.DateTimeField(

        null=True,

        blank=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )


    class Meta:

        ordering = ["-created_at"]

        indexes = [

            models.Index(
                fields=["listing", "status"]
            ),

            models.Index(
                fields=["buyer", "status"]
            )

        ]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(quantity_kg__gt=0),

                name="crop_request_positive_quantity"

            ),

            models.CheckConstraint(

                condition=models.Q(price_per_kg__gt=0),

                name="crop_request_positive_price"

            )

        ]


    @property
    def total_amount(self):

        from decimal import ROUND_HALF_UP

        return (

            self.quantity_kg * self.price_per_kg

        ).quantize(

            Decimal("0.01"),

            rounding=ROUND_HALF_UP

        )


    @property
    def is_pending(self):

        return self.status == self.Status.PENDING


    @property
    def is_accepted(self):

        return self.status == self.Status.ACCEPTED


    def __str__(self):

        return (

            f"{self.crop_name} - "

            f"{self.quantity_kg} kg - "

            f"{self.status}"

        )
class CropOrder(models.Model):

    class Status(models.TextChoices):

        CONFIRMED = "confirmed", "Order Confirmed"

        READY = "ready", "Ready for Collection"

        COMPLETED = "completed", "Completed"

        CANCELLED = "cancelled", "Cancelled"


    purchase_request = models.OneToOneField(

        CropRequest,

        on_delete=models.PROTECT,

        related_name="order"

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.CONFIRMED

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    ready_at = models.DateTimeField(

        null=True,

        blank=True

    )

    completed_at = models.DateTimeField(

        null=True,

        blank=True

    )

    cancelled_at = models.DateTimeField(

        null=True,

        blank=True

    )


    class Meta:

        ordering = ["-created_at"]


    @property
    def order_number(self):

        return f"AG-{self.pk:06d}"


    @property
    def crop_name(self):

        return self.purchase_request.crop_name


    @property
    def quantity_kg(self):

        return self.purchase_request.quantity_kg


    @property
    def price_per_kg(self):

        return self.purchase_request.price_per_kg


    @property
    def total_amount(self):

        return self.purchase_request.total_amount


    @property
    def buyer(self):

        return self.purchase_request.buyer


    @property
    def farmer(self):

        return self.purchase_request.listing.farmer


    @property
    def is_confirmed(self):

        return self.status == self.Status.CONFIRMED


    @property
    def is_ready(self):

        return self.status == self.Status.READY


    @property
    def can_cancel(self):

        return self.is_confirmed


    def __str__(self):

        return f"{self.order_number} - {self.crop_name}"
class ProductListing(models.Model):

    class Category(models.TextChoices):

        SEEDS = "seeds", "Seeds"

        FERTILIZERS = "fertilizers", "Fertilizers"

        CROP_PROTECTION = "crop_protection", "Crop Protection"

        IRRIGATION = "irrigation", "Irrigation Equipment"

        EQUIPMENT = "equipment", "Farming Equipment"

        ORGANIC = "organic", "Organic Products"

        SOIL_TESTING = "soil_testing", "Soil Testing Equipment"

        OTHER = "other", "Other"


    class Status(models.TextChoices):

        DRAFT = "draft", "Draft"

        ACTIVE = "active", "Active"

        INACTIVE = "inactive", "Inactive"

        SOLD_OUT = "sold_out", "Out of Stock"
    is_admin_suspended = models.BooleanField(

    default=False,

    db_index=True,

    editable=False

)


    seller = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.PROTECT,

        related_name="product_listings",

        limit_choices_to={
            "role": CustomUser.Role.SELLER
        }

    )

    product_name = models.CharField(
        max_length=150
    )

    sku = models.CharField(
        max_length=40
    )

    category = models.CharField(

        max_length=30,

        choices=Category.choices

    )

    brand = models.CharField(

        max_length=100,

        blank=True

    )

    package_size = models.CharField(

        max_length=100,

        help_text="Example: 45 kg bag, 1 litre bottle, 1 kit"

    )

    price_per_unit = models.DecimalField(

        max_digits=12,

        decimal_places=2,

        validators=[
            MinValueValidator(Decimal("0.01"))
        ]

    )

    stock_quantity = models.PositiveIntegerField(
        default=0
    )

    low_stock_threshold = models.PositiveIntegerField(
        default=5
    )

    description = models.TextField(

        max_length=2000,

        blank=True

    )

    image = models.ImageField(

        upload_to="marketplace/products/%Y/%m/",

        blank=True,

        null=True

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.DRAFT

    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )


    class Meta:

        ordering = ["-created_at"]

        constraints = [

            models.UniqueConstraint(

                fields=["seller", "sku"],

                name="unique_seller_product_sku"

            ),
            models.CheckConstraint(

    condition=~models.Q(

        is_admin_suspended=True,

        status="active"

    ),

    name="suspended_product_not_active"

),

            models.CheckConstraint(

                condition=models.Q(
                    price_per_unit__gt=0
                ),

                name="product_positive_price"

            ),

            models.CheckConstraint(

                condition=(

                    ~models.Q(status="active")

                    | models.Q(stock_quantity__gt=0)

                ),

                name="active_product_requires_stock"

            ),

            models.CheckConstraint(

                condition=(

                    ~models.Q(status="sold_out")

                    | models.Q(stock_quantity=0)

                ),

                name="sold_out_product_zero_stock"

            )

        ]


    def clean(self):

        super().clean()

        errors = {}
        if (

            self.is_admin_suspended

            and self.status == self.Status.ACTIVE

        ):

            errors["__all__"] = (

                "This product has been suspended by an administrator."

            )

        if self.seller_id:

            if self.seller.role != CustomUser.Role.SELLER:

                errors["seller"] = (
                    "Only sellers can list agricultural products."
                )

        if self.status == self.Status.ACTIVE:

            if self.stock_quantity < 1:

                errors["stock_quantity"] = (
                    "Active products must have available stock."
                )

        if self.status == self.Status.SOLD_OUT:

            if self.stock_quantity != 0:

                errors["stock_quantity"] = (
                    "Out-of-stock products must have zero stock."
                )

        if errors:

            raise ValidationError(errors)


    @property
    def stock_value(self):

        return self.price_per_unit * self.stock_quantity


    @property
    def is_low_stock(self):

        return (

            0 < self.stock_quantity
            <= self.low_stock_threshold

        )


    @property
    def is_out_of_stock(self):

        return self.stock_quantity == 0


    @property
    def is_active(self):

        return (

            self.status == self.Status.ACTIVE

            and self.stock_quantity > 0

        )


    @property
    def can_publish(self):

        return (

            not self.is_admin_suspended

            and self.status in [

                self.Status.DRAFT,

                self.Status.INACTIVE

            ]

            and self.stock_quantity > 0

        )


    def __str__(self):

        return f"{self.product_name} ({self.sku})"
class StockMovement(models.Model):

    class MovementType(models.TextChoices):

        OPENING = "opening", "Opening Stock"

        ADD = "add", "Stock Added"

        REMOVE = "remove", "Stock Removed"


    product = models.ForeignKey(

        ProductListing,

        on_delete=models.PROTECT,

        related_name="stock_movements"

    )

    performed_by = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.PROTECT,

        related_name="stock_adjustments"

    )

    movement_type = models.CharField(

        max_length=20,

        choices=MovementType.choices

    )

    quantity = models.PositiveIntegerField(

        validators=[MinValueValidator(1)]

    )

    stock_before = models.PositiveIntegerField()

    stock_after = models.PositiveIntegerField()

    reason = models.CharField(
        max_length=250
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )


    class Meta:

        ordering = ["-created_at", "-pk"]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(quantity__gt=0),

                name="stock_movement_positive_quantity"

            ),
            

            models.CheckConstraint(

                condition=(

                    models.Q(

                        movement_type="opening",

                        stock_before=0,

                        stock_after=models.F("quantity")

                    )

                    | models.Q(

                        movement_type="add",

                        stock_after=(
                            models.F("stock_before")
                            + models.F("quantity")
                        )

                    )

                    | models.Q(

                        movement_type="remove",

                        stock_after=(
                            models.F("stock_before")
                            - models.F("quantity")
                        )

                    )

                ),

                name="stock_movement_valid_balance"

            ),

            models.UniqueConstraint(

                fields=["product"],

                condition=models.Q(
                    movement_type="opening"
                ),

                name="unique_product_opening_stock"

            )

        ]


    def __str__(self):

        return (

            f"{self.product.product_name} - "

            f"{self.get_movement_type_display()} - "

            f"{self.quantity}"

        )
class ProductCartItem(models.Model):

    customer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="product_cart_items",

        limit_choices_to={

            "role__in": [

                CustomUser.Role.FARMER,

                CustomUser.Role.BUYER

            ]

        }

    )

    product = models.ForeignKey(

        ProductListing,

        on_delete=models.CASCADE,

        related_name="cart_items"

    )

    quantity = models.PositiveIntegerField(

        default=1,

        validators=[
            MinValueValidator(1)
        ]

    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )


    class Meta:

        ordering = ["-created_at", "-pk"]

        constraints = [

            models.UniqueConstraint(

                fields=["customer", "product"],

                name="unique_customer_cart_product"

            ),

            models.CheckConstraint(

                condition=models.Q(quantity__gt=0),

                name="cart_positive_quantity"

            )

        ]


    def clean(self):

        super().clean()

        if self.customer_id:

            if self.customer.role not in [

                CustomUser.Role.FARMER,

                CustomUser.Role.BUYER

            ]:

                raise ValidationError({

                    "customer": "Only farmers and buyers can use this cart."

                })


    @property
    def line_total(self):

        return (

            self.product.price_per_unit

            * self.quantity

        )


    @property
    def is_available(self):

        seller = self.product.seller

        return (

            self.product.status == ProductListing.Status.ACTIVE

            and self.product.stock_quantity >= self.quantity

            and seller.is_active

            and seller.role == CustomUser.Role.SELLER

            and getattr(seller, "seller_profile", None) is not None

        )


    def __str__(self):

        return (

            f"{self.customer.username} - "

            f"{self.product.product_name} - "

            f"{self.quantity}"

        )
from django.conf import settings
from django.db import models
class ProductCheckout(models.Model):

    class Fulfillment(models.TextChoices):

        PICKUP = "pickup", "Store Pickup"

        DELIVERY = "delivery", "Delivery Requested"

    customer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.PROTECT,

        related_name="product_checkouts"

    )

    request_token = models.UUIDField(editable=False)

    fulfillment_method = models.CharField(

        max_length=20,

        choices=Fulfillment.choices

    )

    delivery_address = models.TextField(

        max_length=500,

        blank=True

    )

    total_amount = models.DecimalField(

        max_digits=24,

        decimal_places=2

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at"]

        constraints = [

            models.UniqueConstraint(

                fields=["customer", "request_token"],

                name="unique_product_checkout_token"

            ),

            models.CheckConstraint(

                condition=models.Q(total_amount__gt=0),

                name="positive_checkout_amount"

            )

        ]

    def __str__(self):

        return f"Checkout #{self.pk}"
class ProductOrder(models.Model):

    class Status(models.TextChoices):

        PLACED = "placed", "Order Placed"

        CONFIRMED = "confirmed", "Confirmed"

        READY = "ready", "Ready"

        COMPLETED = "completed", "Completed"

        CANCELLED = "cancelled", "Cancelled"

    checkout = models.ForeignKey(

        ProductCheckout,

        on_delete=models.PROTECT,

        related_name="orders"

    )

    seller = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.PROTECT,

        related_name="received_product_orders"

    )

    seller_business_name = models.CharField(

        max_length=255

    )

    total_amount = models.DecimalField(

        max_digits=24,

        decimal_places=2

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.PLACED

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )
    confirmed_at = models.DateTimeField(

        null=True,

        blank=True

    )

    ready_at = models.DateTimeField(

        null=True,

        blank=True

    )

    completed_at = models.DateTimeField(

        null=True,

        blank=True

    )

    cancelled_at = models.DateTimeField(

        null=True,

        blank=True

    )

    cancelled_from_status = models.CharField(

        max_length=20,

        choices=Status.choices,

        blank=True,

        default=""

    )

    class Meta:

        ordering = ["-created_at"]

        constraints = [

            models.UniqueConstraint(

                fields=["checkout", "seller"],

                name="unique_checkout_seller_order"

            ),

            models.CheckConstraint(

                condition=models.Q(total_amount__gt=0),

                name="positive_product_order_total"

            )

        ]

    @property
    def customer(self):

        return self.checkout.customer

    @property
    def order_number(self):

        return f"AGR-P-{self.pk:06d}"

    def __str__(self):

        return self.order_number
class ProductOrderItem(models.Model):

    order = models.ForeignKey(

        ProductOrder,

        on_delete=models.PROTECT,

        related_name="items"

    )

    product = models.ForeignKey(

        ProductListing,

        on_delete=models.PROTECT,

        related_name="order_items"

    )

    product_name = models.CharField(

        max_length=255

    )

    sku = models.CharField(

        max_length=255

    )

    package_size = models.CharField(

        max_length=255

    )

    quantity = models.PositiveIntegerField()

    price_per_unit = models.DecimalField(

        max_digits=12,

        decimal_places=2

    )

    class Meta:

        constraints = [

            models.CheckConstraint(

                condition=models.Q(quantity__gt=0),

                name="positive_product_order_quantity"

            ),

            models.CheckConstraint(

                condition=models.Q(price_per_unit__gt=0),

                name="positive_product_order_price"

            ),

            models.UniqueConstraint(

                fields=["order", "product"],

                name="unique_product_per_order"

            )

        ]

    @property
    def line_total(self):

        return self.price_per_unit * self.quantity

    def __str__(self):

        return f"{self.product_name} x {self.quantity}"

class CropReview(models.Model):

    order = models.OneToOneField(

        CropOrder,

        on_delete=models.PROTECT,

        related_name="review"

    )

    rating = models.PositiveSmallIntegerField(

        validators=[

            MinValueValidator(1),

            MaxValueValidator(5)

        ]

    )

    comment = models.TextField(

        max_length=1000,

        blank=True

    )

    is_hidden = models.BooleanField(

        default=False

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        ordering = [

            "-created_at",

            "-pk"

        ]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(

                    rating__gte=1,

                    rating__lte=5

                ),

                name="valid_crop_review_rating"

            )

        ]

    @property
    def reviewer(self):

        return self.order.buyer

    @property
    def farmer(self):

        return self.order.farmer

    @property
    def listing(self):

        return self.order.purchase_request.listing

    def __str__(self):

        return (

            f"Crop Review #{self.pk} - "

            f"{self.rating}/5"

        )

class ProductReview(models.Model):

    order_item = models.OneToOneField(

        ProductOrderItem,

        on_delete=models.PROTECT,

        related_name="review"

    )

    rating = models.PositiveSmallIntegerField(

        validators=[

            MinValueValidator(1),

            MaxValueValidator(5)

        ]

    )

    comment = models.TextField(

        max_length=1000,

        blank=True

    )

    is_hidden = models.BooleanField(

        default=False

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        ordering = [

            "-created_at",

            "-pk"

        ]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(

                    rating__gte=1,

                    rating__lte=5

                ),

                name="valid_product_review_rating"

            )

        ]

    @property
    def reviewer(self):

        return self.order_item.order.customer

    @property
    def seller(self):

        return self.order_item.order.seller

    @property
    def product(self):

        return self.order_item.product

    def __str__(self):

        return (

            f"Product Review #{self.pk} - "

            f"{self.rating}/5"

        )

class ReviewReport(models.Model):

    class Reason(models.TextChoices):

        SPAM = "spam", "Spam or Advertising"

        OFFENSIVE = "offensive", "Offensive Content"

        MISLEADING = "misleading", "Misleading Information"

        PRIVACY = "privacy", "Personal Information"

        OTHER = "other", "Other"


    class Status(models.TextChoices):

        PENDING = "pending", "Pending Review"

        DISMISSED = "dismissed", "Dismissed"

        ACTION_TAKEN = "action_taken", "Action Taken"


    reporter = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.PROTECT,

        related_name="marketplace_review_reports"

    )

    crop_review = models.ForeignKey(

        CropReview,

        on_delete=models.PROTECT,

        null=True,

        blank=True,

        related_name="reports"

    )

    product_review = models.ForeignKey(

        ProductReview,

        on_delete=models.PROTECT,

        null=True,

        blank=True,

        related_name="reports"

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

        null=True,

        blank=True,

        related_name="resolved_marketplace_reports"

    )

    reviewed_at = models.DateTimeField(

        null=True,

        blank=True

    )

    resolution_note = models.TextField(

        max_length=500,

        blank=True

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

                fields=["status", "created_at"]

            )

        ]

        constraints = [

            models.CheckConstraint(

                condition=(

                    models.Q(
                        crop_review__isnull=False,
                        product_review__isnull=True
                    )

                    |

                    models.Q(
                        crop_review__isnull=True,
                        product_review__isnull=False
                    )

                ),

                name="review_report_one_target"

            ),

            models.UniqueConstraint(

                fields=["reporter", "crop_review"],

                condition=models.Q(
                    crop_review__isnull=False
                ),

                name="unique_crop_review_report"

            ),

            models.UniqueConstraint(

                fields=["reporter", "product_review"],

                condition=models.Q(
                    product_review__isnull=False
                ),

                name="unique_product_review_report"

            )

        ]

    @property
    def review_type(self):

        return (

            "crop"

            if self.crop_review_id

            else "product"

        )

    @property
    def reported_review(self):

        return (

            self.crop_review

            if self.crop_review_id

            else self.product_review

        )

    def __str__(self):

        return f"Review Report #{self.pk}"
class ReviewModerationLog(models.Model):

    class Action(models.TextChoices):

        HIDE = "hide", "Review Hidden"

        RESTORE = "restore", "Review Restored"


    moderator = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.SET_NULL,

        null=True,

        blank=True,

        related_name="marketplace_review_moderations"

    )

    crop_review = models.ForeignKey(

        CropReview,

        on_delete=models.PROTECT,

        null=True,

        blank=True,

        related_name="moderation_logs"

    )

    product_review = models.ForeignKey(

        ProductReview,

        on_delete=models.PROTECT,

        null=True,

        blank=True,

        related_name="moderation_logs"

    )

    action = models.CharField(

        max_length=10,

        choices=Action.choices

    )

    reason = models.TextField(

        max_length=500

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at", "-pk"]

        constraints = [

            models.CheckConstraint(

                condition=(

                    models.Q(
                        crop_review__isnull=False,
                        product_review__isnull=True
                    )

                    |

                    models.Q(
                        crop_review__isnull=True,
                        product_review__isnull=False
                    )

                ),

                name="review_log_one_target"

            )

        ]

    def __str__(self):

        return (

            f"Review Moderation #{self.pk} - "

            f"{self.get_action_display()}"

        )