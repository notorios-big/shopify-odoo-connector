# Biblioteca de Conexión a Odoo

Esta carpeta contiene bibliotecas reutilizables que pueden ser compartidas entre múltiples proyectos.

## odoo_connector

Cliente XML-RPC para conectar con Odoo v17. Esta biblioteca proporciona una interfaz simple y reutilizable para interactuar con Odoo desde cualquier proyecto Python.

### Instalación

La biblioteca está incluida en el proyecto. No requiere instalación adicional.

### Uso Básico

```python
from libraries.odoo_connector.client import OdooClient

# Crear conexión
client = OdooClient(
    url='https://your-odoo-instance.com',
    db='your_database',
    username='admin',
    password='your_password'
)

# Verificar conexión
if client.check_connection():
    print("Conectado a Odoo!")
```

### Operaciones Disponibles

#### Search (Buscar)

```python
# Buscar partners por email
partner_ids = client.search(
    'res.partner',
    [('email', '=', 'cliente@example.com')],
    limit=10
)
```

#### Read (Leer)

```python
# Leer datos de partners
partners = client.read(
    'res.partner',
    [1, 2, 3],
    fields=['name', 'email', 'phone']
)
```

#### Search + Read

```python
# Buscar y leer en una operación
partners = client.search_read(
    'res.partner',
    [('customer_rank', '>', 0)],
    fields=['name', 'email'],
    limit=50
)
```

#### Create (Crear)

```python
# Crear un partner
partner_id = client.create('res.partner', {
    'name': 'Cliente Nuevo',
    'email': 'nuevo@example.com',
    'phone': '+56912345678',
    'customer_rank': 1
})
print(f"Partner creado con ID: {partner_id}")
```

#### Write (Actualizar)

```python
# Actualizar partners
success = client.write(
    'res.partner',
    [partner_id],
    {'phone': '+56987654321'}
)
```

#### Unlink (Eliminar)

```python
# Eliminar partners
success = client.unlink('res.partner', [partner_id])
```

#### Count (Contar)

```python
# Contar registros
total_customers = client.count(
    'res.partner',
    [('customer_rank', '>', 0)]
)
```

#### Call Method (Llamar Método)

```python
# Llamar método personalizado (ej: confirmar pedido)
result = client.call_method(
    'sale.order',
    'action_confirm',
    [order_id]
)
```

#### Get Fields (Obtener Campos)

```python
# Obtener información de campos de un modelo
fields = client.get_fields(
    'res.partner',
    attributes=['string', 'type', 'required']
)
```

### Ejemplo Completo: Crear Pedido de Venta

```python
from libraries.odoo_connector.client import OdooClient

# Conectar
client = OdooClient(
    url='https://tu-odoo.com',
    db='produccion',
    username='admin',
    password='password'
)

# 1. Buscar o crear cliente
partner_ids = client.search(
    'res.partner',
    [('email', '=', 'cliente@example.com')],
    limit=1
)

if not partner_ids:
    # Crear cliente
    partner_id = client.create('res.partner', {
        'name': 'Juan Pérez',
        'email': 'cliente@example.com',
        'phone': '+56912345678',
        'customer_rank': 1,
        'vat': '12.345.678-9'  # RUT
    })
else:
    partner_id = partner_ids[0]

# 2. Crear pedido de venta
order_id = client.create('sale.order', {
    'partner_id': partner_id,
    'date_order': '2025-11-13 10:00:00',
    'client_order_ref': 'SHOPIFY-1001',
    'note': 'Pedido desde Shopify'
})

# 3. Buscar producto por SKU
product_ids = client.search(
    'product.product',
    [('default_code', '=', 'PROD-001')],
    limit=1
)

if product_ids:
    product_id = product_ids[0]

    # 4. Crear línea de pedido
    line_id = client.create('sale.order.line', {
        'order_id': order_id,
        'product_id': product_id,
        'product_uom_qty': 2,
        'price_unit': 19990.0
    })

# 5. Confirmar pedido
client.call_method('sale.order', 'action_confirm', [order_id])

print(f"✓ Pedido {order_id} creado y confirmado!")
```

### Manejo de Errores

```python
try:
    partner_id = client.create('res.partner', {
        'name': 'Test'
    })
except Exception as e:
    print(f"Error: {e}")
    # El error incluye detalles del servidor Odoo
```

### Dominios de Búsqueda

Los dominios de Odoo usan una sintaxis especial:

```python
# Operadores básicos
[('name', '=', 'Juan')]           # Igual
[('name', '!=', 'Juan')]          # Diferente
[('name', 'like', 'Juan%')]       # Like
[('name', 'ilike', 'juan')]       # Case-insensitive like
[('customer_rank', '>', 0)]       # Mayor que
[('customer_rank', '>=', 1)]      # Mayor o igual

# Operadores lógicos
[
    '|',  # OR
    ('email', '=', 'test@example.com'),
    ('phone', '=', '+56912345678')
]

[
    '&',  # AND (implícito si no se especifica)
    ('customer_rank', '>', 0),
    ('country_id.code', '=', 'CL')
]
```

### Mejores Prácticas

1. **Reutilizar la conexión**: Crea una instancia de `OdooClient` y reutilízala
   ```python
   # ✓ Bueno
   client = OdooClient(...)
   client.search(...)
   client.create(...)

   # ✗ Malo (múltiples conexiones innecesarias)
   OdooClient(...).search(...)
   OdooClient(...).create(...)
   ```

2. **Usar campos específicos**: Especifica solo los campos que necesitas
   ```python
   # ✓ Bueno
   partners = client.read('res.partner', [1], fields=['name', 'email'])

   # ✗ Malo (trae todos los campos)
   partners = client.read('res.partner', [1])
   ```

3. **Verificar conexión**: Verifica la conexión antes de operaciones críticas
   ```python
   if not client.check_connection():
       raise Exception("No connection to Odoo")
   ```

4. **Límites en búsquedas**: Siempre usa límites en búsquedas grandes
   ```python
   # ✓ Bueno
   ids = client.search('res.partner', [], limit=100)

   # ✗ Malo (puede traer miles de registros)
   ids = client.search('res.partner', [])
   ```

### Logging

La biblioteca usa el módulo `logging` de Python. Para ver los logs:

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('libraries.odoo_connector')
```

### Compatibilidad

- Python 3.11+
- Odoo 17.0 (también compatible con 14.0, 15.0, 16.0)
- XML-RPC sobre HTTPS

### Documentación Adicional

- **Odoo API**: https://www.odoo.com/documentation/17.0/developer/api/external_api.html
- **Modelos Comunes**:
  - `res.partner` - Clientes/Proveedores
  - `sale.order` - Pedidos de venta
  - `sale.order.line` - Líneas de pedido
  - `product.product` - Productos
  - `product.template` - Plantillas de productos
  - `stock.picking` - Picking/Envíos
  - `account.invoice` - Facturas (legacy)
  - `account.move` - Asientos contables/Facturas (v13+)
  - `res.country` - Países
  - `res.country.state` - Estados/Provincias
