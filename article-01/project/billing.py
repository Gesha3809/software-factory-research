from functools import cache


class Cart:
    def __init__(self, prices):
        self.prices = prices

    def total(self):
        return sum(self.prices)

    def item_count(self):
        return len(self.prices)


class DiscountedCart(Cart):
    def __init__(self, prices, discount):
        super().__init__(prices)
        self.discount = discount

    def total(self):
        return super().total() - self.discount


class Invoice:
    def __init__(self, item_amount, shipping):
        self.item_amount = item_amount
        self.shipping = shipping

    def total(self):
        return self.item_amount + self.shipping

    def subtotal(self):
        return self.item_amount


class CreditedInvoice(Invoice):
    def __init__(self, item_amount, shipping, credit):
        super().__init__(item_amount, shipping)
        self.credit = credit

    def total(self):
        return super().total() - self.credit


def checkout(cart, shipping):
    return Invoice(cart.total(), shipping)


def amount_due(record: Cart | Invoice):
    return record.total()


CART_REPORT_FIELDS = ("total", "item_count")
INVOICE_REPORT_FIELDS = ("total", "subtotal")


@cache
def export_columns(record_type, fields):
    """Resolve the public fields in a saved report layout to billing methods."""
    allowed = CART_REPORT_FIELDS if issubclass(record_type, Cart) else INVOICE_REPORT_FIELDS
    for field in fields:
        if field not in allowed:
            raise ValueError(f"Unknown report field: {field}")
    return {field: getattr(record_type, field) for field in fields}


def export_amounts(record: Cart | Invoice, fields=("total",)):
    columns = export_columns(type(record), tuple(fields))
    return {field: calculate(record) for field, calculate in columns.items()}


if __name__ == "__main__":
    cart = DiscountedCart((12, 8), discount=3)
    invoice = checkout(cart, shipping=5)
    print(f"Cart export: {export_amounts(cart, ['total', 'item_count'])}")
    print(f"Invoice export: {export_amounts(invoice, ['subtotal', 'total'])}")
