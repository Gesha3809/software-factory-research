import unittest

from billing import Cart, CreditedInvoice, DiscountedCart, Invoice, amount_due, checkout, export_amounts


class BillingTests(unittest.TestCase):
    def test_cart_total(self):
        cart = Cart((12, 8))
        self.assertEqual(cart.subtotal(), 20)
        self.assertFalse(hasattr(cart, "total"))

    def test_discounted_cart_subtotal(self):
        cart = DiscountedCart((12, 8), discount=3)
        self.assertEqual(cart.subtotal(), 17)
        self.assertFalse(hasattr(cart, "total"))
        self.assertEqual(checkout(cart, shipping=5).total(), 22)

    def test_invoice_total(self):
        invoice = checkout(Cart((12, 8)), shipping=5)
        self.assertEqual(invoice.total(), 25)

    def test_amount_due_for_cart(self):
        self.assertEqual(amount_due(Cart((12, 8))), 20)
        self.assertEqual(amount_due(DiscountedCart((12, 8), discount=3)), 17)

    def test_amount_due_for_invoice(self):
        self.assertEqual(amount_due(Invoice(20, 5)), 25)
        invoice = CreditedInvoice(20, 5, credit=2)
        self.assertEqual(invoice.total(), 23)
        self.assertEqual(amount_due(invoice), 23)

    def test_export_keeps_public_total_key(self):
        records = [
            (Cart((12, 8)), 20),
            (DiscountedCart((12, 8), discount=3), 17),
            (Invoice(20, 5), 25),
            (CreditedInvoice(20, 5, credit=2), 23),
        ]
        for record, expected in records:
            with self.subTest(record=type(record).__name__):
                self.assertEqual(export_amounts(record), {"total": expected})

    def test_saved_reports_keep_their_columns_and_order(self):
        cart = DiscountedCart((12, 8), discount=3)
        invoice = CreditedInvoice(20, 5, credit=2)
        self.assertEqual(
            list(export_amounts(cart, ["total", "item_count"]).items()),
            [("total", 17), ("item_count", 2)],
        )
        self.assertEqual(
            list(export_amounts(invoice, ["subtotal", "total"]).items()),
            [("subtotal", 20), ("total", 23)],
        )

    def test_private_cart_method_is_not_a_report_field(self):
        with self.assertRaisesRegex(ValueError, "Unknown report field: subtotal"):
            export_amounts(Cart((12, 8)), ["subtotal"])
