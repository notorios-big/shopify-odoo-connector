# Configuración de Webhooks en Shopify

Esta guía te muestra cómo configurar los webhooks en Shopify para que se conecten con tu servidor de sincronización Shopify-Odoo.

## Requisitos Previos

1. Acceso de administrador a tu tienda Shopify
2. Tu servidor con el conector Shopify-Odoo corriendo y accesible desde internet
3. HTTPS habilitado en tu servidor (requerido por Shopify)

## Paso 1: Acceder a la Configuración de Webhooks

1. Inicia sesión en tu panel de administración de Shopify
2. En el menú lateral, ve a **Settings** (Configuración)
3. Selecciona **Notifications** (Notificaciones)
4. Desplázate hasta la sección **Webhooks** (al final de la página)

## Paso 2: Obtener el Webhook Secret

Antes de crear los webhooks, necesitas obtener el **Webhook Secret** para validar las peticiones:

1. En la sección de Webhooks, busca el campo **Webhook secret**
2. Si no existe, Shopify lo generará automáticamente al crear tu primer webhook
3. Copia este valor y agrégalo a tu archivo `.env`:
   ```env
   SHOPIFY_WEBHOOK_SECRET=tu_secret_key_aquí
   ```

## Paso 3: Crear los Webhooks

Necesitas crear **3 webhooks** diferentes para cubrir todos los eventos. Para cada uno:

### Webhook 1: Orders/Create (Creación de Pedidos)

1. Click en **Create webhook**
2. Configuración:
   - **Event**: Selecciona `Order creation` (Creación de pedido)
   - **Format**: `JSON`
   - **URL**: `https://tu-dominio.com/webhooks/shopify/orders/create`
   - **Webhook API version**: Selecciona la versión más reciente (ej: `2024-10`)
3. Click en **Save**

### Webhook 2: Orders/Update (Actualización de Pedidos)

1. Click en **Create webhook**
2. Configuración:
   - **Event**: Selecciona `Order updated` (Pedido actualizado)
   - **Format**: `JSON`
   - **URL**: `https://tu-dominio.com/webhooks/shopify/orders/update`
   - **Webhook API version**: Selecciona la versión más reciente
3. Click en **Save**

### Webhook 3: Orders/Paid (Pedidos Pagados)

1. Click en **Create webhook**
2. Configuración:
   - **Event**: Selecciona `Order payment` (Pago de pedido) o `Order paid`
   - **Format**: `JSON`
   - **URL**: `https://tu-dominio.com/webhooks/shopify/orders/paid`
   - **Webhook API version**: Selecciona la versión más reciente
3. Click en **Save**

## Paso 4: Verificar la Configuración

Después de crear los webhooks, deberías ver algo así:

```
Webhooks (3)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ Order creation → https://tu-dominio.com/webhooks/shopify/orders/create
✓ Order updated → https://tu-dominio.com/webhooks/shopify/orders/update
✓ Order payment → https://tu-dominio.com/webhooks/shopify/orders/paid
```

## Paso 5: Probar los Webhooks

### Opción 1: Crear un Pedido de Prueba

1. En tu tienda Shopify, crea un pedido de prueba (puedes usar el modo de prueba de Shopify)
2. Revisa los logs de tu servidor para verificar que se recibió el webhook
3. Verifica en Odoo que se creó el pedido correctamente

### Opción 2: Usar el Webhook Testing de Shopify

1. En la página de webhooks de Shopify, haz click en el webhook que quieres probar
2. Click en **Send test notification**
3. Shopify enviará un payload de ejemplo a tu servidor
4. Revisa los logs de tu servidor para confirmar la recepción

## Verificar Logs del Servidor

En tu servidor, puedes verificar que los webhooks están llegando:

```bash
# Ver logs en tiempo real
tail -f shopify-odoo-connector.log

# O con systemd
sudo journalctl -u shopify-odoo-connector -f
```

Deberías ver mensajes como:
```
2025-11-13 10:30:15 - app.routers.webhooks - INFO - Processing orders/create for order #1001
2025-11-13 10:30:16 - app.services.odoo - INFO - Created sale order: 123 for Shopify order #1001
```

## Solución de Problemas

### Webhook no se recibe

**Problema**: El webhook se envía desde Shopify pero no llega a tu servidor.

**Soluciones**:
1. Verifica que tu servidor esté accesible desde internet
2. Verifica que uses **HTTPS** (Shopify no envía webhooks a HTTP)
3. Verifica que el puerto esté abierto en tu firewall
4. Prueba la URL manualmente:
   ```bash
   curl -X POST https://tu-dominio.com/webhooks/health
   ```

### Error 401: Invalid HMAC signature

**Problema**: El servidor rechaza el webhook con error 401.

**Soluciones**:
1. Verifica que el `SHOPIFY_WEBHOOK_SECRET` en tu `.env` sea correcto
2. Asegúrate de copiar el secret completo (sin espacios adicionales)
3. Reinicia el servidor después de cambiar el `.env`:
   ```bash
   sudo systemctl restart shopify-odoo-connector
   ```

### Webhook se recibe pero falla el procesamiento

**Problema**: El webhook llega pero no se crea el pedido en Odoo.

**Soluciones**:
1. Revisa los logs detallados:
   ```bash
   tail -100 shopify-odoo-connector.log
   ```
2. Verifica que las credenciales de Odoo sean correctas en `.env`
3. Verifica que el producto tenga un SKU válido en Shopify
4. Revisa tu email (se envían alertas automáticas a `picking@spacionatural.cl`)

### Shopify marca el webhook como "Failed"

**Problema**: En el panel de Shopify aparece que el webhook falló.

**Soluciones**:
1. Shopify espera una respuesta **200 OK** en menos de 5 segundos
2. El sistema procesa los webhooks en background, así que debería responder rápido
3. Verifica que tu servidor no esté sobrecargado
4. Revisa los logs para ver el error específico

## Campos Personalizados para Datos de Facturación Chilenos

Para capturar RUT, Giro y Razón Social desde Shopify, tienes dos opciones:

### Opción 1: Campos en las Notas del Pedido

El cliente puede agregar esta información en el campo de **notas** al hacer el checkout:

```
RUT: 12.345.678-9
Razón Social: Mi Empresa SpA
Giro: Comercio al por menor
```

### Opción 2: Metafields Personalizados (Recomendado)

1. En Shopify Admin, ve a **Settings → Custom data**
2. Selecciona **Orders**
3. Crea los siguientes metafields:
   - `custom.rut` (Type: Single line text)
   - `custom.razon_social` (Type: Single line text)
   - `custom.giro` (Type: Single line text)
4. Estos campos aparecerán en el checkout y se enviarán en `note_attributes`

El sistema automáticamente extraerá estos datos y los usará para:
- Campo `vat` en Odoo (RUT)
- Nombre del partner (Razón Social)
- Campo `comment` (Giro)

## URLs de Referencia

- **Panel de Shopify**: `https://admin.shopify.com/store/TU_TIENDA`
- **Documentación de Webhooks**: https://shopify.dev/docs/api/admin-rest/current/resources/webhook
- **HMAC Verification**: https://shopify.dev/docs/apps/webhooks/configuration/https#step-5-verify-the-webhook

## Contacto y Soporte

Si tienes problemas configurando los webhooks, contacta a: `picking@spacionatural.cl`
