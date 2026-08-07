"""Merchant compliance example for the Ziptax Python SDK.

Walks the full platform integration flow:

1. Create a merchant (self-managed or TaxCloud-connected)
2. Calculate cart tax for that merchant
3. For TaxCloud-connected merchants only: capture the cart as an order,
   create an exemption certificate, and issue a refund

Everything authenticates with a single Ziptax API key. Per-merchant TaxCloud
credentials, when needed, are stored server-side with SetMerchantCredentials.

Run:
    export ZIPTAX_API_KEY="your-api-key"
    python examples/merchant_compliance.py
"""

import os
import sys

from ziptax import ZipTaxClient
from ziptax.exceptions import ZipTaxAPIError, ZipTaxAuthorizationError
from ziptax.models import (
    CreateExemptionCertificateRequest,
    CreateMerchantRequest,
    ExemptionCertificateBusinessType,
    ExemptionCertificateReason,
    ExemptState,
    ListExemptionCertificatesRequest,
    MerchantAddress,
    MerchantCalculateCartRequest,
    MerchantCart,
    MerchantCartLineItem,
    MerchantCreateOrderFromCartRequest,
    MerchantCreateRefundRequest,
    MerchantCurrency,
    MerchantGetOrderRequest,
    MerchantRefundItem,
    MerchantType,
)

ORIGIN = MerchantAddress(
    line1="1600 Amphitheatre Pkwy",
    city="Mountain View",
    state="CA",
    zip="94043",
)

DESTINATION = MerchantAddress(
    line1="350 5th Ave",
    city="New York",
    state="NY",
    zip="10118",
)


def create_merchant(client: ZipTaxClient) -> str:
    """Create a self-managed merchant and return its UUID."""
    print("=== Creating merchant ===")

    result = client.request.CreateMerchant(
        CreateMerchantRequest(
            merchant_name="Acme Supply Co",
            contact_email="ops@acme.example",
            reference_id="your-internal-id-1042",
            # "self-managed" is active immediately with no TaxCloud invite.
            # Use MerchantType.TAXCLOUD (the default) to invite the merchant
            # to TaxCloud, or pair it with SetMerchantCredentials if they
            # already have a TaxCloud account.
            merchant_type=MerchantType.SELF_MANAGED,
        )
    )

    print(f"  merchant_id: {result.merchant_id}")
    print(f"  {result.status}: {result.message}\n")
    return result.merchant_id


def show_merchant(client: ZipTaxClient, merchant_id: str) -> str:
    """Print a merchant's record and return its compliance status."""
    print("=== Merchant record ===")

    merchant = client.request.GetMerchant(merchant_id)

    print(f"  name:      {merchant.merchant_name}")
    print(f"  status:    {merchant.status}")
    print(f"  reference: {merchant.reference_id}\n")
    return merchant.status


def calculate_cart(client: ZipTaxClient, merchant_id: str) -> str:
    """Calculate tax for a two-line cart and return the cart ID."""
    print("=== Calculating cart tax ===")

    result = client.request.MerchantCalculateCart(
        MerchantCalculateCartRequest(
            merchant_id=merchant_id,
            items=[
                MerchantCart(
                    cart_id="example-cart-1",
                    customer_id="customer-453",
                    currency=MerchantCurrency(currency_code="USD"),
                    origin=ORIGIN,
                    destination=DESTINATION,
                    line_items=[
                        MerchantCartLineItem(
                            index=0,
                            item_id="sku-1",
                            price=10.75,
                            quantity=1.5,
                            tic=0,  # General tangible goods
                        ),
                        MerchantCartLineItem(
                            index=1,
                            item_id="shipping",
                            price=8.95,
                            quantity=1,
                            tic=10001,  # Shipping
                        ),
                    ],
                )
            ],
        )
    )

    cart = result.items[0]
    total_tax = 0.0
    for line in cart.line_items or []:
        print(
            f"  {line.item_id}: rate={line.tax.rate:.5f} "
            f"amount={line.tax.amount:.5f}"
        )
        total_tax += line.tax.amount
    print(f"  total tax: {total_tax:.5f}")

    # connection_id is present only on the TaxCloud-connected path. On the
    # self-managed path nothing is persisted, so it comes back None.
    if result.connection_id:
        print(f"  connection: {result.connection_id}")
    else:
        print("  self-managed: calculation only, nothing persisted")
    print()

    return cart.cart_id


def run_taxcloud_flow(client: ZipTaxClient, merchant_id: str, cart_id: str) -> None:
    """Capture the cart as an order, then refund a line item.

    Only valid for TaxCloud-connected merchants.
    """
    print("=== Capturing cart as an order ===")

    order = client.request.MerchantCreateOrderFromCart(
        MerchantCreateOrderFromCartRequest(
            merchant_id=merchant_id,
            cart_id=cart_id,
            order_id="example-order-1",
            completed=True,
        )
    )
    print(f"  order_id: {order.order_id}")
    print(f"  completed: {order.completed_date}\n")

    print("=== Retrieving the order with refunds ===")
    order = client.request.MerchantGetOrder(
        MerchantGetOrderRequest(
            merchant_id=merchant_id,
            order_id="example-order-1",
            expand="refunds",
        )
    )
    print(f"  line items: {len(order.line_items or [])}")
    print(f"  refunds:    {len(order.refunds or [])}\n")

    print("=== Refunding one unit of sku-1 ===")
    refund = client.request.MerchantCreateRefund(
        MerchantCreateRefundRequest(
            merchant_id=merchant_id,
            order_id="example-order-1",
            # Omit items entirely for a full refund.
            items=[MerchantRefundItem(item_id="sku-1", quantity=1.0)],
        )
    )
    for item in refund.items or []:
        amount = item.tax.amount if item.tax else 0.0
        print(f"  {item.item_id}: qty={item.quantity} tax refunded={amount:.5f}")
    print()


def manage_exemption_certificate(client: ZipTaxClient, merchant_id: str) -> None:
    """Create a resale certificate and list the merchant's certificates.

    Only valid for TaxCloud-connected merchants.
    """
    print("=== Creating an exemption certificate ===")

    cert = client.request.CreateExemptionCertificate(
        CreateExemptionCertificateRequest(
            merchant_id=merchant_id,
            customer_id="customer-453",
            customer_name="Acme Resale LLC",
            customer_business_type=ExemptionCertificateBusinessType.RETAIL_TRADE,
            reason=ExemptionCertificateReason.RESALE,
            reason_description="Resale",  # 20 characters maximum
            address=DESTINATION,
            states=[ExemptState(abbreviation="NY")],
        )
    )
    print(f"  certificate_id: {cert.certificate_id}")
    print("  pass this as exemption_id on later carts and orders\n")

    print("=== Listing certificates ===")
    page = client.request.ListExemptionCertificates(
        ListExemptionCertificatesRequest(merchant_id=merchant_id, limit=20)
    )
    for item in page.items or []:
        print(f"  {item.certificate_id}: {item.customer_name} ({item.reason})")
    if page.next_cursor:
        print(f"  more results available, cursor={page.next_cursor}")
    print()


def main() -> int:
    """Run the merchant compliance walkthrough."""
    api_key = os.environ.get("ZIPTAX_API_KEY")
    if not api_key:
        print("Set ZIPTAX_API_KEY before running this example.")
        return 1

    with ZipTaxClient.api_key(api_key) as client:
        try:
            merchant_id = create_merchant(client)
            status = show_merchant(client, merchant_id)
            cart_id = calculate_cart(client, merchant_id)

            if status == "taxcloud_connected":
                run_taxcloud_flow(client, merchant_id, cart_id)
                manage_exemption_certificate(client, merchant_id)
            else:
                print(
                    "Merchant is not TaxCloud-connected, so orders, refunds, "
                    "and exemption certificates are unavailable. Cart "
                    "calculation is the only transaction endpoint for "
                    "self-managed merchants."
                )

        except ZipTaxAuthorizationError as e:
            # 403 also covers calling a TaxCloud-only endpoint on a
            # self-managed merchant.
            print(f"Not permitted: {e}")
            return 1
        except ZipTaxAPIError as e:
            print(f"API error: {e}")
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
