"""Modelos Pydantic para webhooks de Shopify."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class ShopifyAddress(BaseModel):
    """Dirección en Shopify."""

    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    province: Optional[str] = None
    province_code: Optional[str] = None
    country: Optional[str] = None
    country_code: Optional[str] = None
    zip: Optional[str] = None
    name: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None


class ShopifyCustomer(BaseModel):
    """Cliente en Shopify."""

    id: int
    email: Optional[str] = None
    phone: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    default_address: Optional[ShopifyAddress] = None
    note: Optional[str] = None


class ShopifyTaxLine(BaseModel):
    """Línea de impuesto."""

    title: str
    price: str
    rate: float


class ShopifyDiscountAllocation(BaseModel):
    """Asignación de descuento."""

    amount: str
    discount_application_index: int
    amount_set: Optional[dict] = None


class ShopifyLineItem(BaseModel):
    """Línea de pedido."""

    id: int
    product_id: Optional[int] = None
    variant_id: Optional[int] = None
    title: str
    quantity: int
    sku: Optional[str] = None
    price: str
    grams: Optional[int] = None
    tax_lines: List[ShopifyTaxLine] = []
    discount_allocations: List[ShopifyDiscountAllocation] = []
    name: Optional[str] = None
    vendor: Optional[str] = None


class ShopifyShippingLine(BaseModel):
    """Línea de envío."""

    id: Optional[int] = None
    title: str
    price: str
    code: Optional[str] = None
    source: Optional[str] = None
    tax_lines: List[ShopifyTaxLine] = []


class ShopifyFulfillment(BaseModel):
    """Información de cumplimiento/envío."""

    id: Optional[int] = None
    status: Optional[str] = None
    tracking_number: Optional[str] = None
    tracking_numbers: List[str] = []
    tracking_url: Optional[str] = None
    tracking_urls: List[str] = []
    tracking_company: Optional[str] = None


class ShopifyOrder(BaseModel):
    """Pedido de Shopify (webhook payload)."""

    id: int
    name: str
    email: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

    # Cliente
    customer: Optional[ShopifyCustomer] = None

    # Direcciones
    billing_address: Optional[ShopifyAddress] = None
    shipping_address: Optional[ShopifyAddress] = None

    # Líneas de pedido
    line_items: List[ShopifyLineItem] = []

    # Envío
    shipping_lines: List[ShopifyShippingLine] = []
    fulfillments: List[ShopifyFulfillment] = []
    fulfillment_status: Optional[str] = None

    # Financiero
    financial_status: Optional[str] = None
    payment_gateway_names: List[str] = []
    total_price: str
    subtotal_price: Optional[str] = None
    total_tax: Optional[str] = None
    total_discounts: Optional[str] = None

    # Impuestos
    tax_lines: List[ShopifyTaxLine] = []

    # Notas (aquí vienen RUT, giro, razón social para Chile)
    note: Optional[str] = None
    note_attributes: List[dict] = []

    # Moneda
    currency: str = "CLP"

    # Tags
    tags: Optional[str] = None

    # Estado
    confirmed: bool = False
    test: bool = False


class WebhookPayload(BaseModel):
    """Payload completo del webhook."""

    topic: str = Field(..., description="Tipo de webhook (orders/create, orders/update, etc)")
    order: ShopifyOrder = Field(..., description="Datos del pedido")
