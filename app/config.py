"""Configuración de la aplicación."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación desde variables de entorno."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Servidor
    host: str = "0.0.0.0"
    port: int = 8000
    environment: str = "production"

    # Odoo v17
    odoo_url: str
    odoo_db: str
    odoo_username: str
    odoo_password: str

    # Shopify
    shopify_webhook_secret: str

    # Email (alertas)
    smtp_host: str
    smtp_port: int = 587
    smtp_username: str
    smtp_password: str
    alert_email: str
    from_email: str

    # Regional Chile
    default_country_code: str = "CL"
    default_timezone: str = "America/Santiago"


# Instancia global de configuración
settings = Settings()
