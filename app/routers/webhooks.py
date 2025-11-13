"""Endpoints para webhooks de Shopify."""
from fastapi import APIRouter, Request, HTTPException, Header, BackgroundTasks
from typing import Optional
import logging
import json

from app.models.shopify import ShopifyOrder
from app.services.shopify import webhook_processor
from app.utils.validators import ShopifyWebhookValidator
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

# Instancia del validador
validator = ShopifyWebhookValidator(settings.shopify_webhook_secret)


@router.post("/shopify/orders/create")
async def orders_create_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_shopify_hmac_sha256: Optional[str] = Header(None),
    x_shopify_shop_domain: Optional[str] = Header(None),
    x_shopify_topic: Optional[str] = Header(None),
):
    """
    Webhook para orders/create de Shopify.

    Este endpoint recibe notificaciones cuando se crea un nuevo pedido en Shopify.
    """
    # Leer el cuerpo del request
    body = await request.body()

    # Validar firma HMAC
    if not validator.validate_hmac(body, x_shopify_hmac_sha256):
        logger.warning(f"Invalid HMAC signature from {x_shopify_shop_domain}")
        raise HTTPException(status_code=401, detail="Invalid HMAC signature")

    # Validar dominio de la tienda (opcional pero recomendado)
    if not validator.verify_shop_domain(x_shopify_shop_domain):
        logger.warning(f"Invalid shop domain: {x_shopify_shop_domain}")
        raise HTTPException(status_code=401, detail="Invalid shop domain")

    # Parsear JSON
    try:
        order_data = json.loads(body.decode('utf-8'))
        order = ShopifyOrder(**order_data)
    except Exception as e:
        logger.error(f"Error parsing webhook payload: {e}")
        raise HTTPException(status_code=400, detail="Invalid payload")

    # Procesar en background para responder rápido a Shopify
    background_tasks.add_task(webhook_processor.process_order_create, order)

    # Responder inmediatamente con 200 OK
    return {
        "status": "received",
        "topic": x_shopify_topic,
        "order": order.name
    }


@router.post("/shopify/orders/update")
async def orders_update_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_shopify_hmac_sha256: Optional[str] = Header(None),
    x_shopify_shop_domain: Optional[str] = Header(None),
    x_shopify_topic: Optional[str] = Header(None),
):
    """
    Webhook para orders/update de Shopify.

    Este endpoint recibe notificaciones cuando se actualiza un pedido en Shopify.
    """
    # Leer el cuerpo del request
    body = await request.body()

    # Validar firma HMAC
    if not validator.validate_hmac(body, x_shopify_hmac_sha256):
        logger.warning(f"Invalid HMAC signature from {x_shopify_shop_domain}")
        raise HTTPException(status_code=401, detail="Invalid HMAC signature")

    # Validar dominio de la tienda
    if not validator.verify_shop_domain(x_shopify_shop_domain):
        logger.warning(f"Invalid shop domain: {x_shopify_shop_domain}")
        raise HTTPException(status_code=401, detail="Invalid shop domain")

    # Parsear JSON
    try:
        order_data = json.loads(body.decode('utf-8'))
        order = ShopifyOrder(**order_data)
    except Exception as e:
        logger.error(f"Error parsing webhook payload: {e}")
        raise HTTPException(status_code=400, detail="Invalid payload")

    # Procesar en background
    background_tasks.add_task(webhook_processor.process_order_update, order)

    # Responder inmediatamente
    return {
        "status": "received",
        "topic": x_shopify_topic,
        "order": order.name
    }


@router.post("/shopify/orders/paid")
async def orders_paid_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_shopify_hmac_sha256: Optional[str] = Header(None),
    x_shopify_shop_domain: Optional[str] = Header(None),
    x_shopify_topic: Optional[str] = Header(None),
):
    """
    Webhook para orders/paid de Shopify.

    Este endpoint recibe notificaciones cuando se confirma el pago de un pedido en Shopify.
    """
    # Leer el cuerpo del request
    body = await request.body()

    # Validar firma HMAC
    if not validator.validate_hmac(body, x_shopify_hmac_sha256):
        logger.warning(f"Invalid HMAC signature from {x_shopify_shop_domain}")
        raise HTTPException(status_code=401, detail="Invalid HMAC signature")

    # Validar dominio de la tienda
    if not validator.verify_shop_domain(x_shopify_shop_domain):
        logger.warning(f"Invalid shop domain: {x_shopify_shop_domain}")
        raise HTTPException(status_code=401, detail="Invalid shop domain")

    # Parsear JSON
    try:
        order_data = json.loads(body.decode('utf-8'))
        order = ShopifyOrder(**order_data)
    except Exception as e:
        logger.error(f"Error parsing webhook payload: {e}")
        raise HTTPException(status_code=400, detail="Invalid payload")

    # Procesar en background
    background_tasks.add_task(webhook_processor.process_order_paid, order)

    # Responder inmediatamente
    return {
        "status": "received",
        "topic": x_shopify_topic,
        "order": order.name
    }


@router.get("/health")
async def health_check():
    """Endpoint de health check para monitoreo."""
    return {
        "status": "healthy",
        "service": "shopify-odoo-connector"
    }
