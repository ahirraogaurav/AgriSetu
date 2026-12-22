from types import SimpleNamespace

from django.test import (
    SimpleTestCase,
    RequestFactory,
    override_settings
)

from django.urls import reverse

from marketplace.models import ProductOrder

from sellers.order_filter_forms import SellerOrderFilterForm

from sellers.order_detail_service import (
    get_order_detail_summary,
    get_order_progress
)

from sellers.order_navigation import get_order_list_return_url


class SellerOrderFilterTests(SimpleTestCase):

    def test_empty_filters(self):

        form = SellerOrderFilterForm({})

        self.assertTrue(form.is_valid())

    def test_valid_status(self):

        form = SellerOrderFilterForm({

            "status": ProductOrder.Status.CONFIRMED

        })

        self.assertTrue(form.is_valid())

    def test_invalid_status(self):

        form = SellerOrderFilterForm({

            "status": "invalid_status"

        })

        self.assertFalse(form.is_valid())

    def test_valid_date_range(self):

        form = SellerOrderFilterForm({

            "date_from": "2026-12-01",

            "date_to": "2026-12-21"

        })

        self.assertTrue(form.is_valid())

    def test_invalid_date_range(self):

        form = SellerOrderFilterForm({

            "date_from": "2026-12-21",

            "date_to": "2026-12-01"

        })

        self.assertFalse(form.is_valid())

        self.assertIn("date_to", form.errors)

    def test_valid_sorting(self):

        for sort in [

            "latest",

            "oldest",

            "amount_high",

            "amount_low"

        ]:

            with self.subTest(sort=sort):

                form = SellerOrderFilterForm({

                    "sort": sort

                })

                self.assertTrue(form.is_valid())

    def test_invalid_sorting(self):

        form = SellerOrderFilterForm({

            "sort": "invalid"

        })

        self.assertFalse(form.is_valid())

    def test_search_length_validation(self):

        form = SellerOrderFilterForm({

            "q": "a" * 101

        })

        self.assertFalse(form.is_valid())


class SellerOrderProgressTests(SimpleTestCase):

    def test_placed_order_progress(self):

        order = SimpleNamespace(

            status=ProductOrder.Status.PLACED

        )

        progress = get_order_progress(order)

        self.assertEqual(len(progress), 4)

        self.assertEqual(

            progress[0]["state"],

            "current"

        )

        self.assertEqual(

            progress[1]["state"],

            "pending"

        )

    def test_confirmed_order_progress(self):

        order = SimpleNamespace(

            status=ProductOrder.Status.CONFIRMED

        )

        progress = get_order_progress(order)

        self.assertEqual(

            progress[0]["state"],

            "previous"

        )

        self.assertEqual(

            progress[1]["state"],

            "current"

        )

    def test_ready_order_progress(self):

        order = SimpleNamespace(

            status=ProductOrder.Status.READY

        )

        progress = get_order_progress(order)

        self.assertEqual(

            progress[2]["state"],

            "current"

        )

        self.assertEqual(

            progress[3]["state"],

            "pending"

        )

    def test_completed_order_progress(self):

        order = SimpleNamespace(

            status=ProductOrder.Status.COMPLETED

        )

        progress = get_order_progress(order)

        self.assertEqual(

            progress[3]["state"],

            "current"

        )

        self.assertTrue(

            all(

                stage["state"] == "previous"

                for stage in progress[:3]

            )

        )

    def test_cancelled_order_progress(self):

        order = SimpleNamespace(

            status=ProductOrder.Status.CANCELLED

        )

        progress = get_order_progress(order)

        self.assertEqual(len(progress), 2)

        self.assertEqual(

            progress[-1]["state"],

            "cancelled"

        )

    def test_order_detail_summary(self):

        items = [

            SimpleNamespace(quantity=5),

            SimpleNamespace(quantity=3),

            SimpleNamespace(quantity=2)

        ]

        order = SimpleNamespace(

            items=SimpleNamespace(

                all=lambda: items

            )

        )

        summary = get_order_detail_summary(order)

        self.assertEqual(

            summary["product_count"],

            3

        )

        self.assertEqual(

            summary["total_packages"],

            10

        )


@override_settings(ALLOWED_HOSTS=["testserver"])
class SellerOrderNavigationTests(SimpleTestCase):

    def setUp(self):

        self.factory = RequestFactory()

        self.request = self.factory.get("/")

        self.orders_url = reverse(

            "sellers:product_orders"

        )

    def test_valid_return_url(self):

        return_to = (

            self.orders_url

            + "?status=placed&page=2"

        )

        result = get_order_list_return_url(

            self.request,

            return_to

        )

        self.assertEqual(result, return_to)

    def test_missing_return_url(self):

        result = get_order_list_return_url(

            self.request,

            ""

        )

        self.assertEqual(

            result,

            self.orders_url

        )

    def test_external_redirect_rejected(self):

        result = get_order_list_return_url(

            self.request,

            "https://example.com/"

        )

        self.assertEqual(

            result,

            self.orders_url

        )

    def test_protocol_relative_redirect_rejected(self):

        result = get_order_list_return_url(

            self.request,

            "//example.com/"

        )

        self.assertEqual(

            result,

            self.orders_url

        )

    def test_unrelated_internal_redirect_rejected(self):

        result = get_order_list_return_url(

            self.request,

            "/accounts/login/"

        )

        self.assertEqual(

            result,

            self.orders_url

        )

    def test_url_fragment_rejected(self):

        result = get_order_list_return_url(

            self.request,

            self.orders_url + "#section"

        )

        self.assertEqual(

            result,

            self.orders_url

        )