"""Utilidades para parsear datos específicos."""
import re
from typing import Optional, Dict


class ChileanBillingParser:
    """Parser para extraer datos de facturación chilenos desde notas de pedido."""

    @staticmethod
    def parse_billing_info(note: Optional[str], note_attributes: list = None) -> Dict[str, Optional[str]]:
        """
        Extrae RUT, Giro y Razón Social de las notas del pedido de Shopify.

        Args:
            note: Nota del pedido (campo 'note' en Shopify)
            note_attributes: Lista de atributos adicionales del pedido

        Returns:
            Dict con keys: 'rut', 'giro', 'razon_social'
        """
        result = {
            'rut': None,
            'giro': None,
            'razon_social': None
        }

        # Primero intentar extraer de note_attributes (campos custom de Shopify)
        if note_attributes:
            for attr in note_attributes:
                if isinstance(attr, dict):
                    name = attr.get('name', '').lower()
                    value = attr.get('value', '')

                    if 'rut' in name:
                        result['rut'] = ChileanBillingParser._clean_rut(value)
                    elif 'giro' in name:
                        result['giro'] = value.strip()
                    elif 'razon' in name or 'razón' in name or 'social' in name:
                        result['razon_social'] = value.strip()

        # Si no hay note_attributes o falta información, intentar extraer de la nota
        if note:
            lines = note.split('\n')
            for line in lines:
                line_lower = line.lower()

                # Buscar RUT
                if 'rut' in line_lower and not result['rut']:
                    rut_match = re.search(r'rut[:\s]*([0-9]{1,2}\.?[0-9]{3}\.?[0-9]{3}-?[0-9kK])', line, re.IGNORECASE)
                    if rut_match:
                        result['rut'] = ChileanBillingParser._clean_rut(rut_match.group(1))

                # Buscar Giro
                if 'giro' in line_lower and not result['giro']:
                    giro_match = re.search(r'giro[:\s]*(.+)', line, re.IGNORECASE)
                    if giro_match:
                        result['giro'] = giro_match.group(1).strip()

                # Buscar Razón Social
                if ('razon' in line_lower or 'razón' in line_lower) and not result['razon_social']:
                    razon_match = re.search(r'raz[oó]n\s+social[:\s]*(.+)', line, re.IGNORECASE)
                    if razon_match:
                        result['razon_social'] = razon_match.group(1).strip()

        return result

    @staticmethod
    def _clean_rut(rut: str) -> str:
        """
        Limpia y formatea un RUT chileno.

        Args:
            rut: RUT en cualquier formato

        Returns:
            RUT formateado como XX.XXX.XXX-X
        """
        # Remover espacios y convertir a mayúsculas
        rut = rut.strip().upper()

        # Extraer solo números y K
        rut_clean = re.sub(r'[^0-9K]', '', rut)

        if len(rut_clean) < 2:
            return rut

        # Separar cuerpo y dígito verificador
        body = rut_clean[:-1]
        dv = rut_clean[-1]

        # Formatear con puntos y guión
        if len(body) <= 3:
            return f"{body}-{dv}"
        elif len(body) <= 6:
            return f"{body[:-3]}.{body[-3:]}-{dv}"
        else:
            return f"{body[:-6]}.{body[-6:-3]}.{body[-3:]}-{dv}"

    @staticmethod
    def validate_rut(rut: str) -> bool:
        """
        Valida un RUT chileno usando el algoritmo del módulo 11.

        Args:
            rut: RUT a validar

        Returns:
            True si el RUT es válido, False en caso contrario
        """
        # Limpiar RUT
        rut_clean = re.sub(r'[^0-9K]', '', rut.upper())

        if len(rut_clean) < 2:
            return False

        body = rut_clean[:-1]
        dv = rut_clean[-1]

        # Calcular dígito verificador
        try:
            suma = 0
            multiplicador = 2

            for digit in reversed(body):
                suma += int(digit) * multiplicador
                multiplicador += 1
                if multiplicador > 7:
                    multiplicador = 2

            resto = suma % 11
            dv_calculado = 11 - resto

            if dv_calculado == 11:
                dv_calculado = '0'
            elif dv_calculado == 10:
                dv_calculado = 'K'
            else:
                dv_calculado = str(dv_calculado)

            return dv == dv_calculado
        except ValueError:
            return False
