"""Servicio para procesar webhooks de Shopify."""
import logging
from typing import Dict, Any

from app.models.shopify import ShopifyOrder
from app.services.odoo import odoo_service
from app.services.email import email_service

logger = logging.getLogger(__name__)


class ShopifyWebhookProcessor:
    """Procesador de webhooks de Shopify."""

    def process_order_create(self, order: ShopifyOrder) -> Dict[str, Any]:
        """
        Procesa el webhook orders/create de Shopify.

        Args:
            order: Pedido de Shopify

        Returns:
            Dict con resultado del procesamiento
        """
        try:
            logger.info(f"Processing orders/create for order {order.name}")

            # Validar que no sea un pedido de prueba
            if order.test:
                logger.info(f"Skipping test order {order.name}")
                return {
                    'success': True,
                    'message': 'Test order skipped',
                    'order_name': order.name
                }

            # Buscar o crear cliente
            partner_id = odoo_service.find_or_create_partner(order)

            # Crear pedido de venta
            sale_order_id = odoo_service.create_sale_order(order, partner_id)

            logger.info(f"Successfully created sale order {sale_order_id} for Shopify order {order.name}")

            return {
                'success': True,
                'message': 'Order created successfully',
                'order_name': order.name,
                'odoo_sale_order_id': sale_order_id,
                'odoo_partner_id': partner_id
            }

        except Exception as e:
            logger.error(f"Error processing orders/create for {order.name}: {e}")

            # Enviar alerta por email
            email_service.send_webhook_failed_alert(
                webhook_topic='orders/create',
                order_name=order.name,
                error_message=str(e)
            )

            return {
                'success': False,
                'message': str(e),
                'order_name': order.name
            }

    def process_order_update(self, order: ShopifyOrder) -> Dict[str, Any]:
        """
        Procesa el webhook orders/update de Shopify.

        Args:
            order: Pedido actualizado de Shopify

        Returns:
            Dict con resultado del procesamiento
        """
        try:
            logger.info(f"Processing orders/update for order {order.name}")

            # Validar que no sea un pedido de prueba
            if order.test:
                logger.info(f"Skipping test order {order.name}")
                return {
                    'success': True,
                    'message': 'Test order skipped',
                    'order_name': order.name
                }

            # Intentar actualizar pedido existente
            sale_order_id = odoo_service.update_sale_order(order.name, order)

            if not sale_order_id:
                # Si no existe, crearlo
                logger.info(f"Order {order.name} not found in Odoo, creating new one")
                partner_id = odoo_service.find_or_create_partner(order)
                sale_order_id = odoo_service.create_sale_order(order, partner_id)

            logger.info(f"Successfully updated/created sale order {sale_order_id} for Shopify order {order.name}")

            return {
                'success': True,
                'message': 'Order updated successfully',
                'order_name': order.name,
                'odoo_sale_order_id': sale_order_id
            }

        except Exception as e:
            logger.error(f"Error processing orders/update for {order.name}: {e}")

            # Enviar alerta por email
            email_service.send_webhook_failed_alert(
                webhook_topic='orders/update',
                order_name=order.name,
                error_message=str(e)
            )

            return {
                'success': False,
                'message': str(e),
                'order_name': order.name
            }

    def process_order_paid(self, order: ShopifyOrder) -> Dict[str, Any]:
        """
        Procesa el webhook orders/paid de Shopify.

        Args:
            order: Pedido pagado de Shopify

        Returns:
            Dict con resultado del procesamiento
        """
        try:
            logger.info(f"Processing orders/paid for order {order.name}")

            # Validar que no sea un pedido de prueba
            if order.test:
                logger.info(f"Skipping test order {order.name}")
                return {
                    'success': True,
                    'message': 'Test order skipped',
                    'order_name': order.name
                }

            # Buscar el pedido en Odoo
            order_ids = odoo_service.client.search(
                'sale.order',
                [('client_order_ref', '=', order.name)],
                limit=1
            )

            if not order_ids:
                # Si no existe, crearlo
                logger.info(f"Order {order.name} not found in Odoo, creating new one")
                partner_id = odoo_service.find_or_create_partner(order)
                sale_order_id = odoo_service.create_sale_order(order, partner_id)
            else:
                sale_order_id = order_ids[0]

                # Actualizar estado de pago
                payment_note = f"\n\n✓ Pago confirmado en Shopify\nGateway: {', '.join(order.payment_gateway_names)}"
                odoo_service.client.write(
                    'sale.order',
                    [sale_order_id],
                    {'note': (order.note or '') + payment_note}
                )

                # Confirmar el pedido automáticamente (opcional)
                try:
                    odoo_service.client.call_method('sale.order', 'action_confirm', [sale_order_id])
                    logger.info(f"Confirmed sale order {sale_order_id}")
                except Exception as confirm_error:
                    logger.warning(f"Could not auto-confirm order: {confirm_error}")

            logger.info(f"Successfully processed payment for order {order.name}")

            return {
                'success': True,
                'message': 'Payment processed successfully',
                'order_name': order.name,
                'odoo_sale_order_id': sale_order_id
            }

        except Exception as e:
            logger.error(f"Error processing orders/paid for {order.name}: {e}")

            # Enviar alerta por email
            email_service.send_webhook_failed_alert(
                webhook_topic='orders/paid',
                order_name=order.name,
                error_message=str(e)
            )

            return {
                'success': False,
                'message': str(e),
                'order_name': order.name
            }


# Instancia global del procesador
webhook_processor = ShopifyWebhookProcessor()
