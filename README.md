# Shopify-Odoo Connector

Sistema de sincronización automática mediante webhooks que captura pedidos de Shopify y los registra en Odoo v17 con toda su información completa (productos, cliente, envío, pagos).

## Características

- **Webhooks de Shopify**: Soporta `orders/create`, `orders/update`, y `orders/paid`
- **Validación HMAC**: Seguridad mediante validación de firma HMAC SHA-256
- **Conexión a Odoo v17**: Integración mediante XML-RPC
- **Mapeo completo de datos**:
  - Clientes (res.partner) con identificación por email, teléfono y RUT
  - Pedidos de venta (sale.order)
  - Líneas de pedido (sale.order.line)
  - Direcciones de envío y facturación
  - Impuestos (IVA 19% Chile)
- **Datos de facturación chilenos**: Parser automático de RUT, Giro y Razón Social
- **Sistema de alertas**: Notificaciones por email para webhooks fallidos y productos no encontrados
- **Procesamiento asíncrono**: Background tasks para respuesta rápida a Shopify
- **Biblioteca reutilizable**: Cliente Odoo XML-RPC centralizado en `libraries/odoo_connector`

## Documentación Adicional

- **[Guía de Configuración de Webhooks en Shopify](SHOPIFY_WEBHOOK_SETUP.md)** - Tutorial paso a paso con capturas de pantalla
- **[Biblioteca Odoo Connector](libraries/README.md)** - Documentación del cliente XML-RPC reutilizable

## Requisitos

- Python 3.11+
- Poetry
- Odoo v17
- Cuenta de Shopify con acceso a webhooks

## Instalación

### 1. Clonar el repositorio

```bash
git clone <repository-url>
cd shopify-odoo-connector
```

### 2. Instalar dependencias con Poetry

```bash
# Instalar Poetry si no lo tienes
curl -sSL https://install.python-poetry.org | python3 -

# Instalar dependencias del proyecto
poetry install
```

### 3. Configurar variables de entorno

```bash
# Copiar el archivo de ejemplo
cp .env.example .env

# Editar el archivo .env con tus credenciales
nano .env
```

Variables requeridas:

```env
# Odoo v17
ODOO_URL=https://your-odoo-instance.com
ODOO_DB=your_database_name
ODOO_USERNAME=admin
ODOO_PASSWORD=your_password_or_api_key

# Shopify
SHOPIFY_WEBHOOK_SECRET=your_shopify_webhook_secret_key

# Email (para alertas)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
ALERT_EMAIL=picking@spacionatural.cl
FROM_EMAIL=alerts@yourdomain.com
```

### 4. Ejecutar en desarrollo

```bash
poetry run python -m app.main
```

O con uvicorn directamente:

```bash
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Despliegue en Compute Engine (Producción)

### 1. Copiar el proyecto al servidor

```bash
# En el servidor
sudo mkdir -p /opt/shopify-odoo-connector
sudo chown $USER:$USER /opt/shopify-odoo-connector

# Copiar archivos (desde tu máquina local)
scp -r ./* user@your-server:/opt/shopify-odoo-connector/
```

### 2. Instalar dependencias en el servidor

```bash
cd /opt/shopify-odoo-connector
poetry install --no-dev
```

### 3. Configurar systemd service

```bash
# Crear directorio para logs
sudo mkdir -p /var/log/shopify-odoo-connector
sudo chown www-data:www-data /var/log/shopify-odoo-connector

# Copiar el archivo de servicio
sudo cp shopify-odoo-connector.service /etc/systemd/system/

# Recargar systemd
sudo systemctl daemon-reload

# Habilitar el servicio
sudo systemctl enable shopify-odoo-connector

# Iniciar el servicio
sudo systemctl start shopify-odoo-connector

# Ver el estado
sudo systemctl status shopify-odoo-connector
```

### 4. Ver logs

```bash
# Logs del servicio
sudo journalctl -u shopify-odoo-connector -f

# Logs de la aplicación
tail -f /var/log/shopify-odoo-connector/access.log
tail -f /var/log/shopify-odoo-connector/error.log
```

### 5. Configurar nginx (opcional, recomendado)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Configuración de Webhooks en Shopify

### 1. Acceder a la configuración de webhooks

1. Ve a tu panel de administración de Shopify
2. Settings → Notifications → Webhooks

### 2. Crear webhooks

Crea los siguientes webhooks:

#### orders/create

- **Event**: Order creation
- **Format**: JSON
- **URL**: `https://your-domain.com/webhooks/shopify/orders/create`
- **Webhook API version**: Latest

#### orders/update

- **Event**: Order update
- **Format**: JSON
- **URL**: `https://your-domain.com/webhooks/shopify/orders/update`
- **Webhook API version**: Latest

#### orders/paid

- **Event**: Order payment
- **Format**: JSON
- **URL**: `https://your-domain.com/webhooks/shopify/orders/paid`
- **Webhook API version**: Latest

### 3. Obtener el Webhook Secret

1. Ve a Settings → Notifications → Webhooks
2. Copia el "Webhook secret key" (aparece al final de la página)
3. Añádelo a tu `.env` como `SHOPIFY_WEBHOOK_SECRET`

## Mapeo de Datos

### Cliente (Shopify → Odoo res.partner)

| Shopify | Odoo |
|---------|------|
| customer.email | email |
| customer.phone o billing_address.phone | phone |
| customer.default_address.name | name |
| shipping_address.address1 | street |
| shipping_address.address2 | street2 |
| shipping_address.city | city |
| shipping_address.zip | zip |
| shipping_address.province | state_id |
| shipping_address.country_code | country_id |
| note (RUT parseado) | vat |

### Pedido (Shopify → Odoo sale.order)

| Shopify | Odoo |
|---------|------|
| partner_id | cliente creado/encontrado |
| created_at | date_order |
| name | client_order_ref |
| note | note |
| financial_status | payment_term_id |
| shipping_lines[0].code | carrier_id |

### Líneas de Pedido (Shopify → Odoo sale.order.line)

| Shopify | Odoo |
|---------|------|
| SKU (buscar por default_code) | product_id |
| quantity | product_uom_qty |
| price | price_unit |
| discount_allocations | discount |
| tax_lines | tax_id |

### Datos de Facturación Chilenos

El sistema extrae automáticamente de las notas del pedido:

- **RUT**: Validado con algoritmo módulo 11
- **Giro**: Campo custom o nota
- **Razón Social**: Usado como nombre del partner si existe

Ejemplo de nota en Shopify:

```
RUT: 12.345.678-9
Razón Social: Empresa Ejemplo SpA
Giro: Comercio al por menor
```

## API Endpoints

### Webhooks

- `POST /webhooks/shopify/orders/create` - Crear pedido
- `POST /webhooks/shopify/orders/update` - Actualizar pedido
- `POST /webhooks/shopify/orders/paid` - Marcar como pagado

### Utilidades

- `GET /` - Información del servicio y endpoints disponibles
- `GET /webhooks/health` - Health check

## Sistema de Alertas

El sistema envía alertas por email automáticamente en los siguientes casos:

### 1. Webhook Fallido

Se envía cuando ocurre un error al procesar un webhook:

- Topic del webhook
- Número de orden
- Mensaje de error detallado
- Timestamp

### 2. Producto No Encontrado

Se envía cuando un SKU de Shopify no existe en Odoo:

- Número de orden
- SKU del producto
- Título del producto
- Acción requerida

Todas las alertas se envían a: `picking@spacionatural.cl`

## Logging

Los logs se guardan en:

- **Aplicación**: `shopify-odoo-connector.log`
- **Systemd access**: `/var/log/shopify-odoo-connector/access.log`
- **Systemd error**: `/var/log/shopify-odoo-connector/error.log`

Niveles de log:

- `INFO`: Operaciones normales (creación/actualización de pedidos)
- `WARNING`: Situaciones anómalas (productos no encontrados, pedidos de prueba)
- `ERROR`: Errores que impiden el procesamiento

## Desarrollo

### Ejecutar tests

```bash
poetry run pytest
```

### Formatear código

```bash
poetry run black app/
```

### Linting

```bash
poetry run ruff check app/
```

## Solución de Problemas

### Error: "Authentication failed" (Odoo)

- Verifica las credenciales en `.env`
- Asegúrate de que el usuario tenga permisos en Odoo
- Verifica que la URL de Odoo sea correcta (debe incluir protocolo https://)

### Error: "Invalid HMAC signature"

- Verifica que `SHOPIFY_WEBHOOK_SECRET` sea correcto
- Asegúrate de copiar el secret key completo desde Shopify

### Productos no se crean en Odoo

- Verifica que el SKU en Shopify coincida con `default_code` en Odoo
- Revisa los logs para ver errores específicos
- Verifica que recibiste el email de alerta

### Email de alertas no se envía

- Verifica las credenciales SMTP en `.env`
- Si usas Gmail, asegúrate de usar una "App Password"
- Verifica que el puerto SMTP sea correcto (587 para TLS)

## Seguridad

- **HMAC**: Todas las peticiones de Shopify son validadas con HMAC SHA-256
- **HTTPS**: Usa siempre HTTPS en producción
- **Variables de entorno**: Nunca commitees el archivo `.env`
- **Permisos**: El servicio corre como usuario `www-data` con privilegios limitados

## Licencia

MIT

## Soporte

Para reportar bugs o solicitar features, contacta a: `picking@spacionatural.cl`
