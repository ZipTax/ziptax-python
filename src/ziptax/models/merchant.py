"""Merchant, transaction, and system models for the Ziptax API.

These models cover the ``/merchant/*``, ``/data/*``, and ``/system/*``
endpoints documented at https://docs.zip.tax.

The merchant layer routes on a merchant's compliance model:

- **TaxCloud-connected** merchants forward to TaxCloud using the credentials
  stored via ``SetMerchantCredentials``. All transaction endpoints are
  available.
- **Self-managed** merchants are calculated in-process by the Ziptax rate
  engine. Only ``MerchantCalculateCart`` is available; the order, refund, and
  exemption certificate endpoints return 403.
"""

from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

# =============================================================================
# Shared Merchant Types
# =============================================================================


class MerchantType(str, Enum):
    """Compliance model a merchant is created under."""

    TAXCLOUD = "taxcloud"
    SELF_MANAGED = "self-managed"


class MerchantStatus(str, Enum):
    """Derived TaxCloud lifecycle status of a merchant."""

    TAXCLOUD_INVITED = "taxcloud_invited"
    TAXCLOUD_CONNECTED = "taxcloud_connected"
    TAXCLOUD_DISCONNECTED = "taxcloud_disconnected"
    EXTERNAL_COMPLIANCE = "external_compliance"


class ExemptionCertificateReason(str, Enum):
    """Reason a customer is exempt from sales tax."""

    FEDERAL_GOVERNMENT = "FederalGovernment"
    STATE_OR_LOCAL_GOVERNMENT = "StateOrLocalGovernment"
    TRIBAL_GOVERNMENT = "TribalGovernment"
    FOREIGN_DIPLOMAT = "ForeignDiplomat"
    CHARITABLE_ORGANIZATION = "CharitableOrganization"
    EDUCATIONAL_ORGANIZATION = "EducationalOrganization"
    RESALE = "Resale"
    AGRICULTURAL_PRODUCTION = "AgriculturalProduction"
    INDUSTRIAL_PRODUCTION_OR_MANUFACTURING = "IndustrialProductionOrManufacturing"
    DIRECT_PAY_PERMIT = "DirectPayPermit"
    DIRECT_MAIL = "DirectMail"
    OTHER = "Other"
    RELIGIOUS_ORGANIZATION = "ReligiousOrganization"


class ExemptionCertificateBusinessType(str, Enum):
    """Type of business an exemption certificate is issued to."""

    ACCOMMODATION_AND_FOOD_SERVICES = "AccommodationAndFoodServices"
    AGRICULTURAL_FORESTRY_FISHING_HUNTING = "AgriculturalForestryFishingHunting"
    CONSTRUCTION = "Construction"
    FINANCE_AND_INSURANCE = "FinanceAndInsurance"
    INFORMATION_PUBLISHING_AND_COMMUNICATIONS = "InformationPublishingAndCommunications"
    MANUFACTURING = "Manufacturing"
    MINING = "Mining"
    REAL_ESTATE = "RealEstate"
    RENTAL_AND_LEASING = "RentalAndLeasing"
    RETAIL_TRADE = "RetailTrade"
    TRANSPORTATION_AND_WAREHOUSING = "TransportationAndWarehousing"
    UTILITIES = "Utilities"
    WHOLESALE_TRADE = "WholesaleTrade"
    BUSINESS_SERVICES = "BusinessServices"
    PROFESSIONAL_SERVICES = "ProfessionalServices"
    EDUCATION_AND_HEALTH_CARE_SERVICES = "EducationAndHealthCareServices"
    NONPROFIT_ORGANIZATION = "NonprofitOrganization"
    GOVERNMENT = "Government"
    NOT_A_BUSINESS = "NotABusiness"
    OTHER = "Other"


class MerchantAddress(BaseModel):
    """Structured address used by merchant cart, order, and certificate calls."""

    model_config = ConfigDict(populate_by_name=True)

    line1: str = Field(
        ...,
        description=(
            "First line of the address: street number and name, PO Box, or "
            "building. Values longer than 50 characters are truncated."
        ),
    )
    city: str = Field(..., description="City or post-town of the address")
    state: str = Field(
        ...,
        description="Two-letter state, province, or territory abbreviation",
    )
    zip: str = Field(
        ...,
        description="Postal or ZIP code (5-digit or ZIP+4 for US addresses)",
    )
    line2: Optional[str] = Field(
        None, description="Second line of the address (apartment, suite, unit)"
    )
    country_code: Optional[Literal["US", "CA"]] = Field(
        "US",
        alias="countryCode",
        description="ISO 3166-1 alpha-2 country code (US or CA). Defaults to US",
    )


class MerchantAddressResponse(BaseModel):
    """Address returned on merchant cart and order responses."""

    model_config = ConfigDict(populate_by_name=True)

    line1: Optional[str] = Field(None, description="First line of the address")
    line2: Optional[str] = Field(None, description="Second line of the address")
    city: Optional[str] = Field(None, description="City or post-town")
    state: Optional[str] = Field(None, description="State abbreviation")
    zip: Optional[str] = Field(None, description="Postal or ZIP code")
    country_code: Optional[str] = Field(
        None, alias="countryCode", description="ISO 3166-1 alpha-2 country code"
    )


class MerchantCurrency(BaseModel):
    """Currency the line-item prices are denominated in."""

    model_config = ConfigDict(populate_by_name=True)

    currency_code: Literal["USD", "CAD"] = Field(
        "USD",
        alias="currencyCode",
        description="ISO 4217 currency code (USD or CAD). Defaults to USD",
    )


class MerchantCurrencyResponse(BaseModel):
    """Currency returned on merchant cart and order responses."""

    model_config = ConfigDict(populate_by_name=True)

    currency_code: Optional[str] = Field(
        None, alias="currencyCode", description="ISO 4217 currency code"
    )


class MerchantTax(BaseModel):
    """Calculated tax rate and amount for a line item."""

    model_config = ConfigDict(populate_by_name=True)

    amount: float = Field(
        ..., description="Calculated tax amount in the transaction currency"
    )
    rate: float = Field(
        ...,
        description="Combined tax rate as a decimal fraction (0.08125 = 8.125%)",
    )


class MerchantRefundTax(BaseModel):
    """Tax amount refunded for a line item."""

    model_config = ConfigDict(populate_by_name=True)

    amount: float = Field(..., description="Tax amount refunded for the item")


class MerchantExemption(BaseModel):
    """Exemption applied to a cart or order."""

    model_config = ConfigDict(populate_by_name=True)

    exemption_id: Optional[str] = Field(
        None,
        alias="exemptionId",
        description=(
            "Identifier of an exemption certificate previously created for the "
            "customer. When provided, the customer is treated as exempt."
        ),
    )
    is_exempt: Optional[bool] = Field(
        None,
        alias="isExempt",
        description=(
            "Whether the customer is exempt. Assumed true when exemption_id is set"
        ),
    )


class LineItemDiscount(BaseModel):
    """Discount applied to a specific line item."""

    model_config = ConfigDict(populate_by_name=True)

    item_id: str = Field(
        ...,
        alias="itemId",
        description="The itemId of the line item this discount applies to",
    )
    type: Literal["percentage", "amount"] = Field(
        ...,
        description="'percentage' (fraction of the price) or 'amount' (fixed value)",
    )
    value: float = Field(
        ...,
        description=(
            "Decimal fraction between 0 and 1 for 'percentage' (0.1 = 10% off), "
            "or a currency amount for 'amount'"
        ),
    )


class OrderLevelDiscount(BaseModel):
    """Discount applied to the order as a whole."""

    model_config = ConfigDict(populate_by_name=True)

    type: Literal["percentage", "amount"] = Field(
        ...,
        description="'percentage' (fraction of the total) or 'amount' (fixed value)",
    )
    value: float = Field(
        ...,
        description=(
            "Decimal fraction between 0 and 1 for 'percentage', "
            "or a currency amount for 'amount'"
        ),
    )


class MerchantDiscounts(BaseModel):
    """Line-item and order-level discounts.

    When discounts are provided, line-item prices must be the pre-discount
    (original) prices. Discounts are not supported for self-managed merchants.
    """

    model_config = ConfigDict(populate_by_name=True)

    line_item_discounts: Optional[List[LineItemDiscount]] = Field(
        None,
        alias="lineItemDiscounts",
        description="Discounts applied before any order-level discount",
    )
    order_discount: Optional[OrderLevelDiscount] = Field(
        None, alias="orderDiscount", description="Discount applied to the order total"
    )


# =============================================================================
# Merchant Management
# =============================================================================


class CreateMerchantRequest(BaseModel):
    """Request payload for creating a merchant."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_name: str = Field(
        ...,
        alias="merchantName",
        min_length=1,
        max_length=255,
        description="Legal or trading name of the merchant business",
    )
    contact_first: Optional[str] = Field(
        None, alias="contactFirst", description="First name of the primary contact"
    )
    contact_last: Optional[str] = Field(
        None, alias="contactLast", description="Last name of the primary contact"
    )
    contact_email: Optional[str] = Field(
        None,
        alias="contactEmail",
        description="Email of the primary contact, used for TaxCloud invitations",
    )
    send_taxcloud_invite: Optional[bool] = Field(
        None,
        alias="sendTaxcloudInvite",
        description=(
            "Send an invite for a merchant who does not already use TaxCloud. "
            "For a merchant who already has TaxCloud, use SetMerchantCredentials "
            "instead. Ignored when merchant_type is 'self-managed'"
        ),
    )
    # No alias: the API field really is snake_case here, unlike every sibling
    # on this request. Confirmed against POST /merchant/create in
    # https://docs.zip.tax/openapi/api-reference.json and against
    # CreateMerchantRequest in the API source (controllers/merchant/models.go).
    # Do not "fix" this to merchantType; the server would ignore it and
    # silently fall back to the default 'taxcloud' compliance model.
    merchant_type: Optional[MerchantType] = Field(
        None,
        description=(
            "Compliance model. 'taxcloud' (the default) starts the TaxCloud "
            "invite process and requires Enterprise; 'self-managed' is active "
            "immediately with no invite. Serialized as the snake_case API "
            "field 'merchant_type'"
        ),
    )
    reference_id: Optional[str] = Field(
        None,
        alias="referenceId",
        max_length=255,
        description="The ID you use in your own system to identify this merchant",
    )


class MerchantMutationResponse(BaseModel):
    """Result of a merchant create, update, delete, or credentials operation."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ..., alias="merchantId", description="UUID of the affected merchant"
    )
    message: str = Field(..., description="Human-readable description of the result")
    status: str = Field(..., description="Result status of the operation")


class MerchantUpdateFields(BaseModel):
    """New field values applied by UpdateMerchant."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_name: str = Field(
        ...,
        alias="merchantName",
        min_length=1,
        max_length=255,
        description="New legal or trading name of the merchant business",
    )
    contact_first: Optional[str] = Field(
        None, alias="contactFirst", description="Updated first name of the contact"
    )
    contact_last: Optional[str] = Field(
        None, alias="contactLast", description="Updated last name of the contact"
    )
    contact_email: Optional[str] = Field(
        None, alias="contactEmail", description="Updated email of the contact"
    )
    reference_id: Optional[str] = Field(
        None,
        alias="referenceId",
        description="The ID you use in your own system to identify this merchant",
    )


class UpdateMerchantRequest(BaseModel):
    """Request payload for updating a merchant."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant to update",
    )
    update: MerchantUpdateFields = Field(
        ..., description="New field values for the merchant"
    )


class MerchantResponse(BaseModel):
    """A merchant record returned by GetMerchant and ListMerchants."""

    model_config = ConfigDict(populate_by_name=True, use_enum_values=True)

    merchant_id: str = Field(
        ..., alias="merchantId", description="UUID of the merchant"
    )
    merchant_name: str = Field(
        ...,
        alias="merchantName",
        description="Legal or trading name of the merchant business",
    )
    status: str = Field(
        ...,
        description=(
            "Derived TaxCloud lifecycle status: taxcloud_invited, "
            "taxcloud_connected, taxcloud_disconnected, or external_compliance"
        ),
    )
    contact_first: Optional[str] = Field(
        None, alias="contactFirst", description="First name of the primary contact"
    )
    contact_last: Optional[str] = Field(
        None, alias="contactLast", description="Last name of the primary contact"
    )
    contact_email: Optional[str] = Field(
        None, alias="contactEmail", description="Email of the primary contact"
    )
    reference_id: Optional[str] = Field(
        None,
        alias="referenceId",
        description="The ID you use in your own system to identify this merchant",
    )


class SetMerchantCredentialsRequest(BaseModel):
    """Request payload for storing a merchant's TaxCloud credentials.

    Credentials are encrypted at rest by the API with AES-256-GCM.
    """

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant whose credentials are being set",
    )
    connection_id: str = Field(
        ...,
        alias="connectionId",
        min_length=1,
        description="TaxCloud connection ID that pairs with the API key",
    )
    api_key: str = Field(
        ...,
        alias="apiKey",
        min_length=1,
        description="TaxCloud API key to associate with the merchant",
    )


# =============================================================================
# Merchant Cart Calculation
# =============================================================================


class MerchantCartLineItem(BaseModel):
    """A line item submitted for merchant cart tax calculation."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(
        ...,
        ge=0,
        description="Zero-based position of the item within the cart. Must be unique",
    )
    item_id: str = Field(
        ...,
        alias="itemId",
        description="Your unique identifier for the line item (e.g. SKU)",
    )
    price: float = Field(
        ...,
        description=(
            "Unit price in the cart's currency. When discounts are provided, "
            "this must be the pre-discount price"
        ),
    )
    quantity: float = Field(
        ..., description="Quantity of the item. Fractional quantities are allowed"
    )
    tic: Optional[int] = Field(
        None,
        description=(
            "Taxability Information Code classifying the product. "
            "Defaults to 0 (general tangible goods) when omitted"
        ),
    )
    product_id: Optional[str] = Field(
        None,
        alias="productId",
        description="Unique ID of the product in the merchant's TaxCloud catalog",
    )


class MerchantCart(BaseModel):
    """A single cart submitted for tax calculation."""

    model_config = ConfigDict(populate_by_name=True)

    customer_id: str = Field(
        ...,
        alias="customerId",
        description="Your identifier for the customer in your own system",
    )
    currency: MerchantCurrency = Field(..., description="Currency information")
    origin: MerchantAddress = Field(..., description="Origin (ship-from) address")
    destination: MerchantAddress = Field(
        ..., description="Destination (ship-to) address"
    )
    line_items: List[MerchantCartLineItem] = Field(
        ...,
        alias="lineItems",
        min_length=1,
        description="The line items in the cart. Tax is calculated per item",
    )
    cart_id: Optional[str] = Field(
        None,
        alias="cartId",
        description=(
            "Your identifier for this cart. If omitted, TaxCloud generates one. "
            "Pass it to CreateOrderFromCart to capture the cart as an order"
        ),
    )
    delivered_by_seller: Optional[bool] = Field(
        None,
        alias="deliveredBySeller",
        description="Whether the seller delivers directly rather than via carrier",
    )
    discounts: Optional[MerchantDiscounts] = Field(
        None, description="Line-item and order-level discounts"
    )
    exemption: Optional[MerchantExemption] = Field(
        None, description="Exemption applied to this cart"
    )


class MerchantCalculateCartRequest(BaseModel):
    """Request payload for merchant cart tax calculation.

    The request body is the same for every merchant; Ziptax routes on the
    merchant's compliance model.
    """

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    items: List[MerchantCart] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="The carts to calculate tax for (up to 100 per call)",
    )
    transaction_date: Optional[str] = Field(
        None,
        alias="transactionDate",
        description=(
            "RFC3339 datetime the carts are calculated for. "
            "Defaults to the current time when omitted"
        ),
    )


class MerchantCartLineItemResponse(BaseModel):
    """A calculated line item in a merchant cart response."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(..., description="Zero-based position within the cart")
    item_id: str = Field(
        ..., alias="itemId", description="Your identifier for the line item"
    )
    price: float = Field(
        ...,
        description=(
            "The unit price tax was calculated on. When discounts were applied, "
            "this is the discounted unit price"
        ),
    )
    quantity: float = Field(..., description="Quantity of the item")
    tax: MerchantTax = Field(..., description="Calculated tax rate and amount")
    original_price: Optional[float] = Field(
        None,
        alias="originalPrice",
        description="The original (pre-discount) unit price, as submitted",
    )
    tic: Optional[int] = Field(
        None, description="Taxability Information Code the item was calculated under"
    )


class MerchantCartResponse(BaseModel):
    """A calculated cart returned by MerchantCalculateCart."""

    model_config = ConfigDict(populate_by_name=True)

    cart_id: str = Field(
        ...,
        alias="cartId",
        description=(
            "Identifier of the calculated cart. For TaxCloud-connected merchants, "
            "pass this to CreateOrderFromCart. Self-managed calculations are not "
            "persisted, so the identifier is for correlation only"
        ),
    )
    customer_id: str = Field(
        ..., alias="customerId", description="Your identifier for the customer"
    )
    currency: MerchantCurrencyResponse = Field(..., description="Currency information")
    origin: MerchantAddressResponse = Field(..., description="Origin address")
    destination: MerchantAddressResponse = Field(..., description="Destination address")
    line_items: Optional[List[MerchantCartLineItemResponse]] = Field(
        None,
        alias="lineItems",
        description="The submitted line items with calculated tax",
    )
    delivered_by_seller: Optional[bool] = Field(
        None,
        alias="deliveredBySeller",
        description=(
            "Whether the seller delivers directly. " "Omitted on the self-managed path"
        ),
    )
    exemption: Optional[MerchantExemption] = Field(
        None,
        description="Exemption information. Omitted on the self-managed path",
    )


class MerchantCalculateCartResponse(BaseModel):
    """Response from merchant cart tax calculation.

    Shape differs slightly by compliance model. TaxCloud-connected merchants
    receive ``connection_id`` and ``transaction_date``; the self-managed path
    omits both because nothing is persisted and no TaxCloud call is made.
    """

    model_config = ConfigDict(populate_by_name=True)

    items: List[MerchantCartResponse] = Field(
        ...,
        description="One calculated cart per submitted cart, in the same order",
    )
    connection_id: Optional[str] = Field(
        None,
        alias="connectionId",
        description=(
            "The TaxCloud connection the calculation ran under. "
            "Omitted for self-managed merchants"
        ),
    )
    transaction_date: Optional[str] = Field(
        None,
        alias="transactionDate",
        description="RFC3339 datetime the carts were calculated for",
    )


# =============================================================================
# Merchant Orders
# =============================================================================


class MerchantOrderLineItem(BaseModel):
    """A line item submitted when creating a merchant order."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(
        ...,
        ge=0,
        description="Zero-based position within the order. Must be unique",
    )
    item_id: str = Field(
        ..., alias="itemId", description="Your unique identifier for the line item"
    )
    price: float = Field(..., description="Unit price the tax was calculated on")
    quantity: float = Field(..., description="Quantity of the item")
    tax: MerchantTax = Field(
        ..., description="The tax rate and amount that was collected"
    )
    tic: Optional[int] = Field(
        None,
        description=(
            "Taxability Information Code. Defaults to 0 (general tangible goods)"
        ),
    )
    product_id: Optional[str] = Field(
        None,
        alias="productId",
        description="Unique ID of the product in the merchant's TaxCloud catalog",
    )


class MerchantCreateOrderRequest(BaseModel):
    """Request payload for recording a merchant order directly."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    order_id: str = Field(
        ...,
        alias="orderId",
        min_length=1,
        description="Your identifier for the order in your own system",
    )
    customer_id: str = Field(
        ..., alias="customerId", description="Your identifier for the customer"
    )
    transaction_date: str = Field(
        ...,
        alias="transactionDate",
        description="RFC3339 datetime the order was purchased on",
    )
    completed_date: str = Field(
        ...,
        alias="completedDate",
        description=(
            "RFC3339 datetime the order was shipped on, "
            "which created the tax liability"
        ),
    )
    origin: MerchantAddress = Field(..., description="Origin address of the order")
    destination: MerchantAddress = Field(
        ..., description="Destination address of the order"
    )
    line_items: List[MerchantOrderLineItem] = Field(
        ...,
        alias="lineItems",
        description="The items on the order, each with its collected tax",
    )
    currency: MerchantCurrency = Field(..., description="Currency information")
    batch_id: Optional[str] = Field(
        None, alias="batchId", description="Batch ID for grouping related orders"
    )
    channel: Optional[str] = Field(
        None,
        description=(
            "Sales channel. Pass amazon, ebay, or walmart to exclude "
            "marketplace-collected tax from filing"
        ),
    )
    delivered_by_seller: Optional[bool] = Field(
        None,
        alias="deliveredBySeller",
        description="Whether the seller delivers directly rather than via carrier",
    )
    discounts: Optional[MerchantDiscounts] = Field(
        None, description="Line-item and order-level discounts"
    )
    exclude_from_filing: Optional[bool] = Field(
        None,
        alias="excludeFromFiling",
        description="Whether to exclude the order from tax filing",
    )
    exemption: Optional[MerchantExemption] = Field(
        None, description="Exemption applied to this order"
    )
    kind: Optional[Literal["order", "credit"]] = Field(
        None, description="'order' for a sale or 'credit' for a credit order"
    )


class MerchantCreateOrderFromCartRequest(BaseModel):
    """Request payload for capturing a calculated cart as an order.

    Only available for TaxCloud-connected merchants; self-managed cart
    calculations are not persisted and cannot be converted into orders.
    """

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    cart_id: str = Field(
        ...,
        alias="cartId",
        min_length=1,
        description="The cartId identifying the calculated cart to convert",
    )
    order_id: str = Field(
        ...,
        alias="orderId",
        min_length=1,
        description="Your identifier for the resulting order",
    )
    completed: Optional[bool] = Field(
        None,
        description=(
            "Whether the order has shipped, creating a tax liability. "
            "Defaults to false. Ignored when completed_date is provided"
        ),
    )
    completed_date: Optional[str] = Field(
        None,
        alias="completedDate",
        description=(
            "RFC3339 datetime the order shipped on. "
            "Takes precedence over the completed field"
        ),
    )
    kind: Optional[Literal["order", "credit"]] = Field(
        None, description="'order' for a sale or 'credit' for a credit order"
    )


class MerchantGetOrderRequest(BaseModel):
    """Request payload for retrieving a merchant order."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    order_id: str = Field(
        ...,
        alias="orderId",
        min_length=1,
        description="Your identifier for the order to retrieve",
    )
    expand: Optional[Literal["refunds"]] = Field(
        None,
        description="Set to 'refunds' to include the order's refunds in the response",
    )


class MerchantUpdateOrderRequest(BaseModel):
    """Request payload for updating a merchant order's completed date."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    order_id: str = Field(
        ...,
        alias="orderId",
        min_length=1,
        description="Your identifier for the order to update",
    )
    completed_date: Optional[str] = Field(
        None,
        alias="completedDate",
        description=(
            "RFC3339 datetime the order was shipped on, "
            "which creates the tax liability"
        ),
    )


class MerchantOrderLineItemResponse(BaseModel):
    """A line item on a merchant order response."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(..., description="Zero-based position within the order")
    item_id: str = Field(
        ..., alias="itemId", description="Your identifier for the line item"
    )
    price: float = Field(..., description="The unit price tax was calculated on")
    quantity: float = Field(..., description="Quantity of the item")
    tax: MerchantTax = Field(..., description="Tax rate and amount for the item")
    original_price: Optional[float] = Field(
        None,
        alias="originalPrice",
        description="The original (pre-discount) unit price, as submitted",
    )
    tic: Optional[int] = Field(
        None, description="Taxability Information Code the item was calculated under"
    )


class MerchantRefundItem(BaseModel):
    """A line item and quantity to refund."""

    model_config = ConfigDict(populate_by_name=True)

    item_id: str = Field(
        ...,
        alias="itemId",
        description="The itemId of the line item to refund, from the original order",
    )
    quantity: float = Field(
        ...,
        description=(
            "Quantity to refund. May be fractional and must not exceed "
            "the quantity on the original order"
        ),
    )


class MerchantRefundItemResponse(BaseModel):
    """A refunded line item returned by CreateRefund."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(..., description="Zero-based position within the refund")
    item_id: str = Field(
        ..., alias="itemId", description="The itemId of the refunded line item"
    )
    price: float = Field(..., description="The unit price refunded")
    quantity: float = Field(..., description="The quantity refunded")
    tax: Optional[MerchantRefundTax] = Field(
        None, description="The tax amount refunded for the item"
    )
    tic: Optional[int] = Field(
        None, description="Taxability Information Code of the refunded item"
    )


class MerchantRefundResponse(BaseModel):
    """A refund recorded against a merchant order."""

    model_config = ConfigDict(populate_by_name=True)

    connection_id: str = Field(
        ...,
        alias="connectionId",
        description="The TaxCloud connection the refund was recorded under",
    )
    batch_id: Optional[str] = Field(
        None, alias="batchId", description="Batch ID grouping related refunds"
    )
    created_date: Optional[str] = Field(
        None,
        alias="createdDate",
        description="RFC3339 datetime the refund was created",
    )
    items: Optional[List[MerchantRefundItemResponse]] = Field(
        None, description="The refunded line items"
    )
    returned_date: Optional[str] = Field(
        None,
        alias="returnedDate",
        description="RFC3339 datetime the refund took effect",
    )


class MerchantCreateRefundRequest(BaseModel):
    """Request payload for refunding a merchant order.

    Omit ``items`` (or send an empty list) to refund the entire order.
    """

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    order_id: str = Field(
        ...,
        alias="orderId",
        min_length=1,
        description="Your identifier for the order to refund",
    )
    items: Optional[List[MerchantRefundItem]] = Field(
        None,
        description="Line items and quantities to refund. Omit for a full refund",
    )
    batch_id: Optional[str] = Field(
        None, alias="batchId", description="Batch ID for grouping related refunds"
    )
    returned_date: Optional[str] = Field(
        None,
        alias="returnedDate",
        description=(
            "Include only if this return amends a previously filed sales tax "
            "return; providing it triggers an Amended Sales Tax Return"
        ),
    )


class MerchantOrderResponse(BaseModel):
    """A merchant order returned by the order endpoints."""

    model_config = ConfigDict(populate_by_name=True)

    order_id: str = Field(
        ..., alias="orderId", description="Your identifier for the order"
    )
    connection_id: str = Field(
        ...,
        alias="connectionId",
        description="The TaxCloud connection the order was recorded under",
    )
    customer_id: Optional[str] = Field(
        None, alias="customerId", description="Your identifier for the customer"
    )
    origin: Optional[MerchantAddressResponse] = Field(
        None, description="Origin address"
    )
    destination: Optional[MerchantAddressResponse] = Field(
        None, description="Destination address"
    )
    currency: Optional[MerchantCurrencyResponse] = Field(
        None, description="Currency information"
    )
    line_items: Optional[List[MerchantOrderLineItemResponse]] = Field(
        None, alias="lineItems", description="The order's line items with tax"
    )
    kind: Optional[str] = Field(
        None, description="'order' for a sale or 'credit' for a credit order"
    )
    channel: Optional[str] = Field(None, description="The sales channel")
    batch_id: Optional[str] = Field(
        None, alias="batchId", description="Batch ID grouping related orders"
    )
    transaction_date: Optional[str] = Field(
        None,
        alias="transactionDate",
        description="RFC3339 datetime the order was purchased on",
    )
    completed_date: Optional[str] = Field(
        None,
        alias="completedDate",
        description="RFC3339 datetime the order was shipped/completed on",
    )
    delivered_by_seller: Optional[bool] = Field(
        None,
        alias="deliveredBySeller",
        description="Whether the seller delivered the order directly",
    )
    exclude_from_filing: Optional[bool] = Field(
        None,
        alias="excludeFromFiling",
        description="Whether the order is excluded from tax filing",
    )
    exemption: Optional[MerchantExemption] = Field(
        None, description="Exemption information"
    )
    refunds: Optional[List[MerchantRefundResponse]] = Field(
        None,
        description=(
            "Refunds recorded against this order. "
            "Only included when the request set expand to 'refunds'"
        ),
    )


# =============================================================================
# Exemption Certificates
# =============================================================================


class ExemptState(BaseModel):
    """A state an exemption certificate is valid in."""

    model_config = ConfigDict(populate_by_name=True)

    abbreviation: str = Field(..., description="Two-letter state abbreviation")


class CreateExemptionCertificateRequest(BaseModel):
    """Request payload for creating an exemption certificate."""

    model_config = ConfigDict(populate_by_name=True, use_enum_values=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    customer_id: str = Field(
        ...,
        alias="customerId",
        description=(
            "Your identifier for the exempt customer. Carts and orders submitted "
            "with this customerId can use the certificate"
        ),
    )
    customer_name: str = Field(
        ...,
        alias="customerName",
        description="Name of the customer the certificate is issued to",
    )
    customer_business_type: ExemptionCertificateBusinessType = Field(
        ...,
        alias="customerBusinessType",
        description="The type of business the customer is",
    )
    reason: ExemptionCertificateReason = Field(
        ..., description="The reason the customer is exempt"
    )
    reason_description: str = Field(
        ...,
        alias="reasonDescription",
        max_length=20,
        description="Short elaboration of the exemption reason (max 20 characters)",
    )
    address: MerchantAddress = Field(..., description="Address of the customer")
    states: List[ExemptState] = Field(
        ..., description="The states the certificate is valid in"
    )
    customer_business_description: Optional[str] = Field(
        None,
        alias="customerBusinessDescription",
        description=(
            "Free-text description of the business. "
            "Provide when customer_business_type is Other"
        ),
    )


class GetExemptionCertificateRequest(BaseModel):
    """Request payload for retrieving an exemption certificate."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    certificate_id: str = Field(
        ...,
        alias="certificateId",
        min_length=1,
        description="The certificateId returned when the certificate was created",
    )


class DeleteExemptionCertificateRequest(BaseModel):
    """Request payload for deleting an exemption certificate."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    certificate_id: str = Field(
        ...,
        alias="certificateId",
        min_length=1,
        description="The certificateId returned when the certificate was created",
    )


class ListExemptionCertificatesRequest(BaseModel):
    """Request payload for listing a merchant's exemption certificates."""

    model_config = ConfigDict(populate_by_name=True)

    merchant_id: str = Field(
        ...,
        alias="merchantId",
        min_length=1,
        description="UUID of the merchant. Must be owned by the calling account",
    )
    customer_id: Optional[str] = Field(
        None,
        alias="customerId",
        description="Filter to certificates belonging to this customerId",
    )
    cursor: Optional[str] = Field(
        None,
        description=(
            "Opaque pagination cursor from the next_cursor of a previous response"
        ),
    )
    limit: Optional[int] = Field(
        None,
        ge=1,
        le=100,
        description="Maximum certificates per page. Defaults to 20, maximum 100",
    )
    ascending: Optional[bool] = Field(
        None, description="Sort ascending. Defaults to false (descending)"
    )
    disabled: Optional[bool] = Field(
        None,
        description="List disabled (revoked) certificates instead of active ones",
    )
    sort_by: Optional[Literal["createdDate", "id"]] = Field(
        None, alias="sortBy", description="Field to sort results by"
    )


class ExemptionCertificateResponse(BaseModel):
    """An exemption certificate stored in TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    certificate_id: str = Field(
        ...,
        alias="certificateId",
        description=(
            "TaxCloud's identifier for the certificate. Use it with "
            "GetExemptionCertificate, DeleteExemptionCertificate, and as "
            "exemption_id on carts and orders"
        ),
    )
    connection_id: str = Field(
        ...,
        alias="connectionId",
        description="The TaxCloud connection the certificate belongs to",
    )
    account_id: int = Field(
        ...,
        alias="accountId",
        description="The TaxCloud account id the certificate belongs to",
    )
    customer_id: str = Field(
        ..., alias="customerId", description="Your identifier for the exempt customer"
    )
    customer_name: str = Field(
        ...,
        alias="customerName",
        description="Name of the customer the certificate was issued to",
    )
    customer_business_type: str = Field(
        ...,
        alias="customerBusinessType",
        description="The type of business the customer is",
    )
    reason: str = Field(..., description="The reason the customer is exempt")
    reason_description: str = Field(
        ...,
        alias="reasonDescription",
        description="Free-text elaboration of the exemption reason",
    )
    created_date: str = Field(
        ...,
        alias="createdDate",
        description="RFC3339 datetime the certificate was created",
    )
    single_purchase: bool = Field(
        ...,
        alias="singlePurchase",
        description=(
            "Whether the certificate covers a single purchase only, "
            "rather than being a blanket certificate"
        ),
    )
    address: Optional[MerchantAddressResponse] = Field(
        None, description="Address of the customer"
    )
    states: Optional[List[ExemptState]] = Field(
        None, description="The states the certificate is valid in"
    )
    customer_business_description: Optional[str] = Field(
        None,
        alias="customerBusinessDescription",
        description="Free-text description of the business",
    )
    disabled_at: Optional[str] = Field(
        None,
        alias="disabledAt",
        description=(
            "RFC3339 datetime the certificate was disabled, "
            "or null while it is active"
        ),
    )


class ExemptionCertificateListResponse(BaseModel):
    """A page of exemption certificates."""

    model_config = ConfigDict(populate_by_name=True)

    items: Optional[List[ExemptionCertificateResponse]] = Field(
        None, description="The certificates on this page of results"
    )
    limit: Optional[int] = Field(
        None, description="The maximum number of results per page that was applied"
    )
    next_cursor: Optional[str] = Field(
        None,
        alias="nextCursor",
        description=(
            "Opaque cursor to pass as 'cursor' on the next call. "
            "Null when there are no further results"
        ),
    )


# =============================================================================
# TIC Data
# =============================================================================


class TicEntry(BaseModel):
    """A single Taxability Information Code in the TIC hierarchy."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="TIC identifier (numeric string)")
    title: str = Field(..., description="Short, localized title of the TIC category")
    label: str = Field(
        ..., description="Longer, localized description of what the category covers"
    )
    nl_title: str = Field(
        ..., description="Non-localized (base English) title of the category"
    )
    nl_label: str = Field(
        ..., description="Non-localized (base English) description of the category"
    )
    parent: str = Field(
        ...,
        description=(
            "TIC code of this code's parent category; empty for top-level categories"
        ),
    )


class TicListItem(BaseModel):
    """Wrapper object around a single TIC entry in the TIC data list."""

    model_config = ConfigDict(populate_by_name=True)

    tic: TicEntry = Field(..., description="The Taxability Information Code entry")


class TicDataResponse(BaseModel):
    """Full list of Taxability Information Codes available to the account."""

    model_config = ConfigDict(populate_by_name=True)

    tic_list: List[TicListItem] = Field(
        default_factory=list, description="Full list of available TICs"
    )


# =============================================================================
# System
# =============================================================================


class HealthComponents(BaseModel):
    """Per-component health detail."""

    model_config = ConfigDict(populate_by_name=True)

    dynamo: str = Field(
        ...,
        description=(
            "DynamoDB connectivity: 'ok', 'config_error', or 'connection_error'"
        ),
    )
    taxdata: str = Field(
        ..., description="Tax-data cache status: 'ok', 'empty', or 'partial'"
    )
    taxdata_count: int = Field(
        ..., description="Number of tax-data records loaded in the in-memory cache"
    )


class HealthResponse(BaseModel):
    """API health check result."""

    model_config = ConfigDict(populate_by_name=True)

    status: str = Field(..., description="Overall health of the API")
    components: HealthComponents = Field(..., description="Per-component detail")


class SystemMetadataResponse(BaseModel):
    """Build and host information for the instance serving the request."""

    model_config = ConfigDict(populate_by_name=True)

    go_version: str = Field(
        ..., description="Go runtime version the running binary was built with"
    )
    hostname: str = Field(
        ..., description="Hostname of the instance serving the request"
    )


class AccountMetrics(BaseModel):
    """Account usage metrics across core, geo, and merchant request pools.

    Returned by ``GetAccountUsage`` (``GET /account/metrics``). For the
    simplified v6.0 shape, see ``V60AccountMetrics``, returned by
    ``GetAccountMetrics`` (``GET /account/v60/metrics``).
    """

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    core_request_count: int = Field(
        ..., description="Core (tax lookup) requests consumed in the current period"
    )
    core_request_limit: int = Field(
        ..., description="Maximum core requests allowed in the current period"
    )
    core_usage_percent: float = Field(
        ..., description="Core request usage as a percentage of the limit (0-100)"
    )
    geo_enabled: bool = Field(
        ...,
        description=(
            "Whether the account has the geocoding entitlement that allows "
            "address and coordinate lookups"
        ),
    )
    geo_request_count: int = Field(
        ..., description="Geocoding requests consumed in the current period"
    )
    geo_request_limit: int = Field(
        ..., description="Maximum geocoding requests allowed in the current period"
    )
    geo_usage_percent: float = Field(
        ..., description="Geocoding request usage as a percentage of the limit"
    )
    merchant_request_count: int = Field(
        ..., description="Merchant requests consumed in the current period"
    )
    merchant_request_limit: int = Field(
        ..., description="Maximum merchant requests allowed in the current period"
    )
    merchant_usage_percent: float = Field(
        ..., description="Merchant request usage as a percentage of the limit"
    )
    is_active: bool = Field(..., description="Whether the account is currently active")
    message: str = Field(..., description="Informational message about the account")


# The delete-certificate endpoint returns an unspecified passthrough body.
DeleteExemptionCertificateResponse = Dict[str, Any]
