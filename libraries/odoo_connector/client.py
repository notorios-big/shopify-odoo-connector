"""Cliente XML-RPC para Odoo v17.

Esta biblioteca proporciona una conexión reutilizable a Odoo mediante XML-RPC.
Puede ser usada por múltiples proyectos que necesiten integración con Odoo.
"""
import xmlrpc.client
from typing import Any, Optional, Dict, List
import logging

logger = logging.getLogger(__name__)


class OdooClient:
    """Cliente XML-RPC para conectar con Odoo v17."""

    def __init__(self, url: str, db: str, username: str, password: str):
        """
        Inicializa la conexión a Odoo.

        Args:
            url: URL de la instancia de Odoo (ej: https://your-odoo.com)
            db: Nombre de la base de datos
            username: Usuario de Odoo
            password: Contraseña o API key
        """
        self.url = url
        self.db = db
        self.username = username
        self.password = password

        # Endpoints XML-RPC
        self.common = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/common')
        self.models = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/object')

        # Autenticación
        self.uid = None
        self._authenticate()

    def _authenticate(self):
        """Autentica con Odoo y obtiene el UID del usuario."""
        try:
            self.uid = self.common.authenticate(self.db, self.username, self.password, {})
            if not self.uid:
                raise Exception("Authentication failed - invalid credentials")
            logger.info(f"Successfully authenticated with Odoo. UID: {self.uid}")
        except Exception as e:
            logger.error(f"Odoo authentication error: {e}")
            raise

    def execute_kw(self, model: str, method: str, args: list, kwargs: dict = None) -> Any:
        """
        Ejecuta un método en un modelo de Odoo.

        Args:
            model: Nombre del modelo (ej: 'res.partner', 'sale.order')
            method: Método a ejecutar (ej: 'search', 'create', 'write', 'read')
            args: Argumentos posicionales
            kwargs: Argumentos nombrados (opcionales)

        Returns:
            Resultado de la operación

        Raises:
            Exception: Si hay un error en la ejecución
        """
        if kwargs is None:
            kwargs = {}

        try:
            return self.models.execute_kw(
                self.db, self.uid, self.password,
                model, method, args, kwargs
            )
        except Exception as e:
            logger.error(f"Error executing {method} on {model}: {e}")
            raise

    def search(self, model: str, domain: list, limit: Optional[int] = None,
               offset: int = 0, order: Optional[str] = None) -> List[int]:
        """
        Busca registros en un modelo de Odoo.

        Args:
            model: Nombre del modelo
            domain: Dominio de búsqueda de Odoo
            limit: Número máximo de registros a retornar
            offset: Número de registros a omitir
            order: Orden de los resultados

        Returns:
            Lista de IDs de registros que coinciden con el dominio
        """
        kwargs = {'offset': offset}
        if limit:
            kwargs['limit'] = limit
        if order:
            kwargs['order'] = order

        return self.execute_kw(model, 'search', [domain], kwargs)

    def read(self, model: str, ids: List[int], fields: Optional[List[str]] = None) -> List[Dict]:
        """
        Lee registros de Odoo.

        Args:
            model: Nombre del modelo
            ids: Lista de IDs a leer
            fields: Lista de campos a retornar (None = todos los campos)

        Returns:
            Lista de diccionarios con los datos de los registros
        """
        kwargs = {}
        if fields:
            kwargs['fields'] = fields

        return self.execute_kw(model, 'read', [ids], kwargs)

    def search_read(self, model: str, domain: list, fields: Optional[List[str]] = None,
                    limit: Optional[int] = None, offset: int = 0) -> List[Dict]:
        """
        Busca y lee registros en una sola operación.

        Args:
            model: Nombre del modelo
            domain: Dominio de búsqueda
            fields: Lista de campos a retornar
            limit: Número máximo de registros
            offset: Número de registros a omitir

        Returns:
            Lista de diccionarios con los datos de los registros
        """
        kwargs = {'offset': offset}
        if fields:
            kwargs['fields'] = fields
        if limit:
            kwargs['limit'] = limit

        return self.execute_kw(model, 'search_read', [domain], kwargs)

    def create(self, model: str, values: Dict) -> int:
        """
        Crea un registro en Odoo.

        Args:
            model: Nombre del modelo
            values: Diccionario con los valores del registro

        Returns:
            ID del registro creado
        """
        return self.execute_kw(model, 'create', [values])

    def write(self, model: str, ids: List[int], values: Dict) -> bool:
        """
        Actualiza registros en Odoo.

        Args:
            model: Nombre del modelo
            ids: Lista de IDs a actualizar
            values: Diccionario con los valores a actualizar

        Returns:
            True si la actualización fue exitosa
        """
        return self.execute_kw(model, 'write', [ids, values])

    def unlink(self, model: str, ids: List[int]) -> bool:
        """
        Elimina registros de Odoo.

        Args:
            model: Nombre del modelo
            ids: Lista de IDs a eliminar

        Returns:
            True si la eliminación fue exitosa
        """
        return self.execute_kw(model, 'unlink', [ids])

    def count(self, model: str, domain: list) -> int:
        """
        Cuenta registros que coinciden con un dominio.

        Args:
            model: Nombre del modelo
            domain: Dominio de búsqueda

        Returns:
            Número de registros que coinciden
        """
        return self.execute_kw(model, 'search_count', [domain])

    def get_fields(self, model: str, attributes: Optional[List[str]] = None) -> Dict:
        """
        Obtiene información sobre los campos de un modelo.

        Args:
            model: Nombre del modelo
            attributes: Lista de atributos a retornar (ej: ['string', 'type', 'required'])

        Returns:
            Diccionario con información de los campos
        """
        kwargs = {}
        if attributes:
            kwargs['attributes'] = attributes

        return self.execute_kw(model, 'fields_get', [], kwargs)

    def call_method(self, model: str, method: str, record_ids: List[int],
                    *args, **kwargs) -> Any:
        """
        Llama a un método específico de un modelo en registros específicos.

        Args:
            model: Nombre del modelo
            method: Nombre del método a llamar
            record_ids: Lista de IDs sobre los que ejecutar el método
            *args: Argumentos posicionales adicionales
            **kwargs: Argumentos nombrados adicionales

        Returns:
            Resultado del método
        """
        all_args = [record_ids] + list(args)
        return self.execute_kw(model, method, all_args, kwargs)

    def get_version(self) -> Dict[str, Any]:
        """
        Obtiene información de la versión de Odoo.

        Returns:
            Diccionario con información de la versión
        """
        return self.common.version()

    def check_connection(self) -> bool:
        """
        Verifica si la conexión a Odoo está activa.

        Returns:
            True si la conexión es válida
        """
        try:
            version = self.get_version()
            return version.get('server_version') is not None
        except Exception as e:
            logger.error(f"Connection check failed: {e}")
            return False
