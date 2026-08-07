"""Response models for the ZipTax API."""

from enum import Enum
from typing import List, Literal, Optional

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class JurisdictionType(str, Enum):
    """Jurisdiction type enumeration."""

    US_STATE_SALES_TAX = "US_STATE_SALES_TAX"
    US_STATE_USE_TAX = "US_STATE_USE_TAX"
    US_COUNTY_SALES_TAX = "US_COUNTY_SALES_TAX"
    US_COUNTY_USE_TAX = "US_COUNTY_USE_TAX"
    US_CITY_SALES_TAX = "US_CITY_SALES_TAX"
    US_CITY_USE_TAX = "US_CITY_USE_TAX"
    US_DISTRICT_SALES_TAX = "US_DISTRICT_SALES_TAX"
    US_DISTRICT_USE_TAX = "US_DISTRICT_USE_TAX"


class JurisdictionName(str, Enum):
    """Jurisdiction name enumeration."""

    US_STATE = "US_STATE"
    US_COUNTY = "US_COUNTY"
    US_CITY = "US_CITY"
    US_DISTRICT = "US_DISTRICT"


class TaxType(str, Enum):
    """Tax type enumeration."""

    SALES_TAX = "SALES_TAX"
    USE_TAX = "USE_TAX"


class V60ResponseInfo(BaseModel):
    """Response information nested in metadata."""

    model_config = ConfigDict(populate_by_name=True)

    code: int = Field(..., description="Response code (100=success)")
    name: str = Field(..., description="Response code name")
    message: str = Field(..., description="Response message")
    definition: str = Field(..., description="Schema definition URL")


class V60Metadata(BaseModel):
    """Metadata for v6.0 response."""

    model_config = ConfigDict(populate_by_name=True)

    version: str = Field(..., description="API version")
    response: V60ResponseInfo = Field(..., description="Response information")


class V60BaseRate(BaseModel):
    """Base tax rate for a specific jurisdiction."""

    model_config = ConfigDict(populate_by_name=True, use_enum_values=True)

    rate: float = Field(..., description="Tax rate")
    rate_id: Optional[str] = Field(
        None, alias="rateId", description="Rate identifier from tax table"
    )
    jur_type: str = Field(..., alias="jurType", description="Jurisdiction type")
    jur_name: str = Field(..., alias="jurName", description="Jurisdiction name")
    jur_description: Optional[str] = Field(
        None, alias="jurDescription", description="Jurisdiction description"
    )
    jur_tax_code: Optional[str] = Field(
        None, alias="jurTaxCode", description="Tax code for jurisdiction"
    )


class V60Service(BaseModel):
    """Service taxability information."""

    model_config = ConfigDict(populate_by_name=True)

    adjustment_type: str = Field(
        ..., alias="adjustmentType", description="Service adjustment type"
    )
    taxable: str = Field(..., description="Taxability indicator")
    description: str = Field(..., description="Service description")


class V60ShippingExtended(BaseModel):
    """Detailed shipping taxability rule.

    Returned only when ``shipping_extended=True`` is passed on the request.
    """

    model_config = ConfigDict(populate_by_name=True)

    rule: str = Field(
        ...,
        description=(
            "General shipping-taxability rule for the state: EXEMPT, "
            "EXEMPT_WHEN_SEPARATELY_STATED, ITEM_SPECIFIC, CONDITIONAL, or TAXABLE"
        ),
    )
    exempt_when_separately_stated: str = Field(
        ...,
        alias="exemptWhenSeparatelyStated",
        description=(
            "Whether shipping is exempt when separately stated on the invoice, "
            "as the string 'true' or 'false'"
        ),
    )
    description: str = Field(
        ..., description="Human-readable description of the shipping rule"
    )
    state_code: str = Field(
        ..., alias="stateCode", description="Two-letter state code the rule applies to"
    )
    state_name: str = Field(
        ..., alias="stateName", description="Full state name the rule applies to"
    )


class V60Shipping(BaseModel):
    """Shipping taxability information."""

    model_config = ConfigDict(populate_by_name=True)

    adjustment_type: str = Field(
        ..., alias="adjustmentType", description="Shipping adjustment type"
    )
    taxable: str = Field(..., description="Taxability indicator")
    description: str = Field(..., description="Shipping description")
    shipping_extended: Optional[V60ShippingExtended] = Field(
        None,
        alias="shippingExtended",
        description=(
            "Detailed shipping rule. Present only when the request set "
            "shipping_extended=True"
        ),
    )


class V60SourcingRules(BaseModel):
    """Sourcing rules (origin/destination) taxation information."""

    model_config = ConfigDict(populate_by_name=True)

    adjustment_type: str = Field(
        ..., alias="adjustmentType", description="Sourcing rule type"
    )
    description: str = Field(..., description="Sourcing rule description")
    value: str = Field(..., description="Origin (O) or Destination (D) based")


class V60DisplayRate(BaseModel):
    """Display rate information."""

    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(..., description="Display rate name")
    rate: float = Field(..., description="Display rate value")


class V60TaxSummary(BaseModel):
    """Tax rate summary."""

    model_config = ConfigDict(populate_by_name=True, use_enum_values=True)

    rate: float = Field(..., description="Summary tax rate")
    tax_type: str = Field(..., alias="taxType", description="Tax type")
    summary_name: str = Field(
        ..., alias="summaryName", description="Summary description"
    )
    display_rates: List["V60DisplayRate"] = Field(
        ..., alias="displayRates", description="Display rates breakdown"
    )


class V60AddressComponents(BaseModel):
    """Geocoded address broken into parts.

    Returned only when ``address_detail_extended=True`` is passed on the
    request.
    """

    model_config = ConfigDict(populate_by_name=True)

    country_code: str = Field(
        ...,
        alias="countryCode",
        description="ISO-3 country code of the geocoded location (e.g. USA, CAN)",
    )
    country_name: str = Field(..., alias="countryName", description="Full country name")
    state_code: str = Field(
        ..., alias="stateCode", description="State or province code (e.g. CA, ON)"
    )
    state: str = Field(..., description="Full state or province name")
    county: str = Field(..., description="County name, when available")
    city: str = Field(..., description="City name")
    street: str = Field(..., description="Street name")
    postal_code: str = Field(
        ...,
        alias="postalCode",
        description="Full postal code (ZIP+4 for US addresses when available)",
    )
    house_number: str = Field(
        ..., alias="houseNumber", description="House/street number, when available"
    )


class V60AddressDetail(BaseModel):
    """Address detail information for v6.0."""

    model_config = ConfigDict(populate_by_name=True)

    normalized_address: str = Field(
        ..., alias="normalizedAddress", description="Normalized address"
    )
    incorporated: str = Field(..., description="Incorporation status")
    geo_lat: float = Field(..., alias="geoLat", description="Geocoded latitude")
    geo_lng: float = Field(..., alias="geoLng", description="Geocoded longitude")
    address: Optional[V60AddressComponents] = Field(
        None,
        description=(
            "Geocoded address broken into parts. Present only when the request "
            "set address_detail_extended=True"
        ),
    )


class V60RateRule(BaseModel):
    """A product rate rule that applies to a TIC in the resolved jurisdiction."""

    model_config = ConfigDict(populate_by_name=True)

    jur_tax_code: Optional[str] = Field(
        None,
        alias="jurTaxCode",
        description="Code identifying the jurisdiction the rule applies to",
    )
    effective_dt: Optional[int] = Field(
        None,
        alias="effectiveDt",
        description="Date the rule takes effect, in YYYYMMDD format",
    )
    expires_dt: Optional[int] = Field(
        None,
        alias="expiresDt",
        description=(
            "Date the rule expires, in YYYYMMDD format; null means still in effect"
        ),
    )
    effective_tax_rate: Optional[float] = Field(
        None,
        alias="effectiveTaxRate",
        description=(
            "Decimal tax rate that applies to this product in this jurisdiction"
        ),
    )
    percent_taxable: Optional[float] = Field(
        None,
        alias="percentTaxable",
        description="Fraction of the sale that is taxable (0.5 means half-exempt)",
    )
    exempt_over: Optional[float] = Field(
        None,
        alias="exemptOver",
        description="Amounts above this dollar value are exempt",
    )
    exempt_under: Optional[float] = Field(
        None,
        alias="exemptUnder",
        description="Amounts below this dollar value are exempt",
    )
    taxable_portion_over: Optional[float] = Field(
        None,
        alias="taxablePortionOver",
        description="Only the amount over this threshold is taxed",
    )
    rate_cap_per_unit: Optional[float] = Field(
        None,
        alias="rateCapPerUnit",
        description="Maximum tax rate cap per unit (e.g. $0.30/cigar)",
    )
    per_volume_tax_rate: Optional[float] = Field(
        None,
        alias="perVolumeTaxRate",
        description="Per-volume tax rate for volume-based overrides (e.g. $0.05/mL)",
    )
    per_volume_unit: Optional[str] = Field(
        None,
        alias="perVolumeUnit",
        description="Unit of measurement for per_volume_tax_rate (e.g. mL)",
    )
    is_destination_tax_type: Optional[bool] = Field(
        None,
        alias="isDestinationTaxType",
        description="Whether the rule follows destination-based sourcing",
    )
    is_food_drug: Optional[bool] = Field(
        None,
        alias="isFoodDrug",
        description="Whether the product falls under food/drug classification",
    )


class V60TaxabilityCode(BaseModel):
    """Resolved taxability code details and its applicable rate rules."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="Taxability Information Code supplied on request")
    state_fips: str = Field(
        ..., alias="stateFIPS", description="State FIPS code for the request location"
    )
    county_fips: str = Field(
        ...,
        alias="countyFIPS",
        description="County FIPS code for the request location",
    )
    title: str = Field(..., description="Short title of the TIC")
    label: str = Field(..., description="Longer description of the TIC")
    rate_action_code: str = Field(
        ...,
        alias="rateActionCode",
        description=(
            "Outcome of the TIC lookup: T00 (valid, rules listed), T01 (valid, no "
            "applicable rules), T02 (invalid TIC), T03 (invalid TIC format)"
        ),
    )
    rate_action_message: str = Field(
        ...,
        alias="rateActionMessage",
        description="Human-readable explanation of the rate_action_code",
    )
    rate_rules: Optional[List[V60RateRule]] = Field(
        None,
        alias="rateRules",
        description="Product rate rules active on the current date",
    )


class V60ProductDetail(BaseModel):
    """Product-specific tax rules for a requested taxability code."""

    model_config = ConfigDict(populate_by_name=True)

    taxability_code: V60TaxabilityCode = Field(
        ...,
        alias="taxabilityCode",
        description="Resolved taxability code details and applicable rate rules",
    )


class V60Response(BaseModel):
    """Response for v6.0 API - structured format with separate components."""

    model_config = ConfigDict(populate_by_name=True)

    metadata: V60Metadata = Field(..., description="Response metadata")
    base_rates: Optional[List[V60BaseRate]] = Field(
        None, alias="baseRates", description="Base tax rates by jurisdiction"
    )
    service: Optional[V60Service] = Field(
        None, description="Service taxability information"
    )
    shipping: Optional[V60Shipping] = Field(
        None, description="Shipping taxability information"
    )
    sourcing_rules: Optional[V60SourcingRules] = Field(
        None,
        alias="sourcingRules",
        description="Sourcing rules (origin/destination) taxation info",
    )
    tax_summaries: Optional[List[V60TaxSummary]] = Field(
        None, alias="taxSummaries", description="Tax rate summaries"
    )
    address_detail: V60AddressDetail = Field(
        ..., alias="addressDetail", description="Address details"
    )
    product_detail: Optional[V60ProductDetail] = Field(
        None,
        alias="productDetail",
        description=(
            "Product-specific tax rules. Present only when taxability_code is "
            "supplied on the request and the account carries the product_rates "
            "entitlement"
        ),
    )


class V60AccountMetrics(BaseModel):
    """Account metrics by API key.

    The live API returns flat fields (request_count, request_limit,
    usage_percent). The spec also documents prefixed variants
    (core_request_count, geo_request_count, core_request_limit,
    geo_request_limit, core_usage_percent, geo_usage_percent) which
    are accepted via validation_alias for backward compatibility.

    Attributes:
        request_count: Number of API requests made
        request_limit: Maximum allowed API requests
        usage_percent: Percentage of request limit used
        is_active: Whether the account is currently active
        message: Account status or informational message
    """

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    request_count: int = Field(
        ...,
        validation_alias=AliasChoices(
            "request_count",
            "core_request_count",
            "geo_request_count",
        ),
        description="Number of API requests made",
    )
    request_limit: int = Field(
        ...,
        validation_alias=AliasChoices(
            "request_limit",
            "core_request_limit",
            "geo_request_limit",
        ),
        description="Maximum allowed API requests",
    )
    usage_percent: float = Field(
        ...,
        validation_alias=AliasChoices(
            "usage_percent",
            "core_usage_percent",
            "geo_usage_percent",
        ),
        description="Percentage of request limit used",
    )
    is_active: bool = Field(..., description="Whether the account is currently active")
    message: str = Field(..., description="Account status or informational message")


class V60PostalCodeResult(BaseModel):
    """Individual tax rate result for a postal code location."""

    model_config = ConfigDict(populate_by_name=True)

    geo_postal_code: str = Field(..., alias="geoPostalCode", description="Postal code")
    geo_city: str = Field(..., alias="geoCity", description="City name")
    geo_county: str = Field(..., alias="geoCounty", description="County name")
    geo_state: str = Field(..., alias="geoState", description="State code")
    tax_sales: float = Field(..., alias="taxSales", description="Total sales tax rate")
    tax_use: float = Field(..., alias="taxUse", description="Total use tax rate")
    txb_service: str = Field(
        ..., alias="txbService", description="Service taxability indicator"
    )
    txb_freight: str = Field(
        ..., alias="txbFreight", description="Freight taxability indicator"
    )
    state_sales_tax: float = Field(
        ..., alias="stateSalesTax", description="State sales tax rate"
    )
    state_use_tax: float = Field(
        ..., alias="stateUseTax", description="State use tax rate"
    )
    city_sales_tax: float = Field(
        ..., alias="citySalesTax", description="City sales tax rate"
    )
    city_use_tax: float = Field(
        ..., alias="cityUseTax", description="City use tax rate"
    )
    city_tax_code: str = Field(..., alias="cityTaxCode", description="City tax code")
    county_sales_tax: float = Field(
        ..., alias="countySalesTax", description="County sales tax rate"
    )
    county_use_tax: float = Field(
        ..., alias="countyUseTax", description="County use tax rate"
    )
    county_tax_code: str = Field(
        ..., alias="countyTaxCode", description="County tax code"
    )
    district_sales_tax: float = Field(
        ..., alias="districtSalesTax", description="Total district sales tax rate"
    )
    district_use_tax: float = Field(
        ..., alias="districtUseTax", description="Total district use tax rate"
    )
    district1_code: str = Field(
        ..., alias="district1Code", description="District 1 tax code"
    )
    district1_sales_tax: float = Field(
        ..., alias="district1SalesTax", description="District 1 sales tax rate"
    )
    district1_use_tax: float = Field(
        ..., alias="district1UseTax", description="District 1 use tax rate"
    )
    district2_code: str = Field(
        ..., alias="district2Code", description="District 2 tax code"
    )
    district2_sales_tax: float = Field(
        ..., alias="district2SalesTax", description="District 2 sales tax rate"
    )
    district2_use_tax: float = Field(
        ..., alias="district2UseTax", description="District 2 use tax rate"
    )
    district3_code: str = Field(
        ..., alias="district3Code", description="District 3 tax code"
    )
    district3_sales_tax: float = Field(
        ..., alias="district3SalesTax", description="District 3 sales tax rate"
    )
    district3_use_tax: float = Field(
        ..., alias="district3UseTax", description="District 3 use tax rate"
    )
    district4_code: str = Field(
        ..., alias="district4Code", description="District 4 tax code"
    )
    district4_sales_tax: float = Field(
        ..., alias="district4SalesTax", description="District 4 sales tax rate"
    )
    district4_use_tax: float = Field(
        ..., alias="district4UseTax", description="District 4 use tax rate"
    )
    district5_code: str = Field(
        ..., alias="district5Code", description="District 5 tax code"
    )
    district5_sales_tax: float = Field(
        ..., alias="district5SalesTax", description="District 5 sales tax rate"
    )
    district5_use_tax: float = Field(
        ..., alias="district5UseTax", description="District 5 use tax rate"
    )
    origin_destination: str = Field(
        ..., alias="originDestination", description="Origin/destination indicator"
    )


class V60PostalCodeAddressDetail(BaseModel):
    """Address details for postal code lookup."""

    model_config = ConfigDict(populate_by_name=True)

    normalized_address: str = Field(
        ...,
        alias="normalizedAddress",
        description="Normalized address (not available for postal code lookups)",
    )
    incorporated: str = Field(
        ...,
        description="Incorporation status (not available for postal code lookups)",
    )
    geo_lat: float = Field(
        ..., alias="geoLat", description="Latitude (0 for postal code lookups)"
    )
    geo_lng: float = Field(
        ..., alias="geoLng", description="Longitude (0 for postal code lookups)"
    )


class V60SingleArticleTax(BaseModel):
    """Tennessee Single Article Tax breakdown.

    Present only when ``sat_item_total`` is supplied on a Tennessee lookup.
    """

    model_config = ConfigDict(populate_by_name=True)

    applied_total: str = Field(
        ..., alias="appliedTotal", description="Single-article item total applied"
    )
    county_tax_rate: str = Field(
        ..., alias="countyTaxRate", description="County tax rate used"
    )
    local_tax_limit: str = Field(
        ..., alias="localTaxLimit", description="Local tax limit applied"
    )
    local_tax_total: str = Field(
        ..., alias="localTaxTotal", description="Total local tax calculated"
    )
    state_additional_tax_total: str = Field(
        ...,
        alias="stateAdditionalTaxTotal",
        description="Additional state tax calculated for the single article",
    )


class V60PostalCodeResponse(BaseModel):
    """Response for postal code lookup.

    Returns flat structure with multiple results.
    """

    model_config = ConfigDict(populate_by_name=True)

    version: str = Field(..., description="API version")
    r_code: int = Field(..., alias="rCode", description="Response code (100=success)")
    results: List[V60PostalCodeResult] = Field(
        ..., description="Array of tax rate results for the postal code"
    )
    address_detail: V60PostalCodeAddressDetail = Field(
        ..., alias="addressDetail", description="Address details for postal code lookup"
    )
    sat_tax_detail: Optional[V60SingleArticleTax] = Field(
        None,
        alias="satTaxDetail",
        description=(
            "Tennessee Single Article Tax breakdown. Present only when "
            "sat_item_total is supplied on a Tennessee lookup"
        ),
    )


# =============================================================================
# Product Code (TIC) Search Models
# =============================================================================


class ProductCodeSearchRequest(BaseModel):
    """Request payload for product code search and recommendation endpoints.

    Used with both SearchProductCodes and RecommendProductCode functions.

    Attributes:
        query: Natural language product description to search for matching TIC codes.
    """

    model_config = ConfigDict(populate_by_name=True)

    query: str = Field(
        ...,
        min_length=1,
        description="Natural language product description to search",
    )


class ProductCodeSearchResult(BaseModel):
    """A single product code search result with TIC code, description, rank, and score.

    Attributes:
        tic_id: The Taxability Information Code to use in rate requests.
        label: The taxabilityCode label from the TIC data.
        natural_label: A natural label refactored to align with the full description.
        description: Full description of the taxabilityCode line item.
        documentation: Long-form description of the TIC code.
        rank: The itemized rank for the result (1 = best match).
        score: Confidence score for the result (0.0-1.0), independent of rank.
    """

    model_config = ConfigDict(populate_by_name=True)

    tic_id: int = Field(
        ...,
        alias="ticId",
        description="The Taxability Information Code to use in rate requests",
    )
    label: str = Field(..., description="The taxabilityCode label from the TIC data")
    natural_label: str = Field(
        ...,
        alias="naturalLabel",
        description="A natural label refactored to align with the full description",
    )
    description: str = Field(
        ..., description="Full description of the taxabilityCode line item"
    )
    documentation: str = Field(..., description="Long-form description of the TIC code")
    rank: int = Field(
        ..., description="The itemized rank for the result (1 = best match)"
    )
    score: float = Field(
        ...,
        description="Confidence score for the result (0.0-1.0), independent of rank",
    )


class ProductCodeSearchResponse(BaseModel):
    """Response from the product code search endpoint.

    Contains the original query and a list of matching product codes
    ranked and scored by relevance.

    Attributes:
        query: The original query sent in the POST request.
        results: Array of matching product codes ranked by relevance.
        next_cursor: Cursor for retrieving the next page of results.
        schema_url: URL to the JSON Schema describing this response.
    """

    model_config = ConfigDict(populate_by_name=True)

    query: str = Field(..., description="The original query sent in the POST request")
    # Defaults to [] rather than being required: the published OpenAPI spec
    # lists only $schema and query as required on this response, and the
    # endpoint is a verbatim passthrough to TaxCloud. A body that omits
    # results therefore parses to an empty list instead of raising. The API
    # sends results: [] explicitly when a query genuinely has no matches.
    results: List["ProductCodeSearchResult"] = Field(
        default_factory=list,
        description="Array of matching product codes ranked and scored by relevance",
    )
    next_cursor: Optional[str] = Field(
        None,
        alias="nextCursor",
        description="Cursor for retrieving the next page of results",
    )
    schema_url: Optional[str] = Field(
        None,
        alias="$schema",
        description="URL to the JSON Schema describing this response",
    )


class ProductCodeRecommendation(BaseModel):
    """A single AI-powered product code recommendation.

    Only ``status`` is guaranteed. When ``status`` is ``"fail"`` the API
    returns ``error`` populated and every other field null, so all remaining
    fields are optional.

    Attributes:
        status: Status of the prediction result (success or fail).
        error: Non-null error message when the prediction fails.
        tic_id: The recommended Taxability Information Code.
        label: The taxabilityCode label from the TIC data.
        natural_label: A natural label refactored to align with the description.
        tic_description: Full description of the recommended TIC code.
        product_description: The original product description sent in the query.
    """

    model_config = ConfigDict(populate_by_name=True)

    status: str = Field(
        ..., description="Status of the prediction result (success or fail)"
    )
    error: Optional[str] = Field(
        None,
        description=(
            'Error string formatted as "<code> - <message>" on failure; '
            "null on success"
        ),
    )
    tic_id: Optional[int] = Field(
        None,
        alias="ticId",
        description="The recommended Taxability Information Code",
    )
    label: Optional[str] = Field(
        None, description="The taxabilityCode label from the TIC data"
    )
    natural_label: Optional[str] = Field(
        None,
        alias="naturalLabel",
        description="A natural label refactored to align with the description",
    )
    tic_description: Optional[str] = Field(
        None, description="Full description of the recommended TIC code"
    )
    product_description: Optional[str] = Field(
        None, description="The original product description sent in the query"
    )


class ProductCodeRecommendationResponse(BaseModel):
    """Response from the product code recommendation endpoint.

    Contains AI-powered product code recommendations (typically one).

    Attributes:
        predictions: Array of AI-powered product code recommendations.
    """

    model_config = ConfigDict(populate_by_name=True)

    predictions: List["ProductCodeRecommendation"] = Field(
        ...,
        description="Array of AI-powered product code recommendations",
    )


# =============================================================================
# ZipTax Cart Tax Calculation Models
# =============================================================================


class CartAddress(BaseModel):
    """Simple address structure for cart tax calculation (single string format)."""

    model_config = ConfigDict(populate_by_name=True)

    address: str = Field(..., description="Full address string for geocoding")


class CartCurrency(BaseModel):
    """Currency information for cart request."""

    model_config = ConfigDict(populate_by_name=True)

    currency_code: Literal["USD"] = Field(
        ..., alias="currencyCode", description="ISO currency code (must be USD)"
    )


class CartLineItem(BaseModel):
    """A line item in the cart request with product details for tax calculation."""

    model_config = ConfigDict(populate_by_name=True)

    item_id: str = Field(
        ..., alias="itemId", description="Unique identifier for the line item"
    )
    price: float = Field(
        ..., gt=0, description="Unit price of the item (must be greater than 0)"
    )
    quantity: float = Field(
        ..., gt=0, description="Quantity of the item (must be greater than 0)"
    )
    taxability_code: Optional[int] = Field(
        None,
        alias="taxabilityCode",
        description="Taxability code for product-specific tax rules",
    )


class CartItem(BaseModel):
    """A single cart containing customer info, addresses, currency, and line items."""

    model_config = ConfigDict(populate_by_name=True)

    customer_id: str = Field(..., alias="customerId", description="Customer identifier")
    currency: CartCurrency = Field(
        ..., description="Currency information (must be USD)"
    )
    destination: CartAddress = Field(
        ..., description="Destination address used for tax calculation"
    )
    origin: CartAddress = Field(..., description="Origin address")
    line_items: List[CartLineItem] = Field(
        ...,
        alias="lineItems",
        min_length=1,
        max_length=250,
        description="Array of line items in the cart (1-250 items)",
    )


class CalculateCartRequest(BaseModel):
    """Request payload for calculating sales tax on a shopping cart."""

    model_config = ConfigDict(populate_by_name=True)

    items: List[CartItem] = Field(
        ...,
        min_length=1,
        max_length=1,
        description="Array of cart items (must contain exactly 1 element)",
    )


class CartTax(BaseModel):
    """Calculated tax details for a cart line item."""

    model_config = ConfigDict(populate_by_name=True)

    rate: float = Field(
        ..., description="Calculated sales tax rate (rounded to 5 decimal places)"
    )
    amount: float = Field(
        ...,
        description="Calculated tax amount: (price x quantity) x rate",
    )


class CartLineItemResponse(BaseModel):
    """A line item in the cart response with calculated tax rate and amount."""

    model_config = ConfigDict(populate_by_name=True)

    item_id: str = Field(
        ..., alias="itemId", description="Unique identifier for the line item"
    )
    price: float = Field(..., description="Unit price of the item")
    quantity: float = Field(..., description="Quantity of the item")
    tax: CartTax = Field(
        ..., description="Calculated tax information for this line item"
    )


class CartItemResponse(BaseModel):
    """A single cart response with calculated tax information per line item."""

    model_config = ConfigDict(populate_by_name=True)

    cart_id: str = Field(
        ...,
        alias="cartId",
        description="Server-generated UUID identifying this cart calculation",
    )
    customer_id: str = Field(..., alias="customerId", description="Customer identifier")
    destination: CartAddress = Field(..., description="Destination address")
    origin: CartAddress = Field(..., description="Origin address")
    line_items: List[CartLineItemResponse] = Field(
        ...,
        alias="lineItems",
        description="Array of line items with calculated tax information",
    )


class CalculateCartResponse(BaseModel):
    """Response from cart tax calculation containing per-item tax details."""

    model_config = ConfigDict(populate_by_name=True)

    items: List[CartItemResponse] = Field(..., description="Array of cart results")


# =============================================================================
# TaxCloud Cart Tax Calculation Models
# =============================================================================


class TaxCloudCartLineItemResponse(BaseModel):
    """A line item in the TaxCloud cart response with calculated tax details."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(
        ..., description="Position/index of item within the cart (0-based)"
    )
    item_id: str = Field(
        ..., alias="itemId", description="Unique identifier for the line item"
    )
    price: float = Field(..., description="Unit price of the item")
    quantity: float = Field(..., description="Quantity of the item")
    tax: "Tax" = Field(..., description="Calculated tax information for this line item")
    tic: Optional[int] = Field(
        None, description="Taxability Information Code (mapped from taxabilityCode)"
    )


class TaxCloudCartItemResponse(BaseModel):
    """A single cart response from TaxCloud with calculated tax information."""

    model_config = ConfigDict(populate_by_name=True)

    cart_id: str = Field(
        ...,
        alias="cartId",
        description="ID representing this cart calculation",
    )
    customer_id: str = Field(..., alias="customerId", description="Customer identifier")
    currency: "CurrencyResponse" = Field(..., description="Currency information")
    delivered_by_seller: bool = Field(
        ...,
        alias="deliveredBySeller",
        description="Whether the seller directly delivered the order",
    )
    destination: "TaxCloudAddressResponse" = Field(
        ..., description="Destination address (structured format)"
    )
    origin: "TaxCloudAddressResponse" = Field(
        ..., description="Origin address (structured format)"
    )
    exemption: "Exemption" = Field(..., description="Exemption information")
    line_items: List["TaxCloudCartLineItemResponse"] = Field(
        ...,
        alias="lineItems",
        description="Array of line items with calculated tax information",
    )


class TaxCloudCalculateCartResponse(BaseModel):
    """Response from TaxCloud cart tax calculation.

    Returned by CalculateCart when the client is configured with TaxCloud
    credentials. Contains the connectionId, transactionDate, and an array
    of cart results with TaxCloud-style structured addresses and line items.
    """

    model_config = ConfigDict(populate_by_name=True)

    connection_id: str = Field(
        ...,
        alias="connectionId",
        description="TaxCloud Connection ID used for this cart calculation",
    )
    items: List[TaxCloudCartItemResponse] = Field(
        ..., description="Array of cart results with calculated tax information"
    )
    transaction_date: str = Field(
        ...,
        alias="transactionDate",
        description="RFC3339 datetime string the cart was calculated for",
    )


# =============================================================================
# TaxCloud API Models - Order Management
# =============================================================================


class TaxCloudAddress(BaseModel):
    """Address structure for TaxCloud orders."""

    model_config = ConfigDict(populate_by_name=True)

    line1: str = Field(..., description="First line of address")
    line2: Optional[str] = Field(None, description="Second line of address")
    city: str = Field(..., description="City or post-town")
    state: str = Field(..., description="State abbreviation")
    zip: str = Field(..., description="Postal or ZIP code")
    country_code: Optional[str] = Field(
        "US", alias="countryCode", description="ISO 3166-1 alpha-2 country code"
    )


class TaxCloudAddressResponse(BaseModel):
    """Address response structure from TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    line1: str = Field(..., description="First line of address")
    line2: Optional[str] = Field(None, description="Second line of address")
    city: str = Field(..., description="City or post-town")
    state: str = Field(..., description="State abbreviation")
    zip: str = Field(..., description="Postal or ZIP code")
    country_code: str = Field(
        ..., alias="countryCode", description="ISO 3166-1 alpha-2 country code"
    )


class Tax(BaseModel):
    """Tax calculation details for a cart item."""

    model_config = ConfigDict(populate_by_name=True)

    amount: float = Field(..., description="Tax amount calculated for the item")
    rate: float = Field(..., description="Tax rate applied (decimal format)")


class RefundTax(BaseModel):
    """Tax details for a refunded item."""

    model_config = ConfigDict(populate_by_name=True)

    amount: float = Field(..., description="Tax amount refunded for the item")


class Currency(BaseModel):
    """Currency information for order."""

    model_config = ConfigDict(populate_by_name=True)

    currency_code: Optional[str] = Field(
        "USD", alias="currencyCode", description="ISO currency code"
    )


class CurrencyResponse(BaseModel):
    """Currency response from TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    currency_code: str = Field(
        ..., alias="currencyCode", description="ISO currency code"
    )


class Exemption(BaseModel):
    """Tax exemption certificate information."""

    model_config = ConfigDict(populate_by_name=True)

    exemption_id: Optional[str] = Field(
        None, alias="exemptionId", description="ID of exemption certificate"
    )
    is_exempt: Optional[bool] = Field(
        None, alias="isExempt", description="Whether customer is exempt from tax"
    )


class CartItemWithTax(BaseModel):
    """Cart line item with tax calculation for order creation."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(..., description="Position/index of item within the cart")
    item_id: str = Field(
        ..., alias="itemId", description="Unique identifier for the cart item"
    )
    price: float = Field(..., description="Unit price of the item")
    quantity: float = Field(..., description="Quantity of the item")
    tax: Tax = Field(..., description="Tax information for the item")
    product_id: Optional[str] = Field(
        None, alias="productId", description="Product ID from product catalog"
    )
    tic: Optional[int] = Field(0, description="Taxability Information Code")


class CartItemWithTaxResponse(BaseModel):
    """Cart line item response from TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(..., description="Position/index of item within the cart")
    item_id: str = Field(
        ..., alias="itemId", description="Unique identifier for the cart item"
    )
    price: float = Field(..., description="Unit price of the item")
    quantity: float = Field(..., description="Quantity of the item")
    tax: Tax = Field(..., description="Tax information for the item")
    tic: int = Field(..., description="Taxability Information Code")


class CreateOrderRequest(BaseModel):
    """Request payload for creating an order in TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    order_id: str = Field(
        ..., alias="orderId", description="Order ID in external system"
    )
    customer_id: str = Field(
        ..., alias="customerId", description="Customer ID in external system"
    )
    transaction_date: str = Field(
        ...,
        alias="transactionDate",
        description="RFC3339 datetime string when order was purchased",
    )
    completed_date: str = Field(
        ...,
        alias="completedDate",
        description="RFC3339 datetime string when order was shipped/completed",
    )
    origin: TaxCloudAddress = Field(..., description="Origin address of the order")
    destination: TaxCloudAddress = Field(
        ..., description="Destination address of the order"
    )
    line_items: List[CartItemWithTax] = Field(
        ..., alias="lineItems", description="Array of line items in the order"
    )
    currency: Currency = Field(..., description="Currency information for the order")
    channel: Optional[str] = Field(None, description="Sales channel")
    delivered_by_seller: Optional[bool] = Field(
        None, alias="deliveredBySeller", description="Whether seller directly delivered"
    )
    exclude_from_filing: Optional[bool] = Field(
        False,
        alias="excludeFromFiling",
        description="Whether to exclude from tax filing",
    )
    exemption: Optional[Exemption] = Field(
        None, description="Exemption certificate information"
    )


class OrderResponse(BaseModel):
    """Response after successfully creating an order in TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    order_id: str = Field(
        ..., alias="orderId", description="Order ID in external system"
    )
    customer_id: str = Field(
        ..., alias="customerId", description="Customer ID in external system"
    )
    connection_id: str = Field(
        ..., alias="connectionId", description="TaxCloud connection ID"
    )
    transaction_date: str = Field(
        ..., alias="transactionDate", description="RFC3339 datetime string"
    )
    completed_date: Optional[str] = Field(
        None, alias="completedDate", description="RFC3339 datetime string"
    )
    origin: TaxCloudAddressResponse = Field(..., description="Origin address")
    destination: TaxCloudAddressResponse = Field(..., description="Destination address")
    line_items: List[CartItemWithTaxResponse] = Field(
        ..., alias="lineItems", description="Array of line items"
    )
    currency: CurrencyResponse = Field(..., description="Currency information")
    channel: Optional[str] = Field(None, description="Sales channel")
    delivered_by_seller: bool = Field(
        ..., alias="deliveredBySeller", description="Whether seller directly delivered"
    )
    exclude_from_filing: bool = Field(
        ..., alias="excludeFromFiling", description="Whether excluded from tax filing"
    )
    exemption: Optional[Exemption] = Field(None, description="Exemption information")


class UpdateOrderRequest(BaseModel):
    """Request payload for updating an order in TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    completed_date: str = Field(
        ...,
        alias="completedDate",
        description="RFC3339 datetime string when order was shipped/completed",
    )


class CreateOrderFromCartRequest(BaseModel):
    """Request payload for creating an order from a previously calculated cart.

    Converts an existing TaxCloud cart (created via CalculateCart with TaxCloud
    credentials) into a finalized order for tax filing. The user must have
    previously called CalculateCart and stored the returned cartId from the
    TaxCloudCartItemResponse.

    Attributes:
        cart_id: Cart ID from a previous TaxCloud CalculateCart response.
        order_id: User's internal order ID for cross-referencing.
    """

    model_config = ConfigDict(populate_by_name=True)

    cart_id: str = Field(
        ...,
        alias="cartId",
        min_length=1,
        description=(
            "Cart ID from a previous TaxCloud CalculateCart response "
            "(TaxCloudCartItemResponse.cart_id)"
        ),
    )
    order_id: str = Field(
        ...,
        alias="orderId",
        min_length=1,
        description=(
            "User's internal order ID for cross-referencing. "
            "Must be unique per connection."
        ),
    )


class CartItemRefundWithTaxRequest(BaseModel):
    """Cart line item to be refunded."""

    model_config = ConfigDict(populate_by_name=True)

    item_id: str = Field(
        ..., alias="itemId", description="Unique identifier for the cart item to refund"
    )
    quantity: float = Field(..., description="Quantity of the item to refund")


class CartItemRefundWithTaxResponse(BaseModel):
    """Refunded cart line item response from TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    index: int = Field(..., description="Position/index of item within the cart")
    item_id: str = Field(
        ..., alias="itemId", description="Unique identifier for the cart item"
    )
    price: float = Field(..., description="Price of the refunded item")
    quantity: float = Field(..., description="Quantity of the item refunded")
    tax: RefundTax = Field(..., description="Tax information for the refunded item")
    tic: Optional[int] = Field(0, description="Taxability Information Code")


class RefundTransactionRequest(BaseModel):
    """Request payload for creating a refund against an order in TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    items: Optional[List[CartItemRefundWithTaxRequest]] = Field(
        None,
        description="Items to refund. If empty/omitted, entire order will be refunded",
    )
    returned_date: Optional[str] = Field(
        None,
        alias="returnedDate",
        description=(
            "RFC3339 datetime - only include if amending previously filed return"
        ),
    )


class RefundTransactionResponse(BaseModel):
    """Response after successfully creating a refund in TaxCloud."""

    model_config = ConfigDict(populate_by_name=True)

    connection_id: str = Field(
        ..., alias="connectionId", description="TaxCloud connection ID"
    )
    created_date: str = Field(
        ..., alias="createdDate", description="RFC3339 datetime when refund was created"
    )
    items: List[CartItemRefundWithTaxResponse] = Field(
        ..., description="Array of refunded line items"
    )
    returned_date: Optional[str] = Field(
        None,
        alias="returnedDate",
        description="RFC3339 datetime when refund took effect",
    )
