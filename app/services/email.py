"""Servicio de alertas por email."""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import logging
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)


class EmailAlertService:
    """Servicio para enviar alertas por correo electrónico."""

    def __init__(self):
        """Inicializa el servicio de email."""
        self.smtp_host = settings.smtp_host
        self.smtp_port = settings.smtp_port
        self.smtp_username = settings.smtp_username
        self.smtp_password = settings.smtp_password
        self.from_email = settings.from_email
        self.alert_email = settings.alert_email

    def send_alert(
        self,
        subject: str,
        message: str,
        html_message: Optional[str] = None,
        priority: str = "normal"
    ) -> bool:
        """
        Envía una alerta por email.

        Args:
            subject: Asunto del email
            message: Mensaje en texto plano
            html_message: Mensaje en HTML (opcional)
            priority: Prioridad del email (normal, high)

        Returns:
            True si el email se envió correctamente, False en caso contrario
        """
        try:
            # Crear mensaje
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"[Shopify-Odoo Alert] {subject}"
            msg['From'] = self.from_email
            msg['To'] = self.alert_email
            msg['Date'] = datetime.now().strftime("%a, %d %b %Y %H:%M:%S %z")

            if priority == "high":
                msg['X-Priority'] = '1'
                msg['Importance'] = 'high'

            # Agregar contenido
            msg.attach(MIMEText(message, 'plain', 'utf-8'))
            if html_message:
                msg.attach(MIMEText(html_message, 'html', 'utf-8'))

            # Enviar email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)

            logger.info(f"Email alert sent: {subject}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False

    def send_webhook_failed_alert(
        self,
        webhook_topic: str,
        order_name: str,
        error_message: str,
        order_data: Optional[dict] = None
    ):
        """
        Envía alerta de webhook fallido.

        Args:
            webhook_topic: Tipo de webhook (orders/create, orders/update, etc)
            order_name: Número de orden de Shopify
            error_message: Mensaje de error
            order_data: Datos del pedido (opcional)
        """
        subject = f"Webhook Failed: {webhook_topic} - Order {order_name}"

        message = f"""
Webhook Processing Failed
========================

Topic: {webhook_topic}
Order: {order_name}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Error:
{error_message}

Please check the logs and Odoo system for more details.
"""

        html_message = f"""
<html>
<body>
    <h2 style="color: #d9534f;">⚠️ Webhook Processing Failed</h2>

    <table style="border-collapse: collapse; margin: 20px 0;">
        <tr>
            <td style="padding: 8px; font-weight: bold;">Topic:</td>
            <td style="padding: 8px;">{webhook_topic}</td>
        </tr>
        <tr>
            <td style="padding: 8px; font-weight: bold;">Order:</td>
            <td style="padding: 8px;">{order_name}</td>
        </tr>
        <tr>
            <td style="padding: 8px; font-weight: bold;">Time:</td>
            <td style="padding: 8px;">{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</td>
        </tr>
    </table>

    <h3>Error Details:</h3>
    <pre style="background-color: #f5f5f5; padding: 10px; border-radius: 4px;">{error_message}</pre>

    <p style="color: #666; font-size: 12px;">
        Please check the application logs and Odoo system for more details.
    </p>
</body>
</html>
"""

        self.send_alert(subject, message, html_message, priority="high")

    def send_product_not_found_alert(
        self,
        order_name: str,
        sku: str,
        product_title: str
    ):
        """
        Envía alerta cuando no se encuentra un producto en Odoo.

        Args:
            order_name: Número de orden de Shopify
            sku: SKU del producto no encontrado
            product_title: Título del producto
        """
        subject = f"Product Not Found in Odoo - Order {order_name}"

        message = f"""
Product Not Found in Odoo
=========================

Order: {order_name}
SKU: {sku}
Product: {product_title}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Action Required:
Please create this product in Odoo with the SKU: {sku}
Or map the Shopify product to an existing Odoo product.
"""

        html_message = f"""
<html>
<body>
    <h2 style="color: #f0ad4e;">⚠️ Product Not Found in Odoo</h2>

    <table style="border-collapse: collapse; margin: 20px 0;">
        <tr>
            <td style="padding: 8px; font-weight: bold;">Order:</td>
            <td style="padding: 8px;">{order_name}</td>
        </tr>
        <tr>
            <td style="padding: 8px; font-weight: bold;">SKU:</td>
            <td style="padding: 8px;"><code>{sku}</code></td>
        </tr>
        <tr>
            <td style="padding: 8px; font-weight: bold;">Product:</td>
            <td style="padding: 8px;">{product_title}</td>
        </tr>
        <tr>
            <td style="padding: 8px; font-weight: bold;">Time:</td>
            <td style="padding: 8px;">{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</td>
        </tr>
    </table>

    <h3>Action Required:</h3>
    <ul>
        <li>Create this product in Odoo with SKU: <code>{sku}</code></li>
        <li>Or map the Shopify product to an existing Odoo product</li>
    </ul>

    <p style="color: #666; font-size: 12px;">
        The order processing has been paused until this product is available in Odoo.
    </p>
</body>
</html>
"""

        self.send_alert(subject, message, html_message, priority="high")


# Instancia global del servicio
email_service = EmailAlertService()
