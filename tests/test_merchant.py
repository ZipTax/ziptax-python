"""Tests for the merchant, TIC data, and system API functions."""

import pytest
from pydantic import ValidationError

from ziptax.exceptions import ZipTaxValidationError
from ziptax.models import (
    AccountMetrics,
    CreateExemptionCertificateRequest,
    CreateMerchantRequest,
    DeleteExemptionCertificateRequest,
    ExemptionCertificateBusinessType,
    ExemptionCertificateListResponse,
    ExemptionCertificateReason,
    ExemptionCertificateResponse,
    ExemptState,
    GetExemptionCertificateRequest,
    HealthResponse,
    ListExemptionCertificatesRequest,
    MerchantAddress,
    MerchantCalculateCartRequest,
    MerchantCalculateCartResponse,
    MerchantCart,
    MerchantCartLineItem,
    MerchantCreateOrderFromCartRequest,
    MerchantCreateOrderRequest,
    MerchantCreateRefundRequest,
    MerchantCurrency,
    MerchantGetOrderRequest,
    MerchantMutationResponse,
    MerchantOrderLineItem,
    MerchantOrderResponse,
    MerchantRefundItem,
    MerchantRefundResponse,
    MerchantResponse,
    MerchantTax,
    MerchantType,
    MerchantUpdateFields,
    MerchantUpdateOrderRequest,
    SetMerchantCredentialsRequest,
    SystemMetadataResponse,
    TicDataResponse,
    UpdateMerchantRequest,
)
from ziptax.resources.functions import Functions

MERCHANT_ID = "9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13"


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def merchant_mutation_response():
    """Standard merchant mutation response body."""
    return {
        "merchantId": MERCHANT_ID,
        "message": "Merchant created successfully",
        "status": "success",
    }


@pytest.fixture
def merchant_record():
    """A single merchant record."""
    return {
        "merchantId": MERCHANT_ID,
        "merchantName": "Acme Supply Co",
        "status": "taxcloud_connected",
        "contactFirst": "Dana",
        "contactLast": "Reyes",
        "contactEmail": "ops@acme.example",
        "referenceId": "acct-1042",
    }


@pytest.fixture
def sample_cart_request():
    """A one-cart MerchantCalculateCartRequest."""
    return MerchantCalculateCartRequest(
        merchant_id=MERCHANT_ID,
        items=[
            MerchantCart(
                cart_id="my-cart-1",
                customer_id="customer-453",
                currency=MerchantCurrency(currency_code="USD"),
                origin=MerchantAddress(
                    line1="1600 Amphitheatre Pkwy",
                    city="Mountain View",
                    state="CA",
                    zip="94043",
                ),
                destination=MerchantAddress(
                    line1="350 5th Ave",
                    city="New York",
                    state="NY",
                    zip="10118",
                ),
                line_items=[
                    MerchantCartLineItem(
                        index=0, item_id="sku-1", price=10.75, quantity=1.5, tic=0
                    ),
                    MerchantCartLineItem(
                        index=1, item_id="ship", price=8.95, quantity=1, tic=10001
                    ),
                ],
            )
        ],
    )


@pytest.fixture
def taxcloud_cart_response():
    """Cart response for a TaxCloud-connected merchant."""
    return {
        "connectionId": "25eb9b97-0000-0000-0000-000000000000",
        "transactionDate": "2026-08-04T14:00:00Z",
        "items": [
            {
                "cartId": "my-cart-1",
                "customerId": "customer-453",
                "currency": {"currencyCode": "USD"},
                "deliveredBySeller": False,
                "exemption": {"isExempt": False},
                "origin": {
                    "line1": "1600 Amphitheatre Pkwy",
                    "city": "Mountain View",
                    "state": "CA",
                    "zip": "94043",
                    "countryCode": "US",
                },
                "destination": {
                    "line1": "350 5th Ave",
                    "city": "New York",
                    "state": "NY",
                    "zip": "10118",
                    "countryCode": "US",
                },
                "lineItems": [
                    {
                        "index": 0,
                        "itemId": "sku-1",
                        "tic": 0,
                        "price": 10.75,
                        "originalPrice": 10.75,
                        "quantity": 1.5,
                        "tax": {"rate": 0.08875, "amount": 1.43109},
                    }
                ],
            }
        ],
    }


@pytest.fixture
def self_managed_cart_response():
    """Cart response for a self-managed merchant.

    The self-managed path omits connectionId, transactionDate,
    deliveredBySeller, and exemption.
    """
    return {
        "items": [
            {
                "cartId": "my-cart-1",
                "customerId": "customer-453",
                "currency": {"currencyCode": "USD"},
                "origin": {
                    "line1": "1600 Amphitheatre Pkwy",
                    "city": "Mountain View",
                    "state": "CA",
                    "zip": "94043",
                    "countryCode": "US",
                },
                "destination": {
                    "line1": "350 5th Ave",
                    "city": "New York",
                    "state": "NY",
                    "zip": "10118",
                    "countryCode": "US",
                },
                "lineItems": [
                    {
                        "index": 0,
                        "itemId": "sku-1",
                        "originalPrice": 10.75,
                        "price": 10.75,
                        "quantity": 1.5,
                        "tax": {"rate": 0.08875, "amount": 1.43109},
                    }
                ],
            }
        ]
    }


@pytest.fixture
def merchant_order_response():
    """A merchant order response body."""
    return {
        "orderId": "my-order-1",
        "connectionId": "25eb9b97-0000-0000-0000-000000000000",
        "customerId": "customer-453",
        "channel": None,
        "kind": "order",
        "currency": {"currencyCode": "USD"},
        "deliveredBySeller": False,
        "excludeFromFiling": False,
        "exemption": {"isExempt": False},
        "transactionDate": "2026-08-04T14:00:00Z",
        "completedDate": "2026-08-05T09:00:00Z",
        "origin": {
            "line1": "1600 Amphitheatre Pkwy",
            "city": "Mountain View",
            "state": "CA",
            "zip": "94043",
            "countryCode": "US",
        },
        "destination": {
            "line1": "350 5th Ave",
            "city": "New York",
            "state": "NY",
            "zip": "10118",
            "countryCode": "US",
        },
        "lineItems": [
            {
                "index": 0,
                "itemId": "sku-1",
                "originalPrice": 10.75,
                "price": 10.75,
                "quantity": 1.5,
                "tax": {"rate": 0.08875, "amount": 1.43109},
                "tic": 0,
            }
        ],
    }


@pytest.fixture
def exemption_certificate_response():
    """An exemption certificate response body."""
    return {
        "accountId": 12345,
        "certificateId": "cert-abc-123",
        "connectionId": "25eb9b97-0000-0000-0000-000000000000",
        "createdDate": "2026-08-04T14:00:00Z",
        "customerId": "customer-453",
        "customerName": "Acme Resale LLC",
        "customerBusinessType": "RetailTrade",
        "reason": "Resale",
        "reasonDescription": "Resale",
        "singlePurchase": False,
        "disabledAt": None,
        "address": {
            "line1": "350 5th Ave",
            "city": "New York",
            "state": "NY",
            "zip": "10118",
            "countryCode": "US",
        },
        "states": [{"abbreviation": "NY"}],
    }


# =============================================================================
# Merchant Management
# =============================================================================


class TestCreateMerchant:
    """Test cases for CreateMerchant."""

    def test_basic_request(
        self, mock_http_client, mock_config, merchant_mutation_response
    ):
        """Creating a merchant returns the new merchant ID."""
        mock_http_client.post.return_value = merchant_mutation_response
        functions = Functions(mock_http_client, mock_config)

        result = functions.CreateMerchant(
            CreateMerchantRequest(merchant_name="Acme Supply Co")
        )

        assert isinstance(result, MerchantMutationResponse)
        assert result.merchant_id == MERCHANT_ID
        assert result.status == "success"

    def test_uses_correct_path(
        self, mock_http_client, mock_config, merchant_mutation_response
    ):
        """CreateMerchant posts to /merchant/create."""
        mock_http_client.post.return_value = merchant_mutation_response
        functions = Functions(mock_http_client, mock_config)

        functions.CreateMerchant(CreateMerchantRequest(merchant_name="Acme"))

        assert mock_http_client.post.call_args[0][0] == "/merchant/create"

    def test_self_managed_serialization(
        self, mock_http_client, mock_config, merchant_mutation_response
    ):
        """merchant_type serializes to the snake_case API field.

        This one field is snake_case while every sibling is camelCase, so it
        reads like an oversight and invites a "fix" to merchantType. It is
        not: POST /merchant/create declares merchant_type in the published
        OpenAPI spec, and CreateMerchantRequest in the API source tags it
        `json:"merchant_type"`.

        The consequence of getting this wrong is silent. An unrecognized key
        leaves the field empty, and normalizeMerchantType("") returns
        MerchantTypeTaxCloud with ok=true, so a caller asking for a
        self-managed merchant would get a TaxCloud merchant plus an invite
        flow, with no error anywhere. Hence the negative assertion below.
        """
        mock_http_client.post.return_value = merchant_mutation_response
        functions = Functions(mock_http_client, mock_config)

        functions.CreateMerchant(
            CreateMerchantRequest(
                merchant_name="Acme Supply Co",
                contact_email="ops@acme.example",
                reference_id="acct-1042",
                merchant_type=MerchantType.SELF_MANAGED,
            )
        )

        body = mock_http_client.post.call_args[1]["json"]
        assert body["merchantName"] == "Acme Supply Co"
        assert body["contactEmail"] == "ops@acme.example"
        assert body["referenceId"] == "acct-1042"
        assert body["merchant_type"] == "self-managed"
        assert "merchantType" not in body

    def test_empty_name_rejected(self):
        """An empty merchant name fails model validation."""
        with pytest.raises(ValidationError):
            CreateMerchantRequest(merchant_name="")

    def test_optional_fields_omitted(
        self, mock_http_client, mock_config, merchant_mutation_response
    ):
        """Unset optional fields are excluded from the request body."""
        mock_http_client.post.return_value = merchant_mutation_response
        functions = Functions(mock_http_client, mock_config)

        functions.CreateMerchant(CreateMerchantRequest(merchant_name="Acme"))

        body = mock_http_client.post.call_args[1]["json"]
        assert body == {"merchantName": "Acme"}


class TestUpdateMerchant:
    """Test cases for UpdateMerchant."""

    def test_basic_request(
        self, mock_http_client, mock_config, merchant_mutation_response
    ):
        """Updating a merchant nests the fields under 'update'."""
        mock_http_client.post.return_value = merchant_mutation_response
        functions = Functions(mock_http_client, mock_config)

        result = functions.UpdateMerchant(
            UpdateMerchantRequest(
                merchant_id=MERCHANT_ID,
                update=MerchantUpdateFields(merchant_name="Acme Supply Company"),
            )
        )

        assert isinstance(result, MerchantMutationResponse)
        assert mock_http_client.post.call_args[0][0] == "/merchant/update"
        body = mock_http_client.post.call_args[1]["json"]
        assert body["merchantId"] == MERCHANT_ID
        assert body["update"]["merchantName"] == "Acme Supply Company"

    def test_empty_merchant_id_rejected(self):
        """An empty merchant_id fails model validation."""
        with pytest.raises(ValidationError):
            UpdateMerchantRequest(
                merchant_id="", update=MerchantUpdateFields(merchant_name="Acme")
            )


class TestGetAndDeleteMerchant:
    """Test cases for GetMerchant and DeleteMerchant."""

    def test_get_merchant(self, mock_http_client, mock_config, merchant_record):
        """GetMerchant posts the merchant ID and parses the record."""
        mock_http_client.post.return_value = merchant_record
        functions = Functions(mock_http_client, mock_config)

        merchant = functions.GetMerchant(MERCHANT_ID)

        assert isinstance(merchant, MerchantResponse)
        assert merchant.merchant_id == MERCHANT_ID
        assert merchant.merchant_name == "Acme Supply Co"
        assert merchant.status == "taxcloud_connected"
        assert merchant.reference_id == "acct-1042"
        assert mock_http_client.post.call_args[0][0] == "/merchant/get"
        assert mock_http_client.post.call_args[1]["json"] == {"merchantId": MERCHANT_ID}

    def test_delete_merchant(
        self, mock_http_client, mock_config, merchant_mutation_response
    ):
        """DeleteMerchant posts to /merchant/delete."""
        mock_http_client.post.return_value = merchant_mutation_response
        functions = Functions(mock_http_client, mock_config)

        result = functions.DeleteMerchant(MERCHANT_ID)

        assert isinstance(result, MerchantMutationResponse)
        assert mock_http_client.post.call_args[0][0] == "/merchant/delete"

    @pytest.mark.parametrize("bad_id", ["", "   "])
    def test_empty_merchant_id_validation(self, mock_http_client, mock_config, bad_id):
        """Blank merchant IDs are rejected before the request is made."""
        functions = Functions(mock_http_client, mock_config)

        with pytest.raises(ZipTaxValidationError, match="Merchant ID cannot be empty"):
            functions.GetMerchant(bad_id)

        mock_http_client.post.assert_not_called()

    def test_non_string_merchant_id_validation(self, mock_http_client, mock_config):
        """A non-string merchant ID is rejected."""
        functions = Functions(mock_http_client, mock_config)

        with pytest.raises(ZipTaxValidationError, match="must be a string"):
            functions.DeleteMerchant(12345)

    @pytest.mark.parametrize(
        "bad_id",
        [
            "not-a-uuid",
            "9f4c1e2a-7b3d-4c5e-8a91",  # truncated
            "9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13-extra",
            "zzzzzzzz-7b3d-4c5e-8a91-2f6b0d4e7c13",  # non-hex
        ],
    )
    def test_malformed_uuid_rejected(self, mock_http_client, mock_config, bad_id):
        """A merchant ID that is not a UUID fails fast, before any request."""
        functions = Functions(mock_http_client, mock_config)

        with pytest.raises(ZipTaxValidationError, match="must be a valid UUID"):
            functions.GetMerchant(bad_id)

        mock_http_client.post.assert_not_called()

    def test_surrounding_whitespace_tolerated(
        self, mock_http_client, mock_config, merchant_record
    ):
        """A UUID padded with whitespace passes validation."""
        mock_http_client.post.return_value = merchant_record
        functions = Functions(mock_http_client, mock_config)

        functions.GetMerchant(f"  {MERCHANT_ID}  ")

    def test_uuid_without_hyphens_accepted(
        self, mock_http_client, mock_config, merchant_record
    ):
        """uuid.UUID accepts the unhyphenated form, so the SDK does too."""
        mock_http_client.post.return_value = merchant_record
        functions = Functions(mock_http_client, mock_config)

        functions.GetMerchant(MERCHANT_ID.replace("-", ""))


class TestListMerchants:
    """Test cases for ListMerchants."""

    def test_basic_request(self, mock_http_client, mock_config, merchant_record):
        """ListMerchants parses the bare array response."""
        mock_http_client.get.return_value = [merchant_record, merchant_record]
        functions = Functions(mock_http_client, mock_config)

        merchants = functions.ListMerchants()

        assert len(merchants) == 2
        assert all(isinstance(m, MerchantResponse) for m in merchants)
        assert mock_http_client.get.call_args[0][0] == "/merchant/list"

    def test_empty_list(self, mock_http_client, mock_config):
        """An empty response yields an empty list."""
        mock_http_client.get.return_value = []
        functions = Functions(mock_http_client, mock_config)

        assert functions.ListMerchants() == []

    def test_null_body(self, mock_http_client, mock_config):
        """A null response body yields an empty list rather than raising."""
        mock_http_client.get.return_value = None
        functions = Functions(mock_http_client, mock_config)

        assert functions.ListMerchants() == []

    def test_minimal_record(self, mock_http_client, mock_config):
        """Only merchantId, merchantName, and status are required."""
        mock_http_client.get.return_value = [
            {
                "merchantId": MERCHANT_ID,
                "merchantName": "Acme",
                "status": "external_compliance",
            }
        ]
        functions = Functions(mock_http_client, mock_config)

        merchant = functions.ListMerchants()[0]

        assert merchant.contact_email is None
        assert merchant.status == "external_compliance"


class TestMerchantCredentials:
    """Test cases for the merchant credential functions."""

    def test_set_credentials(
        self, mock_http_client, mock_config, merchant_mutation_response
    ):
        """SetMerchantCredentials posts the connection ID and API key."""
        mock_http_client.post.return_value = merchant_mutation_response
        functions = Functions(mock_http_client, mock_config)

        result = functions.SetMerchantCredentials(
            SetMerchantCredentialsRequest(
                merchant_id=MERCHANT_ID,
                connection_id="conn-uuid",
                api_key="taxcloud-key",
            )
        )

        assert isinstance(result, MerchantMutationResponse)
        assert mock_http_client.post.call_args[0][0] == "/merchant/credentials/set"
        body = mock_http_client.post.call_args[1]["json"]
        assert body["connectionId"] == "conn-uuid"
        assert body["apiKey"] == "taxcloud-key"

    def test_delete_credentials(
        self, mock_http_client, mock_config, merchant_mutation_response
    ):
        """DeleteMerchantCredentials posts only the merchant ID."""
        mock_http_client.post.return_value = merchant_mutation_response
        functions = Functions(mock_http_client, mock_config)

        functions.DeleteMerchantCredentials(MERCHANT_ID)

        assert mock_http_client.post.call_args[0][0] == "/merchant/credentials/delete"
        assert mock_http_client.post.call_args[1]["json"] == {"merchantId": MERCHANT_ID}

    def test_no_get_credentials_function(self, mock_http_client, mock_config):
        """The undocumented credentials/get endpoint is not exposed."""
        functions = Functions(mock_http_client, mock_config)

        assert not hasattr(functions, "GetMerchantCredentials")


# =============================================================================
# Merchant Cart Calculation
# =============================================================================


class TestMerchantCalculateCart:
    """Test cases for MerchantCalculateCart."""

    def test_uses_correct_path(
        self,
        mock_http_client,
        mock_config,
        sample_cart_request,
        taxcloud_cart_response,
    ):
        """MerchantCalculateCart posts to /merchant/cart/calculate."""
        mock_http_client.post.return_value = taxcloud_cart_response
        functions = Functions(mock_http_client, mock_config)

        functions.MerchantCalculateCart(sample_cart_request)

        assert mock_http_client.post.call_args[0][0] == "/merchant/cart/calculate"

    def test_request_serialization(
        self,
        mock_http_client,
        mock_config,
        sample_cart_request,
        taxcloud_cart_response,
    ):
        """The request body uses camelCase aliases and nests line items."""
        mock_http_client.post.return_value = taxcloud_cart_response
        functions = Functions(mock_http_client, mock_config)

        functions.MerchantCalculateCart(sample_cart_request)

        body = mock_http_client.post.call_args[1]["json"]
        assert body["merchantId"] == MERCHANT_ID
        cart = body["items"][0]
        assert cart["customerId"] == "customer-453"
        assert cart["cartId"] == "my-cart-1"
        assert cart["currency"] == {"currencyCode": "USD"}
        assert cart["origin"]["countryCode"] == "US"
        assert cart["lineItems"][0] == {
            "index": 0,
            "itemId": "sku-1",
            "price": 10.75,
            "quantity": 1.5,
            "tic": 0,
        }

    def test_no_credentials_in_body(
        self,
        mock_http_client,
        mock_config,
        sample_cart_request,
        taxcloud_cart_response,
    ):
        """Reserved credential keys are never sent; the API rejects them."""
        mock_http_client.post.return_value = taxcloud_cart_response
        functions = Functions(mock_http_client, mock_config)

        functions.MerchantCalculateCart(sample_cart_request)

        body = mock_http_client.post.call_args[1]["json"]
        lowered = {k.lower() for k in body}
        assert "apikey" not in lowered
        assert "connectionid" not in lowered
        assert "xapikey" not in lowered

    def test_taxcloud_response_parsed(
        self,
        mock_http_client,
        mock_config,
        sample_cart_request,
        taxcloud_cart_response,
    ):
        """The TaxCloud-connected response shape parses fully."""
        mock_http_client.post.return_value = taxcloud_cart_response
        functions = Functions(mock_http_client, mock_config)

        result = functions.MerchantCalculateCart(sample_cart_request)

        assert isinstance(result, MerchantCalculateCartResponse)
        assert result.connection_id == "25eb9b97-0000-0000-0000-000000000000"
        assert result.transaction_date == "2026-08-04T14:00:00Z"
        cart = result.items[0]
        assert cart.cart_id == "my-cart-1"
        assert cart.delivered_by_seller is False
        assert cart.line_items[0].tax.rate == 0.08875
        assert cart.line_items[0].tax.amount == 1.43109
        assert cart.line_items[0].original_price == 10.75

    def test_self_managed_response_parsed(
        self,
        mock_http_client,
        mock_config,
        sample_cart_request,
        self_managed_cart_response,
    ):
        """The self-managed response omits connectionId and still parses."""
        mock_http_client.post.return_value = self_managed_cart_response
        functions = Functions(mock_http_client, mock_config)

        result = functions.MerchantCalculateCart(sample_cart_request)

        assert isinstance(result, MerchantCalculateCartResponse)
        assert result.connection_id is None
        assert result.transaction_date is None
        cart = result.items[0]
        assert cart.delivered_by_seller is None
        assert cart.exemption is None
        assert cart.line_items[0].tax.amount == 1.43109

    def test_transaction_date_forwarded(
        self, mock_http_client, mock_config, taxcloud_cart_response
    ):
        """An explicit transaction date is forwarded."""
        mock_http_client.post.return_value = taxcloud_cart_response
        functions = Functions(mock_http_client, mock_config)

        functions.MerchantCalculateCart(
            MerchantCalculateCartRequest(
                merchant_id=MERCHANT_ID,
                transaction_date="2026-01-15T09:30:00Z",
                items=[
                    MerchantCart(
                        customer_id="c1",
                        currency=MerchantCurrency(currency_code="USD"),
                        origin=MerchantAddress(
                            line1="a", city="b", state="CA", zip="94043"
                        ),
                        destination=MerchantAddress(
                            line1="c", city="d", state="NY", zip="10118"
                        ),
                        line_items=[
                            MerchantCartLineItem(
                                index=0, item_id="s", price=1.0, quantity=1.0
                            )
                        ],
                    )
                ],
            )
        )

        body = mock_http_client.post.call_args[1]["json"]
        assert body["transactionDate"] == "2026-01-15T09:30:00Z"

    def test_empty_items_rejected(self):
        """At least one cart is required."""
        with pytest.raises(ValidationError):
            MerchantCalculateCartRequest(merchant_id=MERCHANT_ID, items=[])

    def test_empty_line_items_rejected(self):
        """At least one line item is required per cart."""
        with pytest.raises(ValidationError):
            MerchantCart(
                customer_id="c1",
                currency=MerchantCurrency(currency_code="USD"),
                origin=MerchantAddress(line1="a", city="b", state="CA", zip="94043"),
                destination=MerchantAddress(
                    line1="c", city="d", state="NY", zip="10118"
                ),
                line_items=[],
            )

    def test_negative_index_rejected(self):
        """Line item index must be zero-based and non-negative."""
        with pytest.raises(ValidationError):
            MerchantCartLineItem(index=-1, item_id="s", price=1.0, quantity=1.0)

    def test_invalid_currency_rejected(self):
        """Only USD and CAD are accepted."""
        with pytest.raises(ValidationError):
            MerchantCurrency(currency_code="GBP")

    def test_invalid_country_code_rejected(self):
        """Only US and CA are accepted on merchant addresses."""
        with pytest.raises(ValidationError):
            MerchantAddress(
                line1="a", city="b", state="CA", zip="94043", country_code="GB"
            )


# =============================================================================
# Merchant Orders
# =============================================================================


class TestMerchantOrders:
    """Test cases for the merchant order functions."""

    def test_create_order(self, mock_http_client, mock_config, merchant_order_response):
        """MerchantCreateOrder posts to /merchant/order/create."""
        mock_http_client.post.return_value = merchant_order_response
        functions = Functions(mock_http_client, mock_config)

        order = functions.MerchantCreateOrder(
            MerchantCreateOrderRequest(
                merchant_id=MERCHANT_ID,
                order_id="my-order-1",
                customer_id="customer-453",
                transaction_date="2026-08-04T14:00:00Z",
                completed_date="2026-08-05T09:00:00Z",
                origin=MerchantAddress(
                    line1="1600 Amphitheatre Pkwy",
                    city="Mountain View",
                    state="CA",
                    zip="94043",
                ),
                destination=MerchantAddress(
                    line1="350 5th Ave", city="New York", state="NY", zip="10118"
                ),
                currency=MerchantCurrency(currency_code="USD"),
                line_items=[
                    MerchantOrderLineItem(
                        index=0,
                        item_id="sku-1",
                        price=10.75,
                        quantity=1.5,
                        tax=MerchantTax(amount=1.43109, rate=0.08875),
                    )
                ],
            )
        )

        assert isinstance(order, MerchantOrderResponse)
        assert order.order_id == "my-order-1"
        assert mock_http_client.post.call_args[0][0] == "/merchant/order/create"
        body = mock_http_client.post.call_args[1]["json"]
        assert body["lineItems"][0]["tax"] == {"amount": 1.43109, "rate": 0.08875}

    def test_create_order_from_cart(
        self, mock_http_client, mock_config, merchant_order_response
    ):
        """MerchantCreateOrderFromCart posts cartId and orderId."""
        mock_http_client.post.return_value = merchant_order_response
        functions = Functions(mock_http_client, mock_config)

        order = functions.MerchantCreateOrderFromCart(
            MerchantCreateOrderFromCartRequest(
                merchant_id=MERCHANT_ID,
                cart_id="my-cart-1",
                order_id="my-order-1",
                completed=True,
            )
        )

        assert isinstance(order, MerchantOrderResponse)
        assert (
            mock_http_client.post.call_args[0][0] == "/merchant/order/create-from-cart"
        )
        body = mock_http_client.post.call_args[1]["json"]
        assert body["cartId"] == "my-cart-1"
        assert body["orderId"] == "my-order-1"
        assert body["completed"] is True

    def test_create_order_from_cart_requires_ids(self):
        """Blank cart_id or order_id fails model validation."""
        with pytest.raises(ValidationError):
            MerchantCreateOrderFromCartRequest(
                merchant_id=MERCHANT_ID, cart_id="", order_id="my-order-1"
            )
        with pytest.raises(ValidationError):
            MerchantCreateOrderFromCartRequest(
                merchant_id=MERCHANT_ID, cart_id="my-cart-1", order_id=""
            )

    def test_get_order(self, mock_http_client, mock_config, merchant_order_response):
        """MerchantGetOrder posts to /merchant/order/get."""
        mock_http_client.post.return_value = merchant_order_response
        functions = Functions(mock_http_client, mock_config)

        order = functions.MerchantGetOrder(
            MerchantGetOrderRequest(merchant_id=MERCHANT_ID, order_id="my-order-1")
        )

        assert isinstance(order, MerchantOrderResponse)
        assert order.line_items[0].tax.amount == 1.43109
        assert mock_http_client.post.call_args[0][0] == "/merchant/order/get"

    def test_get_order_with_expand(
        self, mock_http_client, mock_config, merchant_order_response
    ):
        """expand='refunds' is forwarded and refunds parse."""
        with_refunds = dict(merchant_order_response)
        with_refunds["refunds"] = [
            {
                "connectionId": "25eb9b97-0000-0000-0000-000000000000",
                "createdDate": "2026-08-06T09:00:00Z",
                "items": [
                    {
                        "index": 0,
                        "itemId": "sku-1",
                        "price": 10.75,
                        "quantity": 1.0,
                        "tax": {"amount": 0.954},
                        "tic": 0,
                    }
                ],
            }
        ]
        mock_http_client.post.return_value = with_refunds
        functions = Functions(mock_http_client, mock_config)

        order = functions.MerchantGetOrder(
            MerchantGetOrderRequest(
                merchant_id=MERCHANT_ID, order_id="my-order-1", expand="refunds"
            )
        )

        assert mock_http_client.post.call_args[1]["json"]["expand"] == "refunds"
        assert order.refunds[0].items[0].tax.amount == 0.954

    def test_invalid_expand_rejected(self):
        """Only 'refunds' is a valid expand value."""
        with pytest.raises(ValidationError):
            MerchantGetOrderRequest(
                merchant_id=MERCHANT_ID, order_id="o", expand="everything"
            )

    def test_update_order(self, mock_http_client, mock_config, merchant_order_response):
        """MerchantUpdateOrder posts the new completed date."""
        mock_http_client.post.return_value = merchant_order_response
        functions = Functions(mock_http_client, mock_config)

        functions.MerchantUpdateOrder(
            MerchantUpdateOrderRequest(
                merchant_id=MERCHANT_ID,
                order_id="my-order-1",
                completed_date="2026-08-06T10:00:00Z",
            )
        )

        assert mock_http_client.post.call_args[0][0] == "/merchant/order/update"
        body = mock_http_client.post.call_args[1]["json"]
        assert body["completedDate"] == "2026-08-06T10:00:00Z"

    def test_order_response_minimal(self, mock_http_client, mock_config):
        """Only orderId and connectionId are required on the response."""
        mock_http_client.post.return_value = {
            "orderId": "o1",
            "connectionId": "c1",
        }
        functions = Functions(mock_http_client, mock_config)

        order = functions.MerchantGetOrder(
            MerchantGetOrderRequest(merchant_id=MERCHANT_ID, order_id="o1")
        )

        assert order.order_id == "o1"
        assert order.line_items is None


class TestMerchantRefunds:
    """Test cases for MerchantCreateRefund."""

    def test_full_refund(self, mock_http_client, mock_config):
        """Omitting items requests a full refund."""
        mock_http_client.post.return_value = {
            "connectionId": "c1",
            "createdDate": "2026-08-06T09:00:00Z",
            "items": [],
        }
        functions = Functions(mock_http_client, mock_config)

        refund = functions.MerchantCreateRefund(
            MerchantCreateRefundRequest(merchant_id=MERCHANT_ID, order_id="my-order-1")
        )

        assert isinstance(refund, MerchantRefundResponse)
        assert mock_http_client.post.call_args[0][0] == "/merchant/refund/create"
        body = mock_http_client.post.call_args[1]["json"]
        assert "items" not in body

    def test_partial_refund(self, mock_http_client, mock_config):
        """Supplying items scopes a partial refund."""
        mock_http_client.post.return_value = {
            "connectionId": "c1",
            "items": [
                {
                    "index": 0,
                    "itemId": "sku-1",
                    "price": 10.75,
                    "quantity": 1.0,
                    "tax": {"amount": 0.954},
                }
            ],
        }
        functions = Functions(mock_http_client, mock_config)

        refund = functions.MerchantCreateRefund(
            MerchantCreateRefundRequest(
                merchant_id=MERCHANT_ID,
                order_id="my-order-1",
                items=[MerchantRefundItem(item_id="sku-1", quantity=1.0)],
            )
        )

        body = mock_http_client.post.call_args[1]["json"]
        assert body["items"] == [{"itemId": "sku-1", "quantity": 1.0}]
        assert refund.items[0].tax.amount == 0.954

    def test_refund_without_tax(self, mock_http_client, mock_config):
        """A refund item without a tax block still parses."""
        mock_http_client.post.return_value = {
            "connectionId": "c1",
            "items": [{"index": 0, "itemId": "sku-1", "price": 10.75, "quantity": 1.0}],
        }
        functions = Functions(mock_http_client, mock_config)

        refund = functions.MerchantCreateRefund(
            MerchantCreateRefundRequest(merchant_id=MERCHANT_ID, order_id="o1")
        )

        assert refund.items[0].tax is None


# =============================================================================
# Exemption Certificates
# =============================================================================


class TestExemptionCertificates:
    """Test cases for the exemption certificate functions."""

    def _request(self):
        return CreateExemptionCertificateRequest(
            merchant_id=MERCHANT_ID,
            customer_id="customer-453",
            customer_name="Acme Resale LLC",
            customer_business_type=(ExemptionCertificateBusinessType.RETAIL_TRADE),
            reason=ExemptionCertificateReason.RESALE,
            reason_description="Resale",
            address=MerchantAddress(
                line1="350 5th Ave", city="New York", state="NY", zip="10118"
            ),
            states=[ExemptState(abbreviation="NY")],
        )

    def test_create(
        self, mock_http_client, mock_config, exemption_certificate_response
    ):
        """CreateExemptionCertificate posts enum values as strings."""
        mock_http_client.post.return_value = exemption_certificate_response
        functions = Functions(mock_http_client, mock_config)

        cert = functions.CreateExemptionCertificate(self._request())

        assert isinstance(cert, ExemptionCertificateResponse)
        assert cert.certificate_id == "cert-abc-123"
        assert mock_http_client.post.call_args[0][0] == "/merchant/cert/create"
        body = mock_http_client.post.call_args[1]["json"]
        assert body["customerBusinessType"] == "RetailTrade"
        assert body["reason"] == "Resale"
        assert body["states"] == [{"abbreviation": "NY"}]

    def test_reason_description_length_limit(self):
        """reason_description is capped at 20 characters."""
        with pytest.raises(ValidationError):
            CreateExemptionCertificateRequest(
                merchant_id=MERCHANT_ID,
                customer_id="c",
                customer_name="n",
                customer_business_type=(ExemptionCertificateBusinessType.RETAIL_TRADE),
                reason=ExemptionCertificateReason.RESALE,
                reason_description="x" * 21,
                address=MerchantAddress(line1="a", city="b", state="NY", zip="10118"),
                states=[ExemptState(abbreviation="NY")],
            )

    def test_invalid_reason_rejected(self):
        """An unknown exemption reason fails model validation."""
        with pytest.raises(ValidationError):
            CreateExemptionCertificateRequest(
                merchant_id=MERCHANT_ID,
                customer_id="c",
                customer_name="n",
                customer_business_type=(ExemptionCertificateBusinessType.RETAIL_TRADE),
                reason="NotAReason",
                reason_description="x",
                address=MerchantAddress(line1="a", city="b", state="NY", zip="10118"),
                states=[ExemptState(abbreviation="NY")],
            )

    def test_get(self, mock_http_client, mock_config, exemption_certificate_response):
        """GetExemptionCertificate posts to /merchant/cert/get."""
        mock_http_client.post.return_value = exemption_certificate_response
        functions = Functions(mock_http_client, mock_config)

        cert = functions.GetExemptionCertificate(
            GetExemptionCertificateRequest(
                merchant_id=MERCHANT_ID, certificate_id="cert-abc-123"
            )
        )

        assert cert.customer_name == "Acme Resale LLC"
        assert cert.disabled_at is None
        assert mock_http_client.post.call_args[0][0] == "/merchant/cert/get"

    def test_list(self, mock_http_client, mock_config, exemption_certificate_response):
        """ListExemptionCertificates forwards pagination fields."""
        mock_http_client.post.return_value = {
            "items": [exemption_certificate_response],
            "limit": 20,
            "nextCursor": "cursor-2",
        }
        functions = Functions(mock_http_client, mock_config)

        page = functions.ListExemptionCertificates(
            ListExemptionCertificatesRequest(
                merchant_id=MERCHANT_ID,
                limit=20,
                cursor="cursor-1",
                ascending=True,
                sort_by="createdDate",
                customer_id="customer-453",
                disabled=False,
            )
        )

        assert isinstance(page, ExemptionCertificateListResponse)
        assert page.next_cursor == "cursor-2"
        assert len(page.items) == 1
        assert mock_http_client.post.call_args[0][0] == "/merchant/cert/list"
        body = mock_http_client.post.call_args[1]["json"]
        assert body["limit"] == 20
        assert body["cursor"] == "cursor-1"
        assert body["ascending"] is True
        assert body["sortBy"] == "createdDate"
        assert body["customerId"] == "customer-453"
        assert body["disabled"] is False

    def test_list_limit_bounds(self):
        """limit must be between 1 and 100."""
        with pytest.raises(ValidationError):
            ListExemptionCertificatesRequest(merchant_id=MERCHANT_ID, limit=0)
        with pytest.raises(ValidationError):
            ListExemptionCertificatesRequest(merchant_id=MERCHANT_ID, limit=101)

    def test_delete(self, mock_http_client, mock_config):
        """DeleteExemptionCertificate returns the raw passthrough body."""
        mock_http_client.post.return_value = {"deleted": True}
        functions = Functions(mock_http_client, mock_config)

        result = functions.DeleteExemptionCertificate(
            DeleteExemptionCertificateRequest(
                merchant_id=MERCHANT_ID, certificate_id="cert-abc-123"
            )
        )

        assert result == {"deleted": True}
        assert mock_http_client.post.call_args[0][0] == "/merchant/cert/delete"

    def test_delete_non_dict_body(self, mock_http_client, mock_config):
        """A non-dict passthrough body is normalized to an empty dict."""
        mock_http_client.post.return_value = None
        functions = Functions(mock_http_client, mock_config)

        result = functions.DeleteExemptionCertificate(
            DeleteExemptionCertificateRequest(
                merchant_id=MERCHANT_ID, certificate_id="cert-abc-123"
            )
        )

        assert result == {}


# =============================================================================
# TIC Data and System
# =============================================================================


class TestTicData:
    """Test cases for GetTicData and GetTicSearchSchema."""

    def test_get_tic_data(self, mock_http_client, mock_config):
        """GetTicData parses the nested tic_list structure."""
        mock_http_client.get.return_value = {
            "tic_list": [
                {
                    "tic": {
                        "id": "20010",
                        "title": "Computers",
                        "label": "Computers and peripherals",
                        "nl_title": "Computers",
                        "nl_label": "Computers and peripherals",
                        "parent": "20000",
                    }
                }
            ]
        }
        functions = Functions(mock_http_client, mock_config)

        data = functions.GetTicData()

        assert isinstance(data, TicDataResponse)
        assert data.tic_list[0].tic.id == "20010"
        assert data.tic_list[0].tic.parent == "20000"
        assert mock_http_client.get.call_args[0][0] == "/data/tic"

    def test_get_tic_data_empty(self, mock_http_client, mock_config):
        """A response with no tic_list yields an empty list."""
        mock_http_client.get.return_value = {}
        functions = Functions(mock_http_client, mock_config)

        assert functions.GetTicData().tic_list == []

    def test_get_tic_search_schema(self, mock_http_client, mock_config):
        """GetTicSearchSchema returns the raw JSON Schema document."""
        schema = {"type": "object", "required": ["query", "results"]}
        mock_http_client.get.return_value = schema
        functions = Functions(mock_http_client, mock_config)

        assert functions.GetTicSearchSchema() == schema
        assert mock_http_client.get.call_args[0][0] == "/schemas/ticsearch"


class TestSystemEndpoints:
    """Test cases for the health, metadata, and account usage functions."""

    def test_health(self, mock_http_client, mock_config):
        """GetHealth parses status and component detail."""
        mock_http_client.get.return_value = {
            "status": "ok",
            "components": {
                "dynamo": "ok",
                "taxdata": "ok",
                "taxdata_count": 42000,
            },
        }
        functions = Functions(mock_http_client, mock_config)

        health = functions.GetHealth()

        assert isinstance(health, HealthResponse)
        assert health.status == "ok"
        assert health.components.taxdata_count == 42000
        assert mock_http_client.get.call_args[0][0] == "/system/health"

    def test_system_metadata(self, mock_http_client, mock_config):
        """GetSystemMetadata parses the build/host fields."""
        mock_http_client.get.return_value = {
            "go_version": "go1.22.3",
            "hostname": "api-7f9c",
        }
        functions = Functions(mock_http_client, mock_config)

        metadata = functions.GetSystemMetadata()

        assert isinstance(metadata, SystemMetadataResponse)
        assert metadata.go_version == "go1.22.3"
        assert mock_http_client.get.call_args[0][0] == "/system/metadata"

    def test_account_usage(self, mock_http_client, mock_config):
        """GetAccountUsage parses the per-pool metrics."""
        mock_http_client.get.return_value = {
            "core_request_count": 100,
            "core_request_limit": 1000,
            "core_usage_percent": 10.0,
            "geo_enabled": True,
            "geo_request_count": 50,
            "geo_request_limit": 500,
            "geo_usage_percent": 10.0,
            "merchant_request_count": 5,
            "merchant_request_limit": 100,
            "merchant_usage_percent": 5.0,
            "is_active": True,
            "message": "Account active",
        }
        functions = Functions(mock_http_client, mock_config)

        usage = functions.GetAccountUsage()

        assert isinstance(usage, AccountMetrics)
        assert usage.geo_enabled is True
        assert usage.merchant_request_count == 5
        assert mock_http_client.get.call_args[0][0] == "/account/metrics"

    def test_account_usage_with_key(self, mock_http_client, mock_config):
        """An explicit key is forwarded as a query parameter."""
        mock_http_client.get.return_value = {
            "core_request_count": 1,
            "core_request_limit": 10,
            "core_usage_percent": 10.0,
            "geo_enabled": False,
            "geo_request_count": 0,
            "geo_request_limit": 0,
            "geo_usage_percent": 0.0,
            "merchant_request_count": 0,
            "merchant_request_limit": 0,
            "merchant_usage_percent": 0.0,
            "is_active": True,
            "message": "ok",
        }
        functions = Functions(mock_http_client, mock_config)

        functions.GetAccountUsage(key="other-key")

        assert mock_http_client.get.call_args[1]["params"] == {"key": "other-key"}

    def test_account_usage_distinct_from_v60(
        self, mock_http_client, mock_config, sample_account_metrics
    ):
        """GetAccountMetrics still targets the v60 path and shape."""
        mock_http_client.get.return_value = sample_account_metrics
        functions = Functions(mock_http_client, mock_config)

        functions.GetAccountMetrics()

        assert mock_http_client.get.call_args[0][0] == "/account/v60/metrics"
