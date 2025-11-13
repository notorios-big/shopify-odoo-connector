"""Validadores de seguridad para webhooks."""
import hmac
import hashlib
import base64
from typing import Optional


class ShopifyWebhookValidator:
    """Validador de webhooks de Shopify usando HMAC."""

    def __init__(self, webhook_secret: str):
        """
        Inicializa el validador.

        Args:
            webhook_secret: Secret key de Shopify para validar webhooks
        """
        self.webhook_secret = webhook_secret.encode('utf-8')

    def validate_hmac(self, body: bytes, hmac_header: Optional[str]) -> bool:
        """
        Valida la firma HMAC de un webhook de Shopify.

        Args:
            body: Cuerpo del request en bytes
            hmac_header: Header 'X-Shopify-Hmac-SHA256' del request

        Returns:
            True si la firma es válida, False en caso contrario
        """
        if not hmac_header:
            return False

        # Calcular HMAC
        calculated_hmac = hmac.new(
            self.webhook_secret,
            body,
            hashlib.sha256
        ).digest()

        # Codificar en base64
        calculated_hmac_base64 = base64.b64encode(calculated_hmac).decode('utf-8')

        # Comparar de forma segura (previene timing attacks)
        return hmac.compare_digest(calculated_hmac_base64, hmac_header)

    @staticmethod
    def verify_shop_domain(shop_domain: Optional[str]) -> bool:
        """
        Verifica que el dominio de la tienda sea válido.

        Args:
            shop_domain: Header 'X-Shopify-Shop-Domain' del request

        Returns:
            True si el dominio es válido
        """
        if not shop_domain:
            return False

        # Verificar que termine en .myshopify.com
        return shop_domain.endswith('.myshopify.com')
