"""Servicio para operaciones con Odoo v17 específicas de Shopify."""
from typing import Optional, Dict
import logging
from datetime import datetime
import pytz

from app.config import settings
from app.models.shopify import ShopifyOrder
from app.utils.parsers import ChileanBillingParser
from app.services.email import email_service
from libraries.odoo_connector.client import OdooClient

logger = logging.getLogger(__name__)


class OdooService:
    """Servicio para interactuar con Odoo v17 para operaciones de Shopify."""

    def __init__(self):
        """Inicializa la conexión a Odoo usando la biblioteca centralizada."""
        self.client = OdooClient(
            url=settings.odoo_url,
            db=settings.odoo_db,
            username=settings.odoo_username,
            password=settings.odoo_password
        )

    def find_or_create_partner(self, order: ShopifyOrder) -> int:
        """
        Busca o crea un cliente (res.partner) en Odoo desde datos de Shopify.

        Args:
            order: Pedido de Shopify

        Returns:
            ID del partner en Odoo
        """
        customer = order.customer
        billing_address = order.billing_address
        shipping_address = order.shipping_address

        # Extraer datos de facturación chilenos
        billing_info = ChileanBillingParser.parse_billing_info(
            order.note,
            order.note_attributes
        )

        # Construir criterios de búsqueda
        search_domain = []

        # Buscar por email
        if customer and customer.email:
            search_domain.append(('email', '=', customer.email))

        # Buscar por RUT (si existe y es válido)
        if billing_info['rut'] and ChileanBillingParser.validate_rut(billing_info['rut']):
            search_domain.append('|')
            search_domain.append(('vat', '=', billing_info['rut']))

        # Buscar por teléfono
        if customer and customer.phone:
            search_domain.append('|')
            search_domain.append(('phone', '=', customer.phone))
        elif billing_address and billing_address.phone:
            search_domain.append('|')
            search_domain.append(('phone', '=', billing_address.phone))

        # Buscar partner existente
        partner_ids = self.client.search('res.partner', search_domain, limit=1)

        if partner_ids:
            partner_id = partner_ids[0]
            logger.info(f"Found existing partner: {partner_id}")

            # Actualizar datos si es necesario
            self._update_partner(partner_id, order, billing_info)

            return partner_id

        # Crear nuevo partner
        return self._create_partner(order, billing_info)

    def _create_partner(self, order: ShopifyOrder, billing_info: Dict[str, Optional[str]]) -> int:
        """
        Crea un nuevo partner en Odoo.

        Args:
            order: Pedido de Shopify
            billing_info: Información de facturación chilena

        Returns:
            ID del partner creado
        """
        customer = order.customer
        shipping_address = order.shipping_address or order.billing_address
        billing_address = order.billing_address

        # Nombre del cliente
        name = billing_info.get('razon_social')
        if not name and customer:
            if customer.default_address and customer.default_address.name:
                name = customer.default_address.name
            elif customer.first_name or customer.last_name:
                name = f"{customer.first_name or ''} {customer.last_name or ''}".strip()
        if not name and shipping_address:
            name = shipping_address.name
        if not name:
            name = order.email or f"Customer {order.id}"

        # Datos del partner
        partner_vals = {
            'name': name,
            'email': order.email or (customer.email if customer else None),
            'phone': (customer.phone if customer else None) or
                    (billing_address.phone if billing_address else None),
            'customer_rank': 1,  # Marcar como cliente
            'company_type': 'company' if billing_info.get('razon_social') else 'person',
        }

        # RUT (campo vat en Odoo para Chile)
        if billing_info.get('rut') and ChileanBillingParser.validate_rut(billing_info['rut']):
            partner_vals['vat'] = billing_info['rut']

        # Giro (campo comment)
        if billing_info.get('giro'):
            partner_vals['comment'] = f"Giro: {billing_info['giro']}"

        # Dirección
        if shipping_address:
            country_id = self._get_country_id(shipping_address.country_code)
            state_id = self._get_state_id(
                shipping_address.province,
                shipping_address.province_code,
                country_id
            )

            partner_vals.update({
                'street': shipping_address.address1,
                'street2': shipping_address.address2,
                'city': shipping_address.city,
                'zip': shipping_address.zip,
                'country_id': country_id,
                'state_id': state_id,
            })

        try:
            partner_id = self.client.create('res.partner', partner_vals)
            logger.info(f"Created new partner: {partner_id} - {name}")
            return partner_id
        except Exception as e:
            logger.error(f"Error creating partner: {e}")
            raise

    def _update_partner(
        self,
        partner_id: int,
        order: ShopifyOrder,
        billing_info: Dict[str, Optional[str]]
    ):
        """
        Actualiza un partner existente con nuevos datos.

        Args:
            partner_id: ID del partner en Odoo
            order: Pedido de Shopify
            billing_info: Información de facturación chilena
        """
        update_vals = {}

        # Actualizar RUT si no existe
        if billing_info.get('rut') and ChileanBillingParser.validate_rut(billing_info['rut']):
            partner_data = self.client.read('res.partner', [partner_id], fields=['vat'])
            if partner_data and not partner_data[0].get('vat'):
                update_vals['vat'] = billing_info['rut']

        if update_vals:
            self.client.write('res.partner', [partner_id], update_vals)
            logger.info(f"Updated partner {partner_id}")

    def _get_country_id(self, country_code: Optional[str]) -> Optional[int]:
        """
        Obtiene el ID del país en Odoo.

        Args:
            country_code: Código ISO del país (ej: 'CL', 'US')

        Returns:
            ID del país en Odoo o None
        """
        if not country_code:
            country_code = settings.default_country_code

        country_ids = self.client.search(
            'res.country',
            [('code', '=', country_code.upper())],
            limit=1
        )

        return country_ids[0] if country_ids else None

    def _get_state_id(
        self,
        state_name: Optional[str],
        state_code: Optional[str],
        country_id: Optional[int]
    ) -> Optional[int]:
        """
        Obtiene el ID del estado/provincia en Odoo.

        Args:
            state_name: Nombre del estado
            state_code: Código del estado
            country_id: ID del país en Odoo

        Returns:
            ID del estado en Odoo o None
        """
        if not (state_name or state_code) or not country_id:
            return None

        search_domain = [('country_id', '=', country_id)]

        if state_code:
            search_domain.append(('code', '=', state_code.upper()))
        elif state_name:
            search_domain.append(('name', 'ilike', state_name))

        state_ids = self.client.search('res.country.state', search_domain, limit=1)

        return state_ids[0] if state_ids else None

    def find_product_by_sku(self, sku: str) -> Optional[int]:
        """
        Busca un producto en Odoo por su SKU (default_code).

        Args:
            sku: SKU del producto

        Returns:
            ID del producto en Odoo o None si no existe
        """
        if not sku:
            return None

        product_ids = self.client.search(
            'product.product',
            [('default_code', '=', sku)],
            limit=1
        )

        return product_ids[0] if product_ids else None

    def create_sale_order(self, order: ShopifyOrder, partner_id: int) -> int:
        """
        Crea un pedido de venta (sale.order) en Odoo desde Shopify.

        Args:
            order: Pedido de Shopify
            partner_id: ID del cliente en Odoo

        Returns:
            ID del pedido creado en Odoo
        """
        # Convertir fecha a timezone de Chile
        order_date = order.created_at
        if order_date.tzinfo is None:
            order_date = pytz.utc.localize(order_date)
        chile_tz = pytz.timezone(settings.default_timezone)
        order_date = order_date.astimezone(chile_tz)

        # Datos del pedido
        order_vals = {
            'partner_id': partner_id,
            'date_order': order_date.strftime('%Y-%m-%d %H:%M:%S'),
            'client_order_ref': order.name,  # Número de orden de Shopify
            'note': order.note,
            'state': 'draft',
        }

        # Mapear financial_status a términos de pago (si aplica)
        if order.financial_status == 'paid':
            # Buscar término de pago "Inmediato" o "Pago anticipado"
            payment_term_ids = self.client.search(
                'account.payment.term',
                [('name', 'ilike', 'inmediato')],
                limit=1
            )
            if payment_term_ids:
                order_vals['payment_term_id'] = payment_term_ids[0]

        try:
            # Crear pedido
            sale_order_id = self.client.create('sale.order', order_vals)
            logger.info(f"Created sale order: {sale_order_id} for Shopify order {order.name}")

            # Crear líneas de pedido
            self._create_order_lines(sale_order_id, order)

            # Agregar información de envío en nota interna
            if order.shipping_lines:
                shipping_note = f"\n\nEnvío: {order.shipping_lines[0].title}"
                if order.fulfillments and order.fulfillments[0].tracking_number:
                    shipping_note += f"\nTracking: {order.fulfillments[0].tracking_number}"

                self.client.write(
                    'sale.order',
                    [sale_order_id],
                    {'note': (order.note or '') + shipping_note}
                )

            return sale_order_id

        except Exception as e:
            logger.error(f"Error creating sale order: {e}")
            raise

    def _create_order_lines(self, sale_order_id: int, order: ShopifyOrder):
        """
        Crea las líneas de pedido (sale.order.line) en Odoo.

        Args:
            sale_order_id: ID del pedido en Odoo
            order: Pedido de Shopify
        """
        for item in order.line_items:
            # Buscar producto por SKU
            product_id = self.find_product_by_sku(item.sku)

            if not product_id:
                # Producto no encontrado - enviar alerta
                logger.warning(f"Product not found: SKU {item.sku} - {item.title}")
                email_service.send_product_not_found_alert(
                    order.name,
                    item.sku or 'N/A',
                    item.title
                )
                # Saltar este producto y continuar con los demás
                continue

            # Calcular descuento
            discount = 0.0
            if item.discount_allocations:
                total_discount = sum(float(d.amount) for d in item.discount_allocations)
                item_subtotal = float(item.price) * item.quantity
                if item_subtotal > 0:
                    discount = (total_discount / item_subtotal) * 100

            # Crear línea de pedido
            line_vals = {
                'order_id': sale_order_id,
                'product_id': product_id,
                'product_uom_qty': item.quantity,
                'price_unit': float(item.price),
                'discount': discount,
                'name': item.title,
            }

            # Agregar impuestos si aplica
            # En Chile, generalmente usamos un solo impuesto (IVA 19%)
            if item.tax_lines:
                tax_ids = self.client.search(
                    'account.tax',
                    [('type_tax_use', '=', 'sale'), ('amount', '=', 19)],
                    limit=1
                )
                if tax_ids:
                    line_vals['tax_id'] = [(6, 0, tax_ids)]

            try:
                self.client.create('sale.order.line', line_vals)
                logger.info(f"Created order line for product {product_id}")
            except Exception as e:
                logger.error(f"Error creating order line: {e}")
                raise

    def update_sale_order(self, shopify_order_name: str, order: ShopifyOrder) -> Optional[int]:
        """
        Actualiza un pedido existente en Odoo.

        Args:
            shopify_order_name: Número de orden de Shopify
            order: Pedido actualizado de Shopify

        Returns:
            ID del pedido en Odoo o None si no existe
        """
        # Buscar pedido por client_order_ref
        order_ids = self.client.search(
            'sale.order',
            [('client_order_ref', '=', shopify_order_name)],
            limit=1
        )

        if not order_ids:
            logger.warning(f"Sale order not found for Shopify order {shopify_order_name}")
            return None

        sale_order_id = order_ids[0]

        # Actualizar estado según financial_status
        update_vals = {}

        if order.financial_status == 'paid':
            # Marcar como pagado si aplica
            update_vals['note'] = (order.note or '') + f"\n\nPago confirmado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        if order.cancelled_at:
            # Cancelar pedido
            try:
                self.client.call_method('sale.order', 'action_cancel', [sale_order_id])
                logger.info(f"Cancelled sale order {sale_order_id}")
            except Exception as e:
                logger.error(f"Error cancelling order: {e}")

        if update_vals:
            self.client.write('sale.order', [sale_order_id], update_vals)
            logger.info(f"Updated sale order {sale_order_id}")

        return sale_order_id


# Instancia global del servicio
odoo_service = OdooService()
