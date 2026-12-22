from decimal import Decimal
from uuid import uuid4
from types import SimpleNamespace

from django.template.loader import render_to_string

from marketplace.services.review_moderation_service import (
    submit_review_report
)

from marketplace.services.review_service import (
    get_farmer_received_reviews,
    get_seller_received_reviews
)
from marketplace.models import (

    ReviewReport,

    ReviewModerationLog

)

from marketplace.services.review_moderation_service import (

    submit_review_report,

    moderate_review,

    dismiss_review_report

)
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import (
    CropListing,
    CropRequest,
    CropOrder,
    CropReview,
    ProductListing,
    ProductCheckout,
    ProductOrder,
    ProductOrderItem,
    ProductReview
)

from marketplace.services.review_service import (
    submit_crop_review,
    submit_product_review,
    get_crop_review_summary,
    get_product_review_summary,
    annotate_crop_ratings,
    annotate_product_ratings,
    validate_review_data,
    get_farmer_rating_summary,
get_seller_rating_summary,
get_farmer_received_reviews,
get_seller_received_reviews,
)


class MarketplaceReviewTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        def create_account(username, role):

            email = f"{username}@agrisetu.test"

            return CustomUser.objects.create_user(
                username=username,
                email=email,
                password="ReviewTest@12345",
                role=role,
                verified_email=email,
                email_verified_at=timezone.now()
            )

        cls.buyer = create_account(
            "review_buyer",
            CustomUser.Role.BUYER
        )

        cls.other_buyer = create_account(
            "other_review_buyer",
            CustomUser.Role.BUYER
        )

        cls.farmer = create_account(
            "review_farmer",
            CustomUser.Role.FARMER
        )

        cls.seller = create_account(
            "review_seller",
            CustomUser.Role.SELLER
        )

        cls.crop = CropListing.objects.create(
            farmer=cls.farmer,
            crop_name="Wheat",
            category=CropListing.Category.GRAINS,
            quantity_kg=Decimal("100"),
            price_per_kg=Decimal("30"),
            state="Maharashtra",
            district="Pune",
            village="Wagholi",
            status=CropListing.Status.ACTIVE
        )

        cls.product = ProductListing.objects.create(
            seller=cls.seller,
            product_name="Test Fertilizer",
            sku="REVIEW-001",
            category=ProductListing.Category.OTHER,
            package_size="5 kg bag",
            price_per_unit=Decimal("250"),
            stock_quantity=50,
            status=ProductListing.Status.ACTIVE
        )

        cls.crop_order = cls.make_crop_order(cls.buyer)

        cls.product_item = cls.make_product_item(cls.buyer)


    @classmethod
    def make_crop_order(
        cls,
        buyer,
        status=CropOrder.Status.COMPLETED,
        listing=None
    ):

        listing = listing or cls.crop

        purchase_request = CropRequest.objects.create(
            listing=listing,
            buyer=buyer,
            crop_name=listing.crop_name,
            quantity_kg=Decimal("10"),
            price_per_kg=listing.price_per_kg,
            status=CropRequest.Status.ORDERED
        )

        return CropOrder.objects.create(
            purchase_request=purchase_request,
            status=status
        )


    @classmethod
    def make_product_item(
        cls,
        customer,
        status=ProductOrder.Status.COMPLETED,
        product=None
    ):

        product = product or cls.product

        checkout = ProductCheckout.objects.create(
            customer=customer,
            request_token=uuid4(),
            fulfillment_method=ProductCheckout.Fulfillment.PICKUP,
            total_amount=product.price_per_unit
        )

        order = ProductOrder.objects.create(
            checkout=checkout,
            seller=product.seller,
            seller_business_name="Review Test Business",
            total_amount=product.price_per_unit,
            status=status
        )

        return ProductOrderItem.objects.create(
            order=order,
            product=product,
            product_name=product.product_name,
            sku=product.sku,
            package_size=product.package_size,
            quantity=1,
            price_per_unit=product.price_per_unit
        )


    def test_submit_crop_review(self):

        review = submit_crop_review(
            reviewer=self.buyer,
            order_id=self.crop_order.pk,
            rating=5,
            comment="Excellent wheat quality"
        )

        self.assertEqual(review.rating, 5)
        self.assertEqual(review.reviewer, self.buyer)
        self.assertEqual(review.farmer, self.farmer)
        self.assertEqual(review.listing, self.crop)


    def test_submit_product_review(self):

        review = submit_product_review(
            reviewer=self.buyer,
            order_item_id=self.product_item.pk,
            rating=4,
            comment="Good product"
        )

        self.assertEqual(review.rating, 4)
        self.assertEqual(review.reviewer, self.buyer)
        self.assertEqual(review.seller, self.seller)
        self.assertEqual(review.product, self.product)


    def test_farmer_can_review_purchased_product(self):

        item = self.make_product_item(self.farmer)

        review = submit_product_review(
            reviewer=self.farmer,
            order_item_id=item.pk,
            rating=5
        )

        self.assertEqual(review.reviewer, self.farmer)


    def test_crop_review_ownership(self):

        with self.assertRaises(ValidationError):

            submit_crop_review(
                reviewer=self.other_buyer,
                order_id=self.crop_order.pk,
                rating=5
            )

        self.assertEqual(CropReview.objects.count(), 0)


    def test_product_review_ownership(self):

        with self.assertRaises(ValidationError):

            submit_product_review(
                reviewer=self.other_buyer,
                order_item_id=self.product_item.pk,
                rating=5
            )

        self.assertEqual(ProductReview.objects.count(), 0)


    def test_ineligible_roles(self):

        with self.assertRaises(ValidationError):

            submit_crop_review(
                reviewer=self.farmer,
                order_id=self.crop_order.pk,
                rating=5
            )

        with self.assertRaises(ValidationError):

            submit_product_review(
                reviewer=self.seller,
                order_item_id=self.product_item.pk,
                rating=5
            )


    def test_crop_order_must_be_completed(self):

        for status in [
            CropOrder.Status.CONFIRMED,
            CropOrder.Status.READY,
            CropOrder.Status.CANCELLED
        ]:

            with self.subTest(status=status):

                order = self.make_crop_order(
                    self.buyer,
                    status=status
                )

                with self.assertRaises(ValidationError):

                    submit_crop_review(
                        reviewer=self.buyer,
                        order_id=order.pk,
                        rating=5
                    )

        self.assertEqual(CropReview.objects.count(), 0)


    def test_product_order_must_be_completed(self):

        for status in [
            ProductOrder.Status.PLACED,
            ProductOrder.Status.CONFIRMED,
            ProductOrder.Status.READY,
            ProductOrder.Status.CANCELLED
        ]:

            with self.subTest(status=status):

                item = self.make_product_item(
                    self.buyer,
                    status=status
                )

                with self.assertRaises(ValidationError):

                    submit_product_review(
                        reviewer=self.buyer,
                        order_item_id=item.pk,
                        rating=5
                    )

        self.assertEqual(ProductReview.objects.count(), 0)


    def test_duplicate_crop_review(self):

        review = submit_crop_review(
            reviewer=self.buyer,
            order_id=self.crop_order.pk,
            rating=5
        )

        with self.assertRaises(ValidationError):

            submit_crop_review(
                reviewer=self.buyer,
                order_id=self.crop_order.pk,
                rating=1
            )

        review.refresh_from_db()

        self.assertEqual(review.rating, 5)
        self.assertEqual(CropReview.objects.count(), 1)


    def test_duplicate_product_review(self):

        review = submit_product_review(
            reviewer=self.buyer,
            order_item_id=self.product_item.pk,
            rating=4
        )

        with self.assertRaises(ValidationError):

            submit_product_review(
                reviewer=self.buyer,
                order_item_id=self.product_item.pk,
                rating=1
            )

        review.refresh_from_db()

        self.assertEqual(review.rating, 4)
        self.assertEqual(ProductReview.objects.count(), 1)


    def test_invalid_ratings(self):

        for rating in [0, 6, -1, "five", True, 2.5]:

            with self.subTest(rating=rating):

                with self.assertRaises(ValidationError):

                    validate_review_data(rating, "")


    def test_comment_validation(self):

        self.assertEqual(
            validate_review_data(4, "  Good product  "),
            (4, "Good product")
        )

        self.assertEqual(
            validate_review_data(5, ""),
            (5, "")
        )

        with self.assertRaises(ValidationError):

            validate_review_data(5, "x" * 1001)


    def test_database_rating_constraint(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CropReview.objects.create(
                    order=self.crop_order,
                    rating=6
                )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                ProductReview.objects.create(
                    order_item=self.product_item,
                    rating=0
                )


    def test_crop_rating_summary(self):

        submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5
        )

        other_order = self.make_crop_order(
            self.other_buyer
        )

        submit_crop_review(
            self.other_buyer,
            other_order.pk,
            3
        )

        summary = get_crop_review_summary(self.crop)

        self.assertEqual(summary["review_count"], 2)
        self.assertEqual(summary["average_rating"], 4.0)


    def test_product_rating_summary(self):

        submit_product_review(
            self.buyer,
            self.product_item.pk,
            5
        )

        other_item = self.make_product_item(
            self.other_buyer
        )

        submit_product_review(
            self.other_buyer,
            other_item.pk,
            4
        )

        summary = get_product_review_summary(self.product)

        self.assertEqual(summary["review_count"], 2)
        self.assertEqual(summary["average_rating"], 4.5)


    def test_hidden_reviews_excluded(self):

        crop_review = submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5
        )

        product_review = submit_product_review(
            self.buyer,
            self.product_item.pk,
            4
        )

        crop_review.is_hidden = True
        crop_review.save(update_fields=["is_hidden"])

        product_review.is_hidden = True
        product_review.save(update_fields=["is_hidden"])

        crop_summary = get_crop_review_summary(self.crop)

        product_summary = get_product_review_summary(
            self.product
        )

        self.assertEqual(crop_summary["review_count"], 0)

        self.assertEqual(product_summary["review_count"], 0)

        self.assertEqual(crop_summary["latest_reviews"], [])

        self.assertEqual(product_summary["latest_reviews"], [])

        crop = annotate_crop_ratings(
            CropListing.objects.all()
        ).get(pk=self.crop.pk)

        product = annotate_product_ratings(
            ProductListing.objects.all()
        ).get(pk=self.product.pk)

        self.assertEqual(crop.visible_review_count, 0)
        self.assertEqual(product.visible_review_count, 0)


    def test_empty_review_summary(self):

        crop_summary = get_crop_review_summary(self.crop)

        product_summary = get_product_review_summary(
            self.product
        )

        self.assertEqual(crop_summary["review_count"], 0)
        self.assertIsNone(crop_summary["average_rating"])

        self.assertEqual(product_summary["review_count"], 0)
        self.assertIsNone(product_summary["average_rating"])


    def test_catalogue_rating_annotations(self):

        submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5
        )

        submit_product_review(
            self.buyer,
            self.product_item.pk,
            4
        )

        with self.assertNumQueries(1):

            crop = annotate_crop_ratings(
                CropListing.objects.all()
            ).get(pk=self.crop.pk)

        with self.assertNumQueries(1):

            product = annotate_product_ratings(
                ProductListing.objects.all()
            ).get(pk=self.product.pk)

        self.assertEqual(crop.visible_review_count, 1)
        self.assertEqual(crop.visible_average_rating, 5.0)

        self.assertEqual(product.visible_review_count, 1)
        self.assertEqual(product.visible_average_rating, 4.0)


    def test_crop_review_page(self):

        self.client.force_login(self.buyer)

        url = reverse(
            "marketplace:write_crop_review",
            args=[self.crop_order.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "marketplace/write_review.html"
        )

        response = self.client.post(
            url,
            {
                "rating": 5,
                "comment": "Excellent crop"
            }
        )

        self.assertRedirects(
            response,
            reverse(
                "marketplace:crop_order_detail",
                args=[self.crop_order.pk]
            )
        )

        self.assertEqual(CropReview.objects.count(), 1)


    def test_product_review_page(self):

        self.client.force_login(self.buyer)

        url = reverse(
            "marketplace:write_product_review",
            args=[self.product_item.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            url,
            {
                "rating": 4,
                "comment": "Good product"
            }
        )

        self.assertRedirects(
            response,
            reverse(
                "marketplace:customer_product_order_detail",
                args=[self.product_item.order_id]
            )
        )

        self.assertEqual(ProductReview.objects.count(), 1)


    def test_other_customer_review_pages_denied(self):

        self.client.force_login(self.other_buyer)

        urls = [
            reverse(
                "marketplace:write_crop_review",
                args=[self.crop_order.pk]
            ),
            reverse(
                "marketplace:write_product_review",
                args=[self.product_item.pk]
            )
        ]

        for url in urls:

            self.assertEqual(
                self.client.get(url).status_code,
                404
            )

            self.assertEqual(
                self.client.post(
                    url,
                    {"rating": 5}
                ).status_code,
                404
            )


    def test_review_requires_login(self):

        url = reverse(
            "marketplace:write_product_review",
            args=[self.product_item.pk]
        )

        self.assertEqual(
            self.client.get(url).status_code,
            302
        )


    def test_review_csrf_protection(self):

        csrf_client = Client(
            enforce_csrf_checks=True
        )

        csrf_client.force_login(self.buyer)

        urls = [
            reverse(
                "marketplace:write_crop_review",
                args=[self.crop_order.pk]
            ),
            reverse(
                "marketplace:write_product_review",
                args=[self.product_item.pk]
            )
        ]

        for url in urls:

            response = csrf_client.post(
                url,
                {"rating": 5}
            )

            self.assertEqual(response.status_code, 403)


    def test_invalid_review_form(self):

        self.client.force_login(self.buyer)

        response = self.client.post(
            reverse(
                "marketplace:write_product_review",
                args=[self.product_item.pk]
            ),
            {
                "rating": 6,
                "comment": "Invalid rating"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(response.context["form"].errors)

        self.assertEqual(ProductReview.objects.count(), 0)
    def test_farmer_rating_across_listings(self):

        submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5
        )

        another_crop = CropListing.objects.create(
            farmer=self.farmer,
            crop_name="Soybean",
            category=CropListing.Category.PULSES,
            quantity_kg=Decimal("100"),
            price_per_kg=Decimal("40"),
            state="Maharashtra",
            district="Pune",
            village="Wagholi",
            status=CropListing.Status.ACTIVE
        )

        another_order = self.make_crop_order(
            self.other_buyer,
            listing=another_crop
        )

        submit_crop_review(
            self.other_buyer,
            another_order.pk,
            3
        )

        summary = get_farmer_rating_summary(
            self.farmer.pk
        )

        self.assertEqual(summary["review_count"], 2)

        self.assertEqual(summary["average_rating"], 4.0)


    def test_seller_rating_across_products(self):

        submit_product_review(
            self.buyer,
            self.product_item.pk,
            5
        )

        another_product = ProductListing.objects.create(
            seller=self.seller,
            product_name="Test Seeds",
            sku="RATING-002",
            category=ProductListing.Category.OTHER,
            package_size="1 kg pack",
            price_per_unit=Decimal("200"),
            stock_quantity=30,
            status=ProductListing.Status.ACTIVE
        )

        another_item = self.make_product_item(
            self.other_buyer,
            product=another_product
        )

        submit_product_review(
            self.other_buyer,
            another_item.pk,
            3
        )

        summary = get_seller_rating_summary(
            self.seller.pk
        )

        self.assertEqual(summary["review_count"], 2)

        self.assertEqual(summary["average_rating"], 4.0)


    def test_provider_rating_without_reviews(self):

        for summary in [
            get_farmer_rating_summary(self.farmer.pk),
            get_seller_rating_summary(self.seller.pk)
        ]:

            self.assertEqual(summary["review_count"], 0)

            self.assertIsNone(summary["average_rating"])


    def test_hidden_provider_ratings_excluded(self):

        crop_review = submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5
        )

        product_review = submit_product_review(
            self.buyer,
            self.product_item.pk,
            4
        )

        crop_review.is_hidden = True

        crop_review.save(
            update_fields=["is_hidden"]
        )

        product_review.is_hidden = True

        product_review.save(
            update_fields=["is_hidden"]
        )

        farmer_summary = get_farmer_received_reviews(
            self.farmer.pk
        )

        seller_summary = get_seller_received_reviews(
            self.seller.pk
        )

        self.assertEqual(farmer_summary["review_count"], 0)

        self.assertEqual(seller_summary["review_count"], 0)

        self.assertEqual(farmer_summary["latest_reviews"], [])

        self.assertEqual(seller_summary["latest_reviews"], [])

        self.assertEqual(
            get_farmer_rating_summary(
                self.farmer.pk
            )["review_count"],
            0
        )

        self.assertEqual(
            get_seller_rating_summary(
                self.seller.pk
            )["review_count"],
            0
        )


    def test_farmer_received_reviews_limit(self):

        for index in range(6):

            order = self.make_crop_order(self.buyer)

            submit_crop_review(
                self.buyer,
                order.pk,
                5,
                f"Crop review {index}"
            )

        with self.assertNumQueries(2):

            summary = get_farmer_received_reviews(
                self.farmer.pk
            )

        self.assertEqual(summary["review_count"], 6)

        self.assertEqual(
            len(summary["latest_reviews"]),
            5
        )

        self.assertEqual(
            summary["latest_reviews"][0]["comment"],
            "Crop review 5"
        )


    def test_seller_received_reviews_limit(self):

        for index in range(6):

            item = self.make_product_item(self.buyer)

            submit_product_review(
                self.buyer,
                item.pk,
                4,
                f"Product review {index}"
            )

        with self.assertNumQueries(2):

            summary = get_seller_received_reviews(
                self.seller.pk
            )

        self.assertEqual(summary["review_count"], 6)

        self.assertEqual(
            len(summary["latest_reviews"]),
            5
        )

        self.assertEqual(
            summary["latest_reviews"][0]["comment"],
            "Product review 5"
        )


    def test_farmer_dashboard_received_reviews(self):

        submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5,
            "Excellent crop quality"
        )

        self.client.force_login(self.farmer)

        response = self.client.get(
            reverse("farmers:dashboard")
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["received_reviews"]["review_count"],
            1
        )

        self.assertContains(
            response,
            "Excellent crop quality"
        )

        self.assertTemplateUsed(
            response,
            "components/dashboard_received_reviews.html"
        )


    def test_seller_dashboard_received_reviews(self):

        submit_product_review(
            self.buyer,
            self.product_item.pk,
            4,
            "Good fertilizer quality"
        )

        self.client.force_login(self.seller)

        response = self.client.get(
            reverse("sellers:dashboard")
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["received_reviews"]["review_count"],
            1
        )

        self.assertContains(
            response,
            "Good fertilizer quality"
        )

        self.assertTemplateUsed(
            response,
            "components/dashboard_received_reviews.html"
        )

    def create_review_admin(self):

        email = "review_admin@agrisetu.test"

        return CustomUser.objects.create_superuser(

            username="review_admin",

            email=email,

            password="ReviewAdmin@12345",

            role=CustomUser.Role.ADMIN,

            verified_email=email,

            email_verified_at=timezone.now()

        )


    def make_reported_crop_review(self):

        review = submit_crop_review(

            self.buyer,

            self.crop_order.pk,

            5,

            "Test crop review"

        )

        report = submit_review_report(

            reporter=self.other_buyer,

            review_type="crop",

            review_id=review.pk,

            reason=ReviewReport.Reason.SPAM,

            details="Test report"

        )

        return review, report
    def test_crop_report_submission(self):

        review, report = self.make_reported_crop_review()

        self.assertEqual(report.crop_review, review)

        self.assertEqual(report.reporter, self.other_buyer)

        self.assertEqual(

            report.status,

            ReviewReport.Status.PENDING

        )

        self.assertFalse(review.is_hidden)


    def test_product_report_submission(self):

        review = submit_product_review(

            self.buyer,

            self.product_item.pk,

            4

        )

        report = submit_review_report(

            reporter=self.seller,

            review_type="product",

            review_id=review.pk,

            reason=ReviewReport.Reason.MISLEADING

        )

        self.assertEqual(report.product_review, review)

        self.assertEqual(report.reporter, self.seller)


    def test_duplicate_review_report(self):

        review, report = self.make_reported_crop_review()

        with self.assertRaises(ValidationError):

            submit_review_report(

                self.other_buyer,

                "crop",

                review.pk,

                ReviewReport.Reason.OFFENSIVE

            )

        report.refresh_from_db()

        self.assertEqual(

            report.reason,

            ReviewReport.Reason.SPAM

        )

        self.assertEqual(ReviewReport.objects.count(), 1)


    def test_cannot_report_own_review(self):

        review = submit_crop_review(

            self.buyer,

            self.crop_order.pk,

            5

        )

        with self.assertRaises(ValidationError):

            submit_review_report(

                self.buyer,

                "crop",

                review.pk,

                ReviewReport.Reason.SPAM

            )


    def test_cannot_report_hidden_review(self):

        review = submit_crop_review(

            self.buyer,

            self.crop_order.pk,

            5

        )

        review.is_hidden = True

        review.save(update_fields=["is_hidden"])

        with self.assertRaises(ValidationError):

            submit_review_report(

                self.other_buyer,

                "crop",

                review.pk,

                ReviewReport.Reason.SPAM

            )


    def test_invalid_report_reason(self):

        review = submit_crop_review(

            self.buyer,

            self.crop_order.pk,

            5

        )

        with self.assertRaises(ValidationError):

            submit_review_report(

                self.other_buyer,

                "crop",

                review.pk,

                "invalid_reason"

            )


    def test_other_reason_requires_details(self):

        review = submit_crop_review(

            self.buyer,

            self.crop_order.pk,

            5

        )

        with self.assertRaises(ValidationError):

            submit_review_report(

                self.other_buyer,

                "crop",

                review.pk,

                ReviewReport.Reason.OTHER,

                ""

            )


    def test_report_target_database_constraint(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                ReviewReport.objects.create(

                    reporter=self.buyer,

                    reason=ReviewReport.Reason.SPAM

                )


    def test_unauthorized_review_moderation(self):

        review, report = self.make_reported_crop_review()

        with self.assertRaises(ValidationError):

            moderate_review(

                self.other_buyer,

                "crop",

                review.pk,

                "hide",

                "Unauthorized attempt"

            )

        review.refresh_from_db()

        self.assertFalse(review.is_hidden)


    def test_staff_only_cannot_moderate(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        moderator.is_superuser = False

        moderator.save(update_fields=["is_superuser"])

        with self.assertRaises(ValidationError):

            moderate_review(

                moderator,

                "crop",

                review.pk,

                "hide",

                "Unauthorized attempt"

            )


    def test_hide_review_and_update_ratings(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        another_report = submit_review_report(

            self.farmer,

            "crop",

            review.pk,

            ReviewReport.Reason.MISLEADING

        )

        moderate_review(

            moderator,

            "crop",

            review.pk,

            "hide",

            "Confirmed policy violation"

        )

        review.refresh_from_db()

        report.refresh_from_db()

        another_report.refresh_from_db()

        self.assertTrue(review.is_hidden)

        self.assertEqual(

            report.status,

            ReviewReport.Status.ACTION_TAKEN

        )

        self.assertEqual(

            another_report.status,

            ReviewReport.Status.ACTION_TAKEN

        )

        self.assertEqual(report.reviewed_by, moderator)

        self.assertIsNotNone(report.reviewed_at)

        self.assertEqual(

            get_crop_review_summary(

                self.crop

            )["review_count"],

            0

        )

        self.assertTrue(

            ReviewModerationLog.objects.filter(

                crop_review=review,

                action=ReviewModerationLog.Action.HIDE,

                moderator=moderator

            ).exists()

        )


    def test_restore_hidden_review(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        moderate_review(

            moderator,

            "crop",

            review.pk,

            "hide",

            "Initial review decision"

        )

        moderate_review(

            moderator,

            "crop",

            review.pk,

            "restore",

            "Review approved after investigation"

        )

        review.refresh_from_db()

        report.refresh_from_db()

        self.assertFalse(review.is_hidden)

        self.assertEqual(

            get_crop_review_summary(

                self.crop

            )["review_count"],

            1

        )

        self.assertEqual(

            ReviewModerationLog.objects.filter(

                crop_review=review

            ).count(),

            2

        )

        self.assertEqual(

            report.status,

            ReviewReport.Status.ACTION_TAKEN

        )


    def test_duplicate_moderation_action(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        for _ in range(2):

            moderate_review(

                moderator,

                "crop",

                review.pk,

                "hide",

                "Test moderation action"

            )

        self.assertEqual(

            ReviewModerationLog.objects.count(),

            1

        )


    def test_dismiss_report_preserves_review(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        dismiss_review_report(

            moderator,

            report.pk,

            "Review does not violate platform rules"

        )

        report.refresh_from_db()

        review.refresh_from_db()

        self.assertFalse(review.is_hidden)

        self.assertEqual(

            report.status,

            ReviewReport.Status.DISMISSED

        )

        self.assertEqual(report.reviewed_by, moderator)


    def test_cannot_dismiss_resolved_report(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        dismiss_review_report(

            moderator,

            report.pk,

            "Report dismissed"

        )

        with self.assertRaises(ValidationError):

            dismiss_review_report(

                moderator,

                report.pk,

                "Second dismissal"

            )


    def test_review_report_form_submission(self):

        review = submit_crop_review(

            self.buyer,

            self.crop_order.pk,

            5

        )

        self.client.force_login(self.other_buyer)

        url = reverse(

            "marketplace:report_review",

            args=["crop", review.pk]

        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "marketplace/report_review.html"

        )

        response = self.client.post(

            url,

            {

                "reason": ReviewReport.Reason.SPAM,

                "details": "Test report"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(

            ReviewReport.objects.filter(

                crop_review=review,

                reporter=self.other_buyer

            ).exists()

        )


    def test_seller_received_review_reporting(self):

        review = submit_product_review(

            self.buyer,

            self.product_item.pk,

            4

        )

        self.client.force_login(self.seller)

        response = self.client.post(

            reverse(

                "marketplace:report_review",

                args=["product", review.pk]

            ),

            {

                "reason": ReviewReport.Reason.MISLEADING,

                "details": "Test seller report"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(

            ReviewReport.objects.filter(

                reporter=self.seller,

                product_review=review

            ).exists()

        )


    def test_reporting_requires_login_and_csrf(self):

        review = submit_crop_review(

            self.buyer,

            self.crop_order.pk,

            5

        )

        url = reverse(

            "marketplace:report_review",

            args=["crop", review.pk]

        )

        self.assertEqual(

            self.client.get(url).status_code,

            302

        )

        csrf_client = Client(

            enforce_csrf_checks=True

        )

        csrf_client.force_login(self.other_buyer)

        response = csrf_client.post(

            url,

            {

                "reason": ReviewReport.Reason.SPAM

            }

        )

        self.assertEqual(response.status_code, 403)


    def test_admin_review_report_pages(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        self.client.force_login(self.other_buyer)

        response = self.client.get(

            reverse("administration:review_reports")

        )

        self.assertEqual(response.status_code, 403)

        self.client.force_login(moderator)

        response = self.client.get(

            reverse("administration:review_reports")

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.context["stats"]["pending"],

            1

        )

        detail_response = self.client.get(

            reverse(

                "administration:review_report_detail",

                args=[report.pk]

            )

        )

        self.assertEqual(detail_response.status_code, 200)

        self.assertContains(

            detail_response,

            "Test crop review"

        )


    def test_admin_review_moderation_post(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        self.client.force_login(moderator)

        url = reverse(

            "administration:review_report_action",

            args=[report.pk]

        )

        response = self.client.post(

            url,

            {

                "action": "hide",

                "reason": "Test hide action"

            }

        )

        self.assertEqual(response.status_code, 302)

        review.refresh_from_db()

        self.assertTrue(review.is_hidden)

        response = self.client.post(

            url,

            {

                "action": "restore",

                "reason": "Test restore action"

            }

        )

        self.assertEqual(response.status_code, 302)

        review.refresh_from_db()

        self.assertFalse(review.is_hidden)


    def test_admin_moderation_action_protection(self):

        review, report = self.make_reported_crop_review()

        moderator = self.create_review_admin()

        url = reverse(

            "administration:review_report_action",

            args=[report.pk]

        )

        self.client.force_login(self.other_buyer)

        response = self.client.post(

            url,

            {

                "action": "hide",

                "reason": "Unauthorized action"

            }

        )

        self.assertEqual(response.status_code, 403)

        self.client.force_login(moderator)

        self.assertEqual(

            self.client.get(url).status_code,

            405

        )

        csrf_client = Client(

            enforce_csrf_checks=True

        )

        csrf_client.force_login(moderator)

        response = csrf_client.post(

            url,

            {

                "action": "hide",

                "reason": "Missing CSRF token"

            }

        )

        self.assertEqual(response.status_code, 403)

        review.refresh_from_db()

        self.assertFalse(review.is_hidden)
    def test_crop_review_reported_status(self):

        review = submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5
        )

        submit_review_report(
            reporter=self.other_buyer,
            review_type="crop",
            review_id=review.pk,
            reason=ReviewReport.Reason.MISLEADING,
            details="Test crop review report"
        )

        summary = get_crop_review_summary(
            self.crop,
            viewer_id=self.other_buyer.pk
        )

        result = summary["latest_reviews"][0]

        self.assertTrue(result.viewer_has_reported)

        self.assertEqual(
            result.review_author_id,
            self.buyer.pk
        )

        html = render_to_string(
            "components/marketplace_reviews.html",
            {
                "request": SimpleNamespace(
                    user=self.other_buyer
                ),
                "review_type": "crop",
                "review_summary": summary
            }
        )

        self.assertIn("Reported", html)

        self.assertNotIn(
            reverse(
                "marketplace:report_review",
                args=["crop", review.pk]
            ),
            html
        )


    def test_product_review_reported_status(self):

        review = submit_product_review(
            self.buyer,
            self.product_item.pk,
            4
        )

        submit_review_report(
            reporter=self.other_buyer,
            review_type="product",
            review_id=review.pk,
            reason=ReviewReport.Reason.MISLEADING,
            details="Test product review report"
        )

        summary = get_product_review_summary(
            self.product,
            viewer_id=self.other_buyer.pk
        )

        result = summary["latest_reviews"][0]

        self.assertTrue(result.viewer_has_reported)

        self.assertEqual(
            result.review_author_id,
            self.buyer.pk
        )

        html = render_to_string(
            "components/marketplace_reviews.html",
            {
                "request": SimpleNamespace(
                    user=self.other_buyer
                ),
                "review_type": "product",
                "review_summary": summary
            }
        )

        self.assertIn("Reported", html)

        self.assertNotIn(
            reverse(
                "marketplace:report_review",
                args=["product", review.pk]
            ),
            html
        )


    def test_own_review_report_button_hidden(self):

        review = submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5
        )

        report_url = reverse(
            "marketplace:report_review",
            args=["crop", review.pk]
        )

        for viewer in [
            self.buyer,
            self.other_buyer
        ]:

            with self.subTest(viewer=viewer.username):

                summary = get_crop_review_summary(
                    self.crop,
                    viewer_id=viewer.pk
                )

                html = render_to_string(
                    "components/marketplace_reviews.html",
                    {
                        "request": SimpleNamespace(
                            user=viewer
                        ),
                        "review_type": "crop",
                        "review_summary": summary
                    }
                )

                if viewer.pk == self.buyer.pk:

                    self.assertNotIn(
                        report_url,
                        html
                    )

                else:

                    self.assertIn(
                        report_url,
                        html
                    )


    def test_review_reporting_status_privacy(self):

        review = submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            4
        )

        submit_review_report(
            reporter=self.other_buyer,
            review_type="crop",
            review_id=review.pk,
            reason=ReviewReport.Reason.MISLEADING,
            details="Private reporting status test"
        )

        reporter_summary = get_crop_review_summary(
            self.crop,
            viewer_id=self.other_buyer.pk
        )

        farmer_summary = get_crop_review_summary(
            self.crop,
            viewer_id=self.farmer.pk
        )

        anonymous_summary = get_crop_review_summary(
            self.crop
        )

        self.assertTrue(
            reporter_summary["latest_reviews"][0]
            .viewer_has_reported
        )

        self.assertFalse(
            farmer_summary["latest_reviews"][0]
            .viewer_has_reported
        )

        self.assertFalse(
            anonymous_summary["latest_reviews"][0]
            .viewer_has_reported
        )


    def test_farmer_dashboard_reported_badge(self):

        review = submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            4
        )

        before = get_farmer_received_reviews(
            self.farmer.pk
        )

        self.assertFalse(
            before["latest_reviews"][0][
                "viewer_has_reported"
            ]
        )

        submit_review_report(
            reporter=self.farmer,
            review_type="crop",
            review_id=review.pk,
            reason=ReviewReport.Reason.MISLEADING,
            details="Farmer dashboard badge test"
        )

        summary = get_farmer_received_reviews(
            self.farmer.pk
        )

        self.assertTrue(
            summary["latest_reviews"][0][
                "viewer_has_reported"
            ]
        )

        html = render_to_string(
            "components/dashboard_received_reviews.html",
            {
                "received_reviews": summary,
                "request": SimpleNamespace(
                    user=self.farmer
                )
            }
        )

        self.assertIn("Reported", html)

        self.assertNotIn(
            reverse(
                "marketplace:report_review",
                args=["crop", review.pk]
            ),
            html
        )


    def test_seller_dashboard_reported_badge(self):

        review = submit_product_review(
            self.buyer,
            self.product_item.pk,
            5
        )

        before = get_seller_received_reviews(
            self.seller.pk
        )

        self.assertFalse(
            before["latest_reviews"][0][
                "viewer_has_reported"
            ]
        )

        submit_review_report(
            reporter=self.seller,
            review_type="product",
            review_id=review.pk,
            reason=ReviewReport.Reason.MISLEADING,
            details="Seller dashboard badge test"
        )

        summary = get_seller_received_reviews(
            self.seller.pk
        )

        self.assertTrue(
            summary["latest_reviews"][0][
                "viewer_has_reported"
            ]
        )

        html = render_to_string(
            "components/dashboard_received_reviews.html",
            {
                "received_reviews": summary,
                "request": SimpleNamespace(
                    user=self.seller
                )
            }
        )

        self.assertIn("Reported", html)

        self.assertNotIn(
            reverse(
                "marketplace:report_review",
                args=["product", review.pk]
            ),
            html
        )


    def test_review_reporting_query_optimization(self):

        for index in range(6):

            order = self.make_crop_order(
                self.buyer
            )

            submit_crop_review(
                self.buyer,
                order.pk,
                4,
                f"Crop review {index}"
            )

            item = self.make_product_item(
                self.buyer
            )

            submit_product_review(
                self.buyer,
                item.pk,
                5,
                f"Product review {index}"
            )

        with self.assertNumQueries(2):

            crop_summary = get_crop_review_summary(
                self.crop,
                viewer_id=self.other_buyer.pk
            )

        with self.assertNumQueries(2):

            product_summary = get_product_review_summary(
                self.product,
                viewer_id=self.other_buyer.pk
            )

        with self.assertNumQueries(2):

            farmer_summary = get_farmer_received_reviews(
                self.farmer.pk
            )

        with self.assertNumQueries(2):

            seller_summary = get_seller_received_reviews(
                self.seller.pk
            )

        self.assertEqual(
            crop_summary["review_count"],
            6
        )

        self.assertEqual(
            product_summary["review_count"],
            6
        )

        self.assertEqual(
            len(farmer_summary["latest_reviews"]),
            5
        )

        self.assertEqual(
            len(seller_summary["latest_reviews"]),
            5
        )


    def test_reporting_preserves_review_rating(self):

        review = submit_crop_review(
            self.buyer,
            self.crop_order.pk,
            5
        )

        other_order = self.make_crop_order(
            self.other_buyer
        )

        submit_crop_review(
            self.other_buyer,
            other_order.pk,
            3
        )

        before = get_crop_review_summary(
            self.crop
        )

        submit_review_report(
            reporter=self.farmer,
            review_type="crop",
            review_id=review.pk,
            reason=ReviewReport.Reason.MISLEADING,
            details="Rating consistency test"
        )

        after = get_crop_review_summary(
            self.crop,
            viewer_id=self.farmer.pk
        )

        self.assertEqual(
            before["average_rating"],
            after["average_rating"]
        )

        self.assertEqual(
            after["average_rating"],
            4.0
        )

        self.assertEqual(
            after["review_count"],
            2
        )

        review.refresh_from_db()

        self.assertFalse(review.is_hidden)