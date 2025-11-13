"""Aplicación principal FastAPI para Shopify-Odoo Connector."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import webhooks

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('shopify-odoo-connector.log')
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Eventos de inicio y cierre de la aplicación."""
    # Startup
    logger.info("Starting Shopify-Odoo Connector")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Odoo URL: {settings.odoo_url}")

    # Verificar conexión a Odoo
    try:
        from app.services.odoo import odoo_service
        logger.info("Odoo connection established successfully")
    except Exception as e:
        logger.error(f"Failed to connect to Odoo: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down Shopify-Odoo Connector")


# Crear aplicación FastAPI
app = FastAPI(
    title="Shopify-Odoo Connector",
    description="Sistema de sincronización automática mediante webhooks entre Shopify y Odoo v17",
    version="1.0.0",
    lifespan=lifespan
)

# Configurar CORS (ajustar según necesidades)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir routers
app.include_router(webhooks.router)


@app.get("/")
async def root():
    """Endpoint raíz."""
    return {
        "service": "Shopify-Odoo Connector",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "webhooks": {
                "orders_create": "/webhooks/shopify/orders/create",
                "orders_update": "/webhooks/shopify/orders/update",
                "orders_paid": "/webhooks/shopify/orders/paid",
            },
            "health": "/webhooks/health"
        }
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development"
    )
