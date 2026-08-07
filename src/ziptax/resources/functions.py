"""API functions for the ZipTax SDK."""

import logging
import warnings
from typing import Any, Dict, List, Optional, Union

from ..config import Config
from ..exceptions import ZipTaxCloudConfigError
from ..models import (
    AccountMetrics,
    CalculateCartRequest,
    CalculateCartResponse,
    CreateExemptionCertificateRequest,
    CreateMerchantRequest,
    CreateOrderFromCartRequest,
    CreateOrderRequest,
    DeleteExemptionCertificateRequest,
    ExemptionCertificateListResponse,
    ExemptionCertificateResponse,
    GetExemptionCertificateRequest,
    HealthResponse,
    ListExemptionCertificatesRequest,
    MerchantCalculateCartRequest,
    MerchantCalculateCartResponse,
    MerchantCreateOrderFromCartRequest,
    MerchantCreateOrderRequest,
    MerchantCreateRefundRequest,
    MerchantGetOrderRequest,
    MerchantMutationResponse,
    MerchantOrderResponse,
    MerchantRefundResponse,
    MerchantResponse,
    MerchantUpdateOrderRequest,
    OrderResponse,
    ProductCodeRecommendationResponse,
    ProductCodeSearchResponse,
    RefundTransactionRequest,
    RefundTransactionResponse,
    SetMerchantCredentialsRequest,
    SystemMetadataResponse,
    TaxCloudCalculateCartResponse,
    TicDataResponse,
    UpdateMerchantRequest,
    UpdateOrderRequest,
    V60AccountMetrics,
    V60PostalCodeResponse,
    V60Response,
)
from ..utils.http import HTTPClient
from ..utils.retry import retry_with_backoff
from ..utils.validation import (
    parse_address_string,
    validate_address,
    validate_address_autocomplete,
    validate_adjustment,
    validate_coordinates,
    validate_country_code,
    validate_format,
    validate_historical_date,
    validate_merchant_id,
    validate_postal_code,
    validate_product_query,
)

logger = logging.getLogger(__name__)

_TAXCLOUD_DIRECT_DEPRECATION = (
    "{name} calls the TaxCloud API directly and is deprecated. The documented "
    "path is the Ziptax merchant layer: use {replacement} with a merchantId "
    "instead. See https://docs.zip.tax/guides/merchant-compliance-solutions/"
    "merchant-management"
)


def _warn_taxcloud_direct(name: str, replacement: str) -> None:
    """Emit a DeprecationWarning for a direct-to-TaxCloud function.

    Args:
        name: Name of the deprecated SDK function
        replacement: Name of the merchant-layer function to use instead
    """
    warnings.warn(
        _TAXCLOUD_DIRECT_DEPRECATION.format(name=name, replacement=replacement),
        DeprecationWarning,
        stacklevel=3,
    )


class Functions:
    """Functions class for ZipTax API endpoints."""

    def __init__(
        self,
        http_client: HTTPClient,
        config: Config,
        taxcloud_http_client: Optional[HTTPClient] = None,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """Initialize Functions.

        Args:
            http_client: HTTP client for making ZipTax requests
            config: Configuration object
            taxcloud_http_client: Optional HTTP client for TaxCloud requests
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.http_client = http_client
        self.taxcloud_http_client = taxcloud_http_client
        self.config = config
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    def GetSalesTaxByAddress(
        self,
        address: str,
        taxability_code: Optional[str] = None,
        country_code: str = "USA",
        historical: Optional[str] = None,
        format: str = "json",
        city: Optional[str] = None,
        state: Optional[str] = None,
        adjustment: Optional[str] = None,
        address_detail_extended: bool = False,
        shipping_extended: bool = False,
        sat_item_total: Optional[float] = None,
    ) -> V60Response:
        """Get sales tax rates by address.

        Args:
            address: Full or partial street address for geocoding
            taxability_code: Product Taxability Information Code (TIC). When
                supplied, the response includes a ``product_detail`` object
                describing the rate rules for that product category. Accepts
                numeric standard TICs (e.g. "20010") or alphanumeric override
                codes (e.g. "CIR00001"). Requires the product rates entitlement
            country_code: Country code (default: "USA"). One of USA, CAN, PRI,
                ASM, GUM, MNP, VIR. CAN requires the Canadian rates entitlement
            historical: Historical date for rates (YYYYMM format, e.g. "202401")
            format: Response format (default: "json")
            city: City name, used with state to narrow the lookup
            state: State name or two-letter abbreviation, used to disambiguate
            adjustment: Sourcing/unincorporated-area handling. One of "auto"
                (default), "origin", or "destination"
            address_detail_extended: When True, ``address_detail.address``
                carries the full geocoding object broken into address parts
            shipping_extended: When True, ``shipping.shipping_extended`` carries
                the detailed state shipping-taxability rule
            sat_item_total: Single-article item total in dollars, for Tennessee
                Single Article Tax on TN address lookups. Note the v6.0 response
                does not return a SAT breakdown object; that detail is only
                available on the postal-code (legacy-shaped) response

        Returns:
            V60Response object with tax rate information

        Raises:
            ZipTaxValidationError: If input parameters are invalid
            ZipTaxAPIError: If the API returns an error
        """
        # Validate inputs
        validate_address(address)
        validate_country_code(country_code)
        if historical:
            validate_historical_date(historical)
        if adjustment is not None:
            validate_adjustment(adjustment)
        validate_format(format)

        # Build query parameters
        params: Dict[str, Any] = {
            "address": address,
            "countryCode": country_code,
            "format": format,
        }

        if taxability_code:
            params["taxabilityCode"] = taxability_code

        if historical:
            params["historical"] = historical

        if city:
            params["city"] = city

        if state:
            params["state"] = state

        if adjustment is not None:
            params["adjustment"] = adjustment

        if address_detail_extended:
            params["addressDetailExtended"] = "true"

        if shipping_extended:
            params["shippingExtended"] = "true"

        # snake_case is correct here: the API query parameter really is
        # sat_item_total, unlike its camelCase siblings. Confirmed against
        # GET /request/v60 in https://docs.zip.tax/openapi/api-reference.json.
        if sat_item_total is not None:
            params["sat_item_total"] = sat_item_total

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/request/v60/", params=params)

        response_data = _make_request()
        return V60Response(**response_data)

    def GetSalesTaxByGeoLocation(
        self,
        lat: str,
        lng: str,
        country_code: str = "USA",
        historical: Optional[str] = None,
        format: str = "json",
        taxability_code: Optional[str] = None,
        adjustment: Optional[str] = None,
        address_detail_extended: bool = False,
        shipping_extended: bool = False,
        sat_item_total: Optional[float] = None,
    ) -> V60Response:
        """Get sales tax rates by geolocation.

        Args:
            lat: Latitude for geolocation
            lng: Longitude for geolocation
            country_code: Country code (default: "USA"). One of USA, CAN, PRI,
                ASM, GUM, MNP, VIR
            historical: Historical date for rates (YYYYMM format, e.g. "202401")
            format: Response format (default: "json")
            taxability_code: Product Taxability Information Code (TIC). When
                supplied, the response includes a ``product_detail`` object
            adjustment: Sourcing/unincorporated-area handling. One of "auto"
                (default), "origin", or "destination"
            address_detail_extended: When True, ``address_detail.address``
                carries the full geocoding object broken into address parts
            shipping_extended: When True, ``shipping.shipping_extended`` carries
                the detailed state shipping-taxability rule
            sat_item_total: Single-article item total in dollars, for Tennessee
                Single Article Tax calculation

        Returns:
            V60Response object with tax rate information

        Raises:
            ZipTaxValidationError: If input parameters are invalid
            ZipTaxAPIError: If the API returns an error
        """
        # Validate inputs
        validate_coordinates(lat, lng)
        validate_country_code(country_code)
        if historical:
            validate_historical_date(historical)
        if adjustment is not None:
            validate_adjustment(adjustment)
        validate_format(format)

        # Build query parameters
        params: Dict[str, Any] = {
            "lat": lat,
            "lng": lng,
            "countryCode": country_code,
            "format": format,
        }

        if historical:
            params["historical"] = historical

        if taxability_code:
            params["taxabilityCode"] = taxability_code

        if adjustment is not None:
            params["adjustment"] = adjustment

        if address_detail_extended:
            params["addressDetailExtended"] = "true"

        if shipping_extended:
            params["shippingExtended"] = "true"

        # snake_case is correct here: the API query parameter really is
        # sat_item_total, unlike its camelCase siblings. Confirmed against
        # GET /request/v60 in https://docs.zip.tax/openapi/api-reference.json.
        if sat_item_total is not None:
            params["sat_item_total"] = sat_item_total

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/request/v60/", params=params)

        response_data = _make_request()
        return V60Response(**response_data)

    def GetAccountMetrics(self, key: Optional[str] = None) -> V60AccountMetrics:
        """Get account metrics in the simplified v6.0 format.

        Calls ``GET /account/v60/metrics``. In v6.0 all keys are geo keys, so
        the counters reflect geo usage. For the per-pool breakdown (core, geo,
        and merchant) use ``GetAccountUsage`` instead.

        Args:
            key: Optional API key parameter

        Returns:
            V60AccountMetrics object with account metrics

        Raises:
            ZipTaxAPIError: If the API returns an error
        """
        # Build query parameters
        params: Dict[str, Any] = {}
        if key:
            params["key"] = key

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/account/v60/metrics", params=params)

        response_data = _make_request()
        return V60AccountMetrics(**response_data)

    def GetRatesByPostalCode(
        self,
        postal_code: str,
        format: str = "json",
        state: Optional[str] = None,
        city: Optional[str] = None,
        county: Optional[str] = None,
        historical: Optional[str] = None,
        sat_item_total: Optional[float] = None,
    ) -> V60PostalCodeResponse:
        """Get sales tax rates by US postal code.

        Postal-code-only lookups are served in the legacy (v5.0-shaped) flat
        response, which can contain one row per jurisdiction overlapping the
        ZIP.

        Args:
            postal_code: US postal code (5-digit format, e.g., "92694")
            format: Response format (default: "json")
            state: State name or two-letter abbreviation, to narrow the lookup
            city: City name, to narrow the lookup
            county: County name, to refine the lookup
            historical: Historical date for rates (YYYYMM format, e.g. "202401")
            sat_item_total: Single-article item total in dollars. When supplied
                on a Tennessee lookup, the response carries a ``sat_tax_detail``
                breakdown

        Returns:
            V60PostalCodeResponse object with tax rate information for all locations
            within the postal code

        Raises:
            ZipTaxValidationError: If input parameters are invalid
            ZipTaxAPIError: If the API returns an error
        """
        # Validate inputs
        validate_postal_code(postal_code)
        if historical:
            validate_historical_date(historical)
        validate_format(format)

        # Build query parameters
        params: Dict[str, Any] = {
            "postalcode": postal_code,
            "format": format,
        }

        if state:
            params["state"] = state

        if city:
            params["city"] = city

        if county:
            params["county"] = county

        if historical:
            params["historical"] = historical

        # snake_case is correct here: the API query parameter really is
        # sat_item_total, unlike its camelCase siblings. Confirmed against
        # GET /request/v60 in https://docs.zip.tax/openapi/api-reference.json.
        if sat_item_total is not None:
            params["sat_item_total"] = sat_item_total

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/request/v60/", params=params)

        response_data = _make_request()
        return V60PostalCodeResponse(**response_data)

    # =========================================================================
    # Product Code (TIC) Search
    # =========================================================================

    def SearchProductCodes(
        self,
        query: str,
    ) -> ProductCodeSearchResponse:
        """Search for product codes (TICs) by natural language description.

        Returns all matching Taxability Information Codes ranked and scored
        by relevance. Use the returned ``tic_id`` as the ``taxability_code``
        parameter in rate requests or cart line items. For v60 rate requests
        (e.g., ``GetSalesTaxByAddress``), convert ``tic_id`` to ``str`` since
        ``taxability_code`` is a string parameter. For cart line items,
        ``tic_id`` can be used directly as an integer.

        Args:
            query: Natural language product description
                (e.g., "baked goods sold in plastic packaging")

        Returns:
            ProductCodeSearchResponse with ranked search results

        Raises:
            ZipTaxValidationError: If query is empty or invalid
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> response = client.request.SearchProductCodes(
            ...     "baked goods sold in plastic packaging"
            ... )
            >>> for result in response.results:
            ...     print(f"{result.tic_id}: {result.label} (score={result.score})")
        """
        # Validate inputs
        validate_product_query(query)

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.post(
                "/search/tic",
                json={"query": query},
            )

        response_data = _make_request()
        return ProductCodeSearchResponse(**response_data)

    def RecommendProductCode(
        self,
        query: str,
    ) -> ProductCodeRecommendationResponse:
        """Get an AI-powered product code (TIC) recommendation.

        Returns a single best-match TIC code with higher accuracy than
        the standard search. Has slightly higher latency than
        SearchProductCodes due to the AI processing step.

        Use the returned ``tic_id`` as the ``taxability_code`` parameter in
        rate requests or cart line items. For v60 rate requests (e.g.,
        ``GetSalesTaxByAddress``), convert ``tic_id`` to ``str`` since
        ``taxability_code`` is a string parameter. For cart line items,
        ``tic_id`` can be used directly as an integer.

        Args:
            query: Natural language product description
                (e.g., "baked goods sold in plastic packaging")

        Returns:
            ProductCodeRecommendationResponse with AI-powered recommendation

        Raises:
            ZipTaxValidationError: If query is empty or invalid
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> response = client.request.RecommendProductCode(
            ...     "baked goods sold in plastic packaging"
            ... )
            >>> prediction = response.predictions[0]
            >>> print(f"Recommended TIC: {prediction.tic_id} ({prediction.label})")
        """
        # Validate inputs
        validate_product_query(query)

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.post(
                "/search/tic/recommend",
                json={"query": query},
            )

        response_data = _make_request()
        return ProductCodeRecommendationResponse(**response_data)

    # =========================================================================
    # Cart Tax Calculation (Dual API Routing)
    # =========================================================================

    def CalculateCart(
        self,
        request: CalculateCartRequest,
    ) -> Union[CalculateCartResponse, TaxCloudCalculateCartResponse]:
        """Calculate sales tax for a shopping cart with multiple line items.

        Routes to TaxCloud API when TaxCloud credentials are configured,
        otherwise uses the ZipTax API. The input contract (CalculateCartRequest)
        is the same regardless of which backend is used. The response type
        differs based on the backend.

        .. note::
            This uses the account-level ``POST /calculate/cart`` endpoint, which
            still runs but is no longer part of the published v6.0 API surface.
            For platform integrations serving multiple merchants, prefer
            :meth:`MerchantCalculateCart`, which takes a ``merchant_id`` and
            serves both self-managed and TaxCloud-connected merchants.

        Args:
            request: CalculateCartRequest object with cart details including
                customer ID, addresses, currency, and line items

        Returns:
            CalculateCartResponse when using ZipTax API, or
            TaxCloudCalculateCartResponse when using TaxCloud API

        Raises:
            ZipTaxAPIError: If the API returns an error
            ZipTaxValidationError: If address parsing fails (TaxCloud route)

        Example:
            >>> from ziptax.models import (
            ...     CalculateCartRequest, CartItem, CartAddress,
            ...     CartCurrency, CartLineItem
            ... )
            >>> request = CalculateCartRequest(
            ...     items=[
            ...         CartItem(
            ...             customer_id="customer-453",
            ...             currency=CartCurrency(currency_code="USD"),
            ...             destination=CartAddress(
            ...                 address="200 Spectrum Center Dr, Irvine, CA 92618"
            ...             ),
            ...             origin=CartAddress(
            ...                 address="323 Washington Ave N, Minneapolis, MN 55401"
            ...             ),
            ...             line_items=[
            ...                 CartLineItem(
            ...                     item_id="item-1",
            ...                     price=10.75,
            ...                     quantity=1.5,
            ...                 )
            ...             ],
            ...         )
            ...     ]
            ... )
            >>> result = client.request.CalculateCart(request)
        """
        # Route to TaxCloud if configured
        if self.config.has_taxcloud_config and self.taxcloud_http_client is not None:
            return self._calculate_cart_taxcloud(request)

        return self._calculate_cart_ziptax(request)

    def _calculate_cart_ziptax(
        self,
        request: CalculateCartRequest,
    ) -> CalculateCartResponse:
        """Send cart calculation request to ZipTax API.

        Args:
            request: CalculateCartRequest object

        Returns:
            CalculateCartResponse with per-item tax calculations
        """

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.post(
                "/calculate/cart",
                json=request.model_dump(by_alias=True, exclude_none=True),
            )

        response_data = _make_request()
        return CalculateCartResponse(**response_data)

    def _calculate_cart_taxcloud(
        self,
        request: CalculateCartRequest,
    ) -> TaxCloudCalculateCartResponse:
        """Transform and send cart calculation request to TaxCloud API.

        Transforms the CalculateCartRequest into TaxCloud's expected format:
        - Parses single-string addresses into structured components
        - Maps taxabilityCode to tic (defaults to 0)
        - Adds index to each line item (0-based)

        Args:
            request: CalculateCartRequest object

        Returns:
            TaxCloudCalculateCartResponse with TaxCloud-style results

        Raises:
            ZipTaxValidationError: If address parsing fails
        """
        assert self.taxcloud_http_client is not None

        # Transform request to TaxCloud format
        taxcloud_body = self._transform_cart_for_taxcloud(request)

        # Build path with connection ID
        path = f"/tax/connections/{self.config.taxcloud_connection_id}/carts"

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            assert self.taxcloud_http_client is not None
            return self.taxcloud_http_client.post(
                path,
                json=taxcloud_body,
            )

        response_data = _make_request()
        return TaxCloudCalculateCartResponse(**response_data)

    @staticmethod
    def _transform_cart_for_taxcloud(
        request: CalculateCartRequest,
    ) -> Dict[str, Any]:
        """Transform a CalculateCartRequest into TaxCloud's request format.

        Args:
            request: CalculateCartRequest with ZipTax-style addresses

        Returns:
            Dictionary matching TaxCloud's expected request body schema

        Raises:
            ZipTaxValidationError: If address string cannot be parsed
        """
        items = []
        for cart_item in request.items:
            # Parse addresses from single strings to structured components
            destination = parse_address_string(cart_item.destination.address)
            origin = parse_address_string(cart_item.origin.address)

            # Transform line items: add index, map taxabilityCode -> tic
            line_items = []
            for idx, line_item in enumerate(cart_item.line_items):
                tc_line_item: Dict[str, Any] = {
                    "index": idx,
                    "itemId": line_item.item_id,
                    "price": line_item.price,
                    "quantity": line_item.quantity,
                    "tic": (
                        line_item.taxability_code
                        if line_item.taxability_code is not None
                        else 0
                    ),
                }
                line_items.append(tc_line_item)

            items.append(
                {
                    "customerId": cart_item.customer_id,
                    "currency": {
                        "currencyCode": cart_item.currency.currency_code,
                    },
                    "destination": destination,
                    "origin": origin,
                    "lineItems": line_items,
                }
            )

        return {"items": items}

    # =========================================================================
    # TaxCloud API - Order Management Functions
    # =========================================================================

    def _check_taxcloud_config(self) -> None:
        """Check if TaxCloud credentials are configured.

        Raises:
            ZipTaxCloudConfigError: If TaxCloud credentials are not configured
        """
        if not self.config.has_taxcloud_config or self.taxcloud_http_client is None:
            raise ZipTaxCloudConfigError(
                "TaxCloud credentials not configured. Please provide "
                "taxcloud_connection_id and taxcloud_api_key when creating the client."
            )

    def CreateOrder(
        self,
        request: CreateOrderRequest,
        address_autocomplete: str = "none",
    ) -> OrderResponse:
        """Create an order in TaxCloud.

        .. deprecated::
            This calls the TaxCloud API directly, which is no longer the
            documented integration path. Use :meth:`MerchantCreateOrder` with a
            ``merchant_id`` instead. Emits a ``DeprecationWarning``.

        Args:
            request: CreateOrderRequest object with order details
            address_autocomplete: Address autocomplete option (default: "none")
                Options: "none", "origin", "destination", "all"

        Returns:
            OrderResponse object with created order details

        Raises:
            ZipTaxValidationError: If address_autocomplete value is invalid
            ZipTaxCloudConfigError: If TaxCloud credentials not configured
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> from ziptax.models import (
            ...     CreateOrderRequest, TaxCloudAddress, CartItemWithTax,
            ...     Tax, Currency
            ... )
            >>> request = CreateOrderRequest(
            ...     order_id="my-order-1",
            ...     customer_id="customer-453",
            ...     transaction_date="2024-01-15T09:30:00Z",
            ...     completed_date="2024-01-15T09:30:00Z",
            ...     origin=TaxCloudAddress(
            ...         line1="323 Washington Ave N",
            ...         city="Minneapolis",
            ...         state="MN",
            ...         zip="55401-2427"
            ...     ),
            ...     destination=TaxCloudAddress(
            ...         line1="323 Washington Ave N",
            ...         city="Minneapolis",
            ...         state="MN",
            ...         zip="55401-2427"
            ...     ),
            ...     line_items=[
            ...         CartItemWithTax(
            ...             index=0,
            ...             item_id="item-1",
            ...             price=10.8,
            ...             quantity=1.5,
            ...             tax=Tax(amount=1.31, rate=0.0813)
            ...         )
            ...     ],
            ...     currency=Currency(currency_code="USD")
            ... )
            >>> order = client.request.CreateOrder(request)
        """
        self._check_taxcloud_config()
        _warn_taxcloud_direct("CreateOrder", "MerchantCreateOrder")

        # Validate inputs
        validate_address_autocomplete(address_autocomplete)

        # Build query parameters
        params: Dict[str, Any] = {}
        if address_autocomplete != "none":
            params["addressAutocomplete"] = address_autocomplete

        # Build path with connection ID
        path = f"/tax/connections/{self.config.taxcloud_connection_id}/orders"

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            assert self.taxcloud_http_client is not None
            return self.taxcloud_http_client.post(
                path,
                json=request.model_dump(by_alias=True, exclude_none=True),
                params=params,
            )

        response_data = _make_request()
        return OrderResponse(**response_data)

    def GetOrder(self, order_id: str) -> OrderResponse:
        """Retrieve an order from TaxCloud by ID.

        .. deprecated::
            This calls the TaxCloud API directly, which is no longer the
            documented integration path. Use :meth:`MerchantGetOrder` with a
            ``merchant_id`` instead. Emits a ``DeprecationWarning``.

        Args:
            order_id: The ID of the order to retrieve

        Returns:
            OrderResponse object with order details

        Raises:
            ZipTaxCloudConfigError: If TaxCloud credentials not configured
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> order = client.request.GetOrder("my-order-1")
        """
        self._check_taxcloud_config()
        _warn_taxcloud_direct("GetOrder", "MerchantGetOrder")

        # Build path with connection ID and order ID
        path = (
            f"/tax/connections/{self.config.taxcloud_connection_id}/orders/{order_id}"
        )

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            assert self.taxcloud_http_client is not None
            return self.taxcloud_http_client.get(path)

        response_data = _make_request()
        return OrderResponse(**response_data)

    def UpdateOrder(
        self,
        order_id: str,
        request: UpdateOrderRequest,
    ) -> OrderResponse:
        """Update an existing order's completedDate in TaxCloud.

        .. deprecated::
            This calls the TaxCloud API directly, which is no longer the
            documented integration path. Use :meth:`MerchantUpdateOrder` with a
            ``merchant_id`` instead. Emits a ``DeprecationWarning``.

        Args:
            order_id: The ID of the order to update
            request: UpdateOrderRequest object with updated completedDate

        Returns:
            OrderResponse object with updated order details

        Raises:
            ZipTaxCloudConfigError: If TaxCloud credentials not configured
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> from ziptax.models import UpdateOrderRequest
            >>> request = UpdateOrderRequest(
            ...     completed_date="2024-01-16T10:00:00Z"
            ... )
            >>> order = client.request.UpdateOrder("my-order-1", request)
        """
        self._check_taxcloud_config()
        _warn_taxcloud_direct("UpdateOrder", "MerchantUpdateOrder")

        # Build path with connection ID and order ID
        path = (
            f"/tax/connections/{self.config.taxcloud_connection_id}/orders/{order_id}"
        )

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            assert self.taxcloud_http_client is not None
            return self.taxcloud_http_client.patch(
                path, json=request.model_dump(by_alias=True, exclude_none=True)
            )

        response_data = _make_request()
        return OrderResponse(**response_data)

    def RefundOrder(
        self,
        order_id: str,
        request: Optional[RefundTransactionRequest] = None,
    ) -> List[RefundTransactionResponse]:
        """Create a refund against an order in TaxCloud.

        .. deprecated::
            This calls the TaxCloud API directly, which is no longer the
            documented integration path. Use :meth:`MerchantCreateRefund` with a
            ``merchant_id`` instead. Emits a ``DeprecationWarning``.

        An order can only be refunded once, regardless of whether the order is
        partially or fully refunded.

        Args:
            order_id: The ID of the order to refund
            request: Optional RefundTransactionRequest with items to refund.
                If None or items is empty, entire order will be refunded.

        Returns:
            List of RefundTransactionResponse objects

        Raises:
            ZipTaxCloudConfigError: If TaxCloud credentials not configured
            ZipTaxAPIError: If the API returns an error

        Example:
            Full refund:
            >>> refunds = client.request.RefundOrder("my-order-1")

            Partial refund:
            >>> from ziptax.models import (
            ...     RefundTransactionRequest, CartItemRefundWithTaxRequest
            ... )
            >>> request = RefundTransactionRequest(
            ...     items=[
            ...         CartItemRefundWithTaxRequest(
            ...             item_id="item-1",
            ...             quantity=1.0
            ...         )
            ...     ]
            ... )
            >>> refunds = client.request.RefundOrder("my-order-1", request)
        """
        self._check_taxcloud_config()
        _warn_taxcloud_direct("RefundOrder", "MerchantCreateRefund")

        # Build path with connection ID and order ID
        conn_id = self.config.taxcloud_connection_id
        path = f"/tax/connections/{conn_id}/orders/refunds/{order_id}"

        # Prepare request body
        request_body = {}
        if request:
            request_body = request.model_dump(by_alias=True, exclude_none=True)

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> List[Dict[str, Any]]:
            assert self.taxcloud_http_client is not None
            return self.taxcloud_http_client.post(path, json=request_body)

        response_data = _make_request()

        # API may return a single dict or a list of dicts
        if isinstance(response_data, dict):
            response_data = [response_data]

        return [RefundTransactionResponse(**item) for item in response_data]

    def CreateOrderFromCart(
        self,
        request: CreateOrderFromCartRequest,
    ) -> OrderResponse:
        """Create an order from a previously calculated cart in TaxCloud.

        .. deprecated::
            This calls the TaxCloud API directly, which is no longer the
            documented integration path. Use :meth:`MerchantCreateOrderFromCart` with a
            ``merchant_id`` instead. Emits a ``DeprecationWarning``.

        Converts an existing cart (created via CalculateCart with TaxCloud
        credentials) into a finalized order for tax filing. The user must
        have previously called CalculateCart with TaxCloud credentials and
        stored the returned cartId from that response.

        TaxCloud automatically commits the order at the time of creation,
        finalizing it for tax filing. To set a completed date on the order,
        use UpdateOrder after creation.

        Args:
            request: CreateOrderFromCartRequest object with cart_id and order_id

        Returns:
            OrderResponse object with created order details

        Raises:
            ZipTaxCloudConfigError: If TaxCloud credentials not configured
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> from ziptax.models import CreateOrderFromCartRequest
            >>> request = CreateOrderFromCartRequest(
            ...     cart_id="ce4a1234-5678-90ab-cdef-1234567890ab",
            ...     order_id="my-order-1",
            ... )
            >>> order = client.request.CreateOrderFromCart(request)
        """
        self._check_taxcloud_config()
        _warn_taxcloud_direct("CreateOrderFromCart", "MerchantCreateOrderFromCart")

        # Build path with connection ID
        conn_id = self.config.taxcloud_connection_id
        path = f"/tax/connections/{conn_id}/carts/orders"

        # Make request with retry logic
        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            assert self.taxcloud_http_client is not None
            return self.taxcloud_http_client.post(
                path,
                json=request.model_dump(by_alias=True, exclude_none=True),
            )

        response_data = _make_request()
        return OrderResponse(**response_data)

    # =========================================================================
    # Merchant Management
    # =========================================================================

    def _merchant_post(self, path: str, body: Dict[str, Any]) -> Any:
        """POST to a merchant endpoint with retry logic.

        Args:
            path: Merchant endpoint path
            body: JSON request body

        Returns:
            Decoded response body
        """

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Any:
            return self.http_client.post(path, json=body)

        return _make_request()

    def CreateMerchant(
        self,
        request: CreateMerchantRequest,
    ) -> MerchantMutationResponse:
        """Create a merchant under the authenticated account.

        ``merchant_type`` selects the compliance model. ``"self-managed"``
        creates a merchant that is active immediately with no TaxCloud invite.
        ``"taxcloud"`` (the default) starts the TaxCloud invite process and
        requires an Enterprise plan.

        Args:
            request: CreateMerchantRequest with the merchant's details

        Returns:
            MerchantMutationResponse carrying the new merchant_id

        Raises:
            ZipTaxValidationError: If input parameters are invalid
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> from ziptax.models import CreateMerchantRequest, MerchantType
            >>> merchant = client.request.CreateMerchant(
            ...     CreateMerchantRequest(
            ...         merchant_name="Acme Supply Co",
            ...         contact_email="ops@acme.example",
            ...         merchant_type=MerchantType.SELF_MANAGED,
            ...     )
            ... )
            >>> print(merchant.merchant_id)
        """
        response_data = self._merchant_post(
            "/merchant/create",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantMutationResponse(**response_data)

    def UpdateMerchant(
        self,
        request: UpdateMerchantRequest,
    ) -> MerchantMutationResponse:
        """Update an existing merchant.

        The caller must own the merchant. Cross-account modification and
        soft-deleted merchants return 403.

        Args:
            request: UpdateMerchantRequest with merchant_id and update fields

        Returns:
            MerchantMutationResponse describing the result

        Raises:
            ZipTaxValidationError: If input parameters are invalid
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> from ziptax.models import (
            ...     UpdateMerchantRequest, MerchantUpdateFields
            ... )
            >>> result = client.request.UpdateMerchant(
            ...     UpdateMerchantRequest(
            ...         merchant_id="9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13",
            ...         update=MerchantUpdateFields(
            ...             merchant_name="Acme Supply Company"
            ...         ),
            ...     )
            ... )
        """
        response_data = self._merchant_post(
            "/merchant/update",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantMutationResponse(**response_data)

    def DeleteMerchant(self, merchant_id: str) -> MerchantMutationResponse:
        """Soft-delete a merchant.

        Args:
            merchant_id: UUID of the merchant to delete

        Returns:
            MerchantMutationResponse describing the result

        Raises:
            ZipTaxValidationError: If merchant_id is empty
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> result = client.request.DeleteMerchant(
            ...     "9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13"
            ... )
        """
        validate_merchant_id(merchant_id)

        response_data = self._merchant_post(
            "/merchant/delete", {"merchantId": merchant_id}
        )
        return MerchantMutationResponse(**response_data)

    def GetMerchant(self, merchant_id: str) -> MerchantResponse:
        """Retrieve a single merchant by UUID.

        Soft-deleted merchants are treated as non-existent and return 404.

        Args:
            merchant_id: UUID of the merchant to retrieve

        Returns:
            MerchantResponse with the merchant's details and TaxCloud status

        Raises:
            ZipTaxValidationError: If merchant_id is empty
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> merchant = client.request.GetMerchant(
            ...     "9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13"
            ... )
            >>> print(merchant.status)
        """
        validate_merchant_id(merchant_id)

        response_data = self._merchant_post(
            "/merchant/get", {"merchantId": merchant_id}
        )
        return MerchantResponse(**response_data)

    def ListMerchants(self) -> List[MerchantResponse]:
        """List every active merchant owned by the calling account.

        Soft-deleted merchants are excluded.

        Returns:
            List of MerchantResponse objects

        Raises:
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> for merchant in client.request.ListMerchants():
            ...     print(merchant.merchant_id, merchant.merchant_name)
        """

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Any:
            return self.http_client.get("/merchant/list")

        response_data = _make_request()

        # The API returns a bare array; tolerate an empty/null body.
        if not response_data:
            return []

        return [MerchantResponse(**item) for item in response_data]

    def SetMerchantCredentials(
        self,
        request: SetMerchantCredentialsRequest,
    ) -> MerchantMutationResponse:
        """Set or update a merchant's TaxCloud credentials.

        Use this to connect a merchant who already has a TaxCloud account. To
        invite a merchant who does not, set ``send_taxcloud_invite`` on
        ``CreateMerchant`` instead. Credentials are encrypted at rest by the
        API. On success an asynchronous webhook notification is sent to the
        configured endpoint.

        Args:
            request: SetMerchantCredentialsRequest with merchant_id,
                connection_id, and api_key

        Returns:
            MerchantMutationResponse describing the result

        Raises:
            ZipTaxValidationError: If input parameters are invalid
            ZipTaxAPIError: If the API returns an error
        """
        response_data = self._merchant_post(
            "/merchant/credentials/set",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantMutationResponse(**response_data)

    def DeleteMerchantCredentials(self, merchant_id: str) -> MerchantMutationResponse:
        """Delete a merchant's stored TaxCloud credentials.

        Args:
            merchant_id: UUID of the merchant whose credentials are deleted

        Returns:
            MerchantMutationResponse describing the result

        Raises:
            ZipTaxValidationError: If merchant_id is empty
            ZipTaxAPIError: If the API returns an error
        """
        validate_merchant_id(merchant_id)

        response_data = self._merchant_post(
            "/merchant/credentials/delete", {"merchantId": merchant_id}
        )
        return MerchantMutationResponse(**response_data)

    # =========================================================================
    # Merchant Transactions
    # =========================================================================

    def MerchantCalculateCart(
        self,
        request: MerchantCalculateCartRequest,
    ) -> MerchantCalculateCartResponse:
        """Calculate sales tax per line item for one or more merchant carts.

        The request body is the same for every merchant; Ziptax routes on the
        merchant's compliance model. TaxCloud-connected merchants have the cart
        forwarded to TaxCloud and can convert the result into an order with
        ``MerchantCreateOrderFromCart``. Self-managed merchants are calculated
        in-process by the Ziptax rate engine; nothing is persisted,
        ``connection_id`` is omitted, and discounts are not supported.

        This is the only transaction endpoint available to self-managed
        merchants.

        Args:
            request: MerchantCalculateCartRequest with merchant_id and carts

        Returns:
            MerchantCalculateCartResponse with per-line-item tax

        Raises:
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> from ziptax.models import (
            ...     MerchantCalculateCartRequest, MerchantCart,
            ...     MerchantCartLineItem, MerchantAddress, MerchantCurrency,
            ... )
            >>> request = MerchantCalculateCartRequest(
            ...     merchant_id="9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13",
            ...     items=[
            ...         MerchantCart(
            ...             cart_id="my-cart-1",
            ...             customer_id="customer-453",
            ...             currency=MerchantCurrency(currency_code="USD"),
            ...             origin=MerchantAddress(
            ...                 line1="1600 Amphitheatre Pkwy",
            ...                 city="Mountain View", state="CA", zip="94043",
            ...             ),
            ...             destination=MerchantAddress(
            ...                 line1="350 5th Ave",
            ...                 city="New York", state="NY", zip="10118",
            ...             ),
            ...             line_items=[
            ...                 MerchantCartLineItem(
            ...                     index=0, item_id="sku-1",
            ...                     price=10.75, quantity=1.5, tic=0,
            ...                 )
            ...             ],
            ...         )
            ...     ],
            ... )
            >>> result = client.request.MerchantCalculateCart(request)
            >>> print(result.items[0].line_items[0].tax.amount)
        """
        response_data = self._merchant_post(
            "/merchant/cart/calculate",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantCalculateCartResponse(**response_data)

    def MerchantCreateOrder(
        self,
        request: MerchantCreateOrderRequest,
    ) -> MerchantOrderResponse:
        """Record a merchant order directly.

        Requires a TaxCloud-connected merchant with credentials on file. Returns
        403 for a self-managed merchant, whose only available transaction
        endpoint is ``MerchantCalculateCart``.

        Args:
            request: MerchantCreateOrderRequest with the order details

        Returns:
            MerchantOrderResponse with the recorded order

        Raises:
            ZipTaxAPIError: If the API returns an error
        """
        response_data = self._merchant_post(
            "/merchant/order/create",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantOrderResponse(**response_data)

    def MerchantCreateOrderFromCart(
        self,
        request: MerchantCreateOrderFromCartRequest,
    ) -> MerchantOrderResponse:
        """Capture a previously calculated cart as an order.

        Requires a TaxCloud-connected merchant. Self-managed cart calculations
        are not persisted and cannot be converted into orders.

        Args:
            request: MerchantCreateOrderFromCartRequest with merchant_id,
                cart_id, and order_id

        Returns:
            MerchantOrderResponse with the created order

        Raises:
            ZipTaxAPIError: If the API returns an error
        """
        response_data = self._merchant_post(
            "/merchant/order/create-from-cart",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantOrderResponse(**response_data)

    def MerchantGetOrder(
        self,
        request: MerchantGetOrderRequest,
    ) -> MerchantOrderResponse:
        """Retrieve a merchant order.

        Args:
            request: MerchantGetOrderRequest with merchant_id, order_id, and an
                optional ``expand="refunds"``

        Returns:
            MerchantOrderResponse with the order details

        Raises:
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> from ziptax.models import MerchantGetOrderRequest
            >>> order = client.request.MerchantGetOrder(
            ...     MerchantGetOrderRequest(
            ...         merchant_id="9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13",
            ...         order_id="my-order-1",
            ...         expand="refunds",
            ...     )
            ... )
        """
        response_data = self._merchant_post(
            "/merchant/order/get",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantOrderResponse(**response_data)

    def MerchantUpdateOrder(
        self,
        request: MerchantUpdateOrderRequest,
    ) -> MerchantOrderResponse:
        """Update a merchant order's completed date.

        Args:
            request: MerchantUpdateOrderRequest with merchant_id, order_id, and
                the new completed_date

        Returns:
            MerchantOrderResponse with the updated order

        Raises:
            ZipTaxAPIError: If the API returns an error
        """
        response_data = self._merchant_post(
            "/merchant/order/update",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantOrderResponse(**response_data)

    def MerchantCreateRefund(
        self,
        request: MerchantCreateRefundRequest,
    ) -> MerchantRefundResponse:
        """Refund a merchant order, in full or in part.

        Omit ``items`` to refund the entire order.

        Args:
            request: MerchantCreateRefundRequest with merchant_id, order_id, and
                optional items to refund

        Returns:
            MerchantRefundResponse with the recorded refund

        Raises:
            ZipTaxAPIError: If the API returns an error

        Example:
            Full refund:
            >>> from ziptax.models import MerchantCreateRefundRequest
            >>> refund = client.request.MerchantCreateRefund(
            ...     MerchantCreateRefundRequest(
            ...         merchant_id="9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13",
            ...         order_id="my-order-1",
            ...     )
            ... )

            Partial refund:
            >>> from ziptax.models import MerchantRefundItem
            >>> refund = client.request.MerchantCreateRefund(
            ...     MerchantCreateRefundRequest(
            ...         merchant_id="9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13",
            ...         order_id="my-order-1",
            ...         items=[MerchantRefundItem(item_id="sku-1", quantity=1.0)],
            ...     )
            ... )
        """
        response_data = self._merchant_post(
            "/merchant/refund/create",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return MerchantRefundResponse(**response_data)

    # =========================================================================
    # Exemption Certificates
    # =========================================================================

    def CreateExemptionCertificate(
        self,
        request: CreateExemptionCertificateRequest,
    ) -> ExemptionCertificateResponse:
        """Create an exemption certificate for a customer.

        Requires a TaxCloud-connected merchant. Carts and orders submitted with
        the same ``customer_id`` can then reference the returned
        ``certificate_id`` as ``exemption_id``.

        Args:
            request: CreateExemptionCertificateRequest with the certificate
                details

        Returns:
            ExemptionCertificateResponse with the stored certificate

        Raises:
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> from ziptax.models import (
            ...     CreateExemptionCertificateRequest, ExemptState,
            ...     ExemptionCertificateReason,
            ...     ExemptionCertificateBusinessType, MerchantAddress,
            ... )
            >>> cert = client.request.CreateExemptionCertificate(
            ...     CreateExemptionCertificateRequest(
            ...         merchant_id="9f4c1e2a-7b3d-4c5e-8a91-2f6b0d4e7c13",
            ...         customer_id="customer-453",
            ...         customer_name="Acme Resale LLC",
            ...         customer_business_type=(
            ...             ExemptionCertificateBusinessType.RETAIL_TRADE
            ...         ),
            ...         reason=ExemptionCertificateReason.RESALE,
            ...         reason_description="Resale",
            ...         address=MerchantAddress(
            ...             line1="350 5th Ave", city="New York",
            ...             state="NY", zip="10118",
            ...         ),
            ...         states=[ExemptState(abbreviation="NY")],
            ...     )
            ... )
        """
        response_data = self._merchant_post(
            "/merchant/cert/create",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return ExemptionCertificateResponse(**response_data)

    def GetExemptionCertificate(
        self,
        request: GetExemptionCertificateRequest,
    ) -> ExemptionCertificateResponse:
        """Retrieve an exemption certificate by ID.

        Args:
            request: GetExemptionCertificateRequest with merchant_id and
                certificate_id

        Returns:
            ExemptionCertificateResponse with the certificate

        Raises:
            ZipTaxAPIError: If the API returns an error
        """
        response_data = self._merchant_post(
            "/merchant/cert/get",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return ExemptionCertificateResponse(**response_data)

    def ListExemptionCertificates(
        self,
        request: ListExemptionCertificatesRequest,
    ) -> ExemptionCertificateListResponse:
        """List a merchant's exemption certificates.

        Results are paginated. Pass the ``next_cursor`` from a response as
        ``cursor`` on the following call to fetch the next page.

        Args:
            request: ListExemptionCertificatesRequest with merchant_id and
                optional filter and pagination fields

        Returns:
            ExemptionCertificateListResponse with a page of certificates

        Raises:
            ZipTaxAPIError: If the API returns an error
        """
        response_data = self._merchant_post(
            "/merchant/cert/list",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return ExemptionCertificateListResponse(**response_data)

    def DeleteExemptionCertificate(
        self,
        request: DeleteExemptionCertificateRequest,
    ) -> Dict[str, Any]:
        """Delete an exemption certificate.

        Args:
            request: DeleteExemptionCertificateRequest with merchant_id and
                certificate_id

        Returns:
            The raw response body from TaxCloud, which is unspecified

        Raises:
            ZipTaxAPIError: If the API returns an error
        """
        response_data = self._merchant_post(
            "/merchant/cert/delete",
            request.model_dump(by_alias=True, exclude_none=True),
        )
        return response_data if isinstance(response_data, dict) else {}

    # =========================================================================
    # TIC Data and System
    # =========================================================================

    def GetTicData(self) -> TicDataResponse:
        """Retrieve the full Taxability Information Code (TIC) list.

        Returns every TIC available to the account, including the hierarchy
        (each entry carries its ``parent``).

        Returns:
            TicDataResponse with the full TIC list

        Raises:
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> data = client.request.GetTicData()
            >>> for entry in data.tic_list[:5]:
            ...     print(entry.tic.id, entry.tic.title)
        """

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/data/tic")

        response_data = _make_request()
        return TicDataResponse(**response_data)

    def GetTicSearchSchema(self) -> Dict[str, Any]:
        """Retrieve the JSON Schema describing the TIC search response.

        This endpoint is public and requires no authentication.

        Returns:
            The JSON Schema document as a dictionary

        Raises:
            ZipTaxAPIError: If the API returns an error
        """

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/schemas/ticsearch")

        return _make_request()

    def GetAccountUsage(self, key: Optional[str] = None) -> AccountMetrics:
        """Get account usage across the core, geo, and merchant request pools.

        Calls ``GET /account/metrics``, which breaks usage out per pool and
        reports the ``geo_enabled`` entitlement. For the simplified v6.0
        counters, use ``GetAccountMetrics`` instead.

        Args:
            key: Optional API key parameter. Defaults to the client's key

        Returns:
            AccountMetrics with per-pool counts, limits, and usage percentages

        Raises:
            ZipTaxAPIError: If the API returns an error

        Example:
            >>> usage = client.request.GetAccountUsage()
            >>> print(usage.core_usage_percent, usage.merchant_request_count)
        """
        params: Dict[str, Any] = {}
        if key:
            params["key"] = key

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/account/metrics", params=params)

        response_data = _make_request()
        return AccountMetrics(**response_data)

    def GetHealth(self) -> HealthResponse:
        """Check API availability and component health.

        Returns:
            HealthResponse with overall status and per-component detail

        Raises:
            ZipTaxAPIError: If the API returns an error
        """

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/system/health")

        response_data = _make_request()
        return HealthResponse(**response_data)

    def GetSystemMetadata(self) -> SystemMetadataResponse:
        """Retrieve build and host information for the serving instance.

        Returns:
            SystemMetadataResponse with the Go version and hostname

        Raises:
            ZipTaxAPIError: If the API returns an error
        """

        @retry_with_backoff(
            max_retries=self.max_retries,
            base_delay=self.retry_delay,
        )
        def _make_request() -> Dict[str, Any]:
            return self.http_client.get("/system/metadata")

        response_data = _make_request()
        return SystemMetadataResponse(**response_data)
