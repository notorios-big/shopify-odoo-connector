"""Tests for Shopify webhook validator."""
import pytest
import hmac
import hashlib
import base64
from app.utils.validators import ShopifyWebhookValidator


class TestShopifyWebhookValidator:
    """Test cases for ShopifyWebhookValidator."""

    def test_validate_hmac_valid(self):
        """Test HMAC validation with valid signature."""
        secret = "test_secret"
        body = b'{"test": "data"}'

        # Generate valid HMAC
        calculated_hmac = hmac.new(
            secret.encode('utf-8'),
            body,
            hashlib.sha256
        ).digest()
        hmac_header = base64.b64encode(calculated_hmac).decode('utf-8')

        validator = ShopifyWebhookValidator(secret)
        assert validator.validate_hmac(body, hmac_header) is True

    def test_validate_hmac_invalid(self):
        """Test HMAC validation with invalid signature."""
        secret = "test_secret"
        body = b'{"test": "data"}'
        invalid_hmac = "invalid_signature"

        validator = ShopifyWebhookValidator(secret)
        assert validator.validate_hmac(body, invalid_hmac) is False

    def test_validate_hmac_no_header(self):
        """Test HMAC validation with no header."""
        secret = "test_secret"
        body = b'{"test": "data"}'

        validator = ShopifyWebhookValidator(secret)
        assert validator.validate_hmac(body, None) is False

    def test_verify_shop_domain_valid(self):
        """Test shop domain verification with valid domain."""
        assert ShopifyWebhookValidator.verify_shop_domain("mystore.myshopify.com") is True

    def test_verify_shop_domain_invalid(self):
        """Test shop domain verification with invalid domain."""
        assert ShopifyWebhookValidator.verify_shop_domain("malicious-site.com") is False
        assert ShopifyWebhookValidator.verify_shop_domain("mystore.shopify.com") is False

    def test_verify_shop_domain_none(self):
        """Test shop domain verification with None."""
        assert ShopifyWebhookValidator.verify_shop_domain(None) is False
