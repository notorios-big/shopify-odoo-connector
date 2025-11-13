"""Tests for Chilean billing parser."""
import pytest
from app.utils.parsers import ChileanBillingParser


class TestChileanBillingParser:
    """Test cases for ChileanBillingParser."""

    def test_clean_rut_with_dots_and_dash(self):
        """Test RUT cleaning with dots and dash."""
        rut = "12.345.678-9"
        result = ChileanBillingParser._clean_rut(rut)
        assert result == "12.345.678-9"

    def test_clean_rut_without_formatting(self):
        """Test RUT cleaning without formatting."""
        rut = "123456789"
        result = ChileanBillingParser._clean_rut(rut)
        assert result == "12.345.678-9"

    def test_clean_rut_with_k(self):
        """Test RUT cleaning with K as verification digit."""
        rut = "12345678k"
        result = ChileanBillingParser._clean_rut(rut)
        assert result == "12.345.678-K"

    def test_validate_rut_valid(self):
        """Test RUT validation with valid RUT."""
        # RUT válido: 12.345.678-5
        assert ChileanBillingParser.validate_rut("12.345.678-5") is True
        assert ChileanBillingParser.validate_rut("123456785") is True

    def test_validate_rut_invalid(self):
        """Test RUT validation with invalid RUT."""
        assert ChileanBillingParser.validate_rut("12.345.678-9") is False
        assert ChileanBillingParser.validate_rut("123456789") is False

    def test_validate_rut_with_k(self):
        """Test RUT validation with K as verification digit."""
        # RUT válido con K: 11.111.111-K
        assert ChileanBillingParser.validate_rut("11.111.111-K") is True

    def test_parse_billing_info_from_note(self):
        """Test parsing billing info from order note."""
        note = """
        RUT: 12.345.678-5
        Razón Social: Empresa Ejemplo SpA
        Giro: Comercio al por menor
        """

        result = ChileanBillingParser.parse_billing_info(note)

        assert result['rut'] == "12.345.678-5"
        assert result['razon_social'] == "Empresa Ejemplo SpA"
        assert result['giro'] == "Comercio al por menor"

    def test_parse_billing_info_from_note_attributes(self):
        """Test parsing billing info from note attributes."""
        note_attributes = [
            {'name': 'rut', 'value': '12.345.678-5'},
            {'name': 'razon_social', 'value': 'Mi Empresa Ltda'},
            {'name': 'giro', 'value': 'Servicios profesionales'}
        ]

        result = ChileanBillingParser.parse_billing_info(None, note_attributes)

        assert result['rut'] == "12.345.678-5"
        assert result['razon_social'] == "Mi Empresa Ltda"
        assert result['giro'] == "Servicios profesionales"

    def test_parse_billing_info_empty(self):
        """Test parsing with no billing info."""
        result = ChileanBillingParser.parse_billing_info(None, None)

        assert result['rut'] is None
        assert result['razon_social'] is None
        assert result['giro'] is None
