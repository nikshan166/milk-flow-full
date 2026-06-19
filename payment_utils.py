"""Payment utilities for handling QR code generation and payment processing"""

import qrcode
from PIL import Image, ImageDraw
import io
import base64
import re
from urllib.parse import urlencode
from typing import Dict, Optional, Tuple
from datetime import datetime


class PaymentUtils:
    """Utility class for handling payment operations including QR code generation and UPI validation."""

    # UPI ID patterns for different payment methods
    UPI_PATTERNS = {
        'gpay': r'^[a-zA-Z0-9.\-_]+@[a-zA-Z0-9.\-_]+$',
        'phonepay': r'^[a-zA-Z0-9.\-_]+@[a-zA-Z0-9.\-_]+$',
        'paytm': r'^[a-zA-Z0-9.\-_]+@[a-zA-Z0-9.\-_]+$',
        'upi': r'^[a-zA-Z0-9.\-_]+@[a-zA-Z0-9.\-_]+$'
    }

    # Maximum transaction limits for security
    MAX_TRANSACTION_AMOUNT = 50000  # ₹50,000
    MIN_TRANSACTION_AMOUNT = 1      # ₹1

    @staticmethod
    def validate_upi_id(upi_id: str, method: str = None) -> bool:
        """
        Validate UPI ID format.

        Args:
            upi_id: The UPI ID to validate
            method: Specific payment method to validate against (optional)

        Returns:
            bool: True if valid, False otherwise
        """
        if not upi_id or not isinstance(upi_id, str):
            return False

        upi_id = upi_id.strip().lower()

        if method and method in PaymentUtils.UPI_PATTERNS:
            return bool(re.match(PaymentUtils.UPI_PATTERNS[method], upi_id))

        # General UPI validation
        return bool(re.match(PaymentUtils.UPI_PATTERNS['upi'], upi_id))

    @staticmethod
    def validate_amount(amount: float) -> Tuple[bool, str]:
        """
        Validate transaction amount.

        Args:
            amount: Transaction amount in rupees

        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        if not isinstance(amount, (int, float)) or amount <= 0:
            return False, "Invalid amount"

        if amount < PaymentUtils.MIN_TRANSACTION_AMOUNT:
            return False, f"Minimum transaction amount is ₹{PaymentUtils.MIN_TRANSACTION_AMOUNT}"

        if amount > PaymentUtils.MAX_TRANSACTION_AMOUNT:
            return False, f"Maximum transaction amount is ₹{PaymentUtils.MAX_TRANSACTION_AMOUNT}"

        return True, ""

    @staticmethod
    def format_currency(amount: float) -> str:
        """
        Format amount as currency string.

        Args:
            amount: Amount to format

        Returns:
            str: Formatted currency string
        """
        return f"₹{amount:,.2f}"

    @staticmethod
    def generate_transaction_reference() -> str:
        """
        Generate a unique transaction reference.

        Returns:
            str: Unique transaction reference
        """
        import uuid
        import time
        timestamp = int(time.time())
        unique_id = str(uuid.uuid4())[:8]
        return f"TXN{timestamp}{unique_id}".upper()

    @staticmethod
    def generate_upi_uri(upi_id: str, amount: float, transaction_ref: str,
                         merchant_name: str = "MilkFlow", merchant_code: str = "MILK001") -> str:
        """Build a UPI deep link that mobile browsers can hand to installed UPI apps."""
        query = urlencode({
            "pa": upi_id,
            "pn": merchant_name,
            "am": f"{float(amount):.2f}",
            "cu": "INR",
            "tn": transaction_ref,
            "tr": transaction_ref,
            "mc": merchant_code,
        })
        return f"upi://pay?{query}"

    @staticmethod
    def generate_upi_qr(upi_id: str, amount: float, transaction_ref: str,
                       merchant_name: str = "MilkFlow", merchant_code: str = "MILK001") -> Optional[str]:
        """
        Generate UPI QR code for payment.

        Args:
            upi_id: Payee UPI ID
            amount: Payment amount
            transaction_ref: Unique transaction reference
            merchant_name: Merchant display name
            merchant_code: Merchant code

        Returns:
            str: Base64 encoded QR code image, or None if generation fails
        """
        try:
            # Validate inputs
            if not PaymentUtils.validate_upi_id(upi_id):
                raise ValueError("Invalid UPI ID")

            is_valid, error_msg = PaymentUtils.validate_amount(amount)
            if not is_valid:
                raise ValueError(error_msg)

            # Create UPI payment string
            upi_string = PaymentUtils.generate_upi_uri(
                upi_id,
                amount,
                transaction_ref,
                merchant_name,
                merchant_code,
            )

            # Generate QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(upi_string)
            qr.make(fit=True)

            # Create QR code image
            img = qr.make_image(fill_color="black", back_color="white")

            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

            return f"data:image/png;base64,{img_base64}"

        except Exception as e:
            print(f"Error generating UPI QR code: {e}")
            return None

    @staticmethod
    def generate_payment_scanner_data(upi_id: str, amount: float, method: str,
                                    transaction_ref: str) -> Dict:
        """
        Generate payment scanner data for frontend.

        Args:
            upi_id: Payee UPI ID
            amount: Payment amount
            method: Payment method (gpay, phonepay, paytm, etc.)
            transaction_ref: Unique transaction reference

        Returns:
            Dict: Scanner data for frontend
        """
        return {
            "upi_id": upi_id,
            "amount": amount,
            "method": method,
            "transaction_ref": transaction_ref,
            "formatted_amount": PaymentUtils.format_currency(amount),
            "qr_code": PaymentUtils.generate_upi_qr(upi_id, amount, transaction_ref)
        }

    @staticmethod
    def validate_payment_config(config: Dict) -> Tuple[bool, str]:
        """
        Validate payment configuration.

        Args:
            config: Payment configuration dictionary

        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        required_fields = ['bank_account', 'ifsc', 'account_holder']
        for field in required_fields:
            if not config.get(field):
                return False, f"Missing required field: {field}"

        # Validate bank account (basic validation)
        bank_account = config.get('bank_account', '').strip()
        if not re.match(r'^\d{9,18}$', bank_account):
            return False, "Invalid bank account number format"

        # Validate IFSC
        ifsc = config.get('ifsc', '').strip().upper()
        if not re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', ifsc):
            return False, "Invalid IFSC code format"

        # Validate UPI IDs if provided
        upi_ids = config.get('upi_ids', {})
        for method, upi_id in upi_ids.items():
            if upi_id and not PaymentUtils.validate_upi_id(upi_id, method):
                return False, f"Invalid UPI ID for {method}: {upi_id}"

        return True, ""

    @staticmethod
    def get_payment_method_config(method: str) -> Dict:
        """
        Get default configuration for a payment method.

        Args:
            method: Payment method name

        Returns:
            Dict: Default configuration
        """
        configs = {
            'gpay': {
                'name': 'Google Pay',
                'icon': '📱',
                'description': 'Pay with Google Pay UPI',
                'configured': False,
                'upi_pattern': PaymentUtils.UPI_PATTERNS['gpay']
            },
            'phonepay': {
                'name': 'PhonePay',
                'icon': '📱',
                'description': 'Pay with PhonePay',
                'configured': False,
                'upi_pattern': PaymentUtils.UPI_PATTERNS['phonepay']
            },
            'paytm': {
                'name': 'PayTM',
                'icon': '📱',
                'description': 'Pay with PayTM',
                'configured': False,
                'upi_pattern': PaymentUtils.UPI_PATTERNS['paytm']
            },
            'upi': {
                'name': 'UPI',
                'icon': '💳',
                'description': 'Any UPI app',
                'configured': True,  # Always available
                'upi_pattern': PaymentUtils.UPI_PATTERNS['upi']
            },
            'bank_transfer': {
                'name': 'Bank Transfer',
                'icon': '🏦',
                'description': 'Direct bank transfer',
                'configured': True,  # Always available
                'upi_pattern': None
            }
        }

        return configs.get(method, {})

    @staticmethod
    def calculate_fees(amount: float, method: str) -> Dict:
        """
        Calculate transaction fees (currently no fees for UPI).

        Args:
            amount: Transaction amount
            method: Payment method

        Returns:
            Dict: Fee breakdown
        """
        # For now, no fees for UPI transactions
        return {
            'transaction_fee': 0,
            'gst': 0,
            'total_fee': 0,
            'net_amount': amount
        }

    @staticmethod
    def generate_payment_receipt(transaction_data: Dict) -> str:
        """
        Generate payment receipt text.

        Args:
            transaction_data: Transaction data dictionary

        Returns:
            str: Formatted receipt text
        """
        receipt = f"""
MILKFLOW PAYMENT RECEIPT
========================

Transaction ID: {transaction_data.get('transaction_id', 'N/A')}
Date: {transaction_data.get('timestamp', 'N/A')}
Payment Method: {transaction_data.get('method', 'N/A').upper()}

Amount: {PaymentUtils.format_currency(transaction_data.get('amount', 0))}
Status: {transaction_data.get('status', 'N/A').upper()}

Payee: {transaction_data.get('payee_name', 'MilkFlow')}
UPI ID: {transaction_data.get('upi_id', 'N/A')}

Reference: {transaction_data.get('transaction_ref', 'N/A')}

Thank you for your payment!
========================
        """
        return receipt.strip()

    @staticmethod
    def is_payment_expired(transaction_created_at, timeout_minutes=30):
        """Check if payment transaction has expired"""
        try:
            created = datetime.fromisoformat(str(transaction_created_at).replace('Z', '+00:00'))
            now = datetime.now(created.tzinfo)
            elapsed_minutes = (now - created).total_seconds() / 60
            return elapsed_minutes > timeout_minutes
        except Exception:
            return False


# Legacy functions for backward compatibility
def generate_upi_qr(upi_id, payee_name, amount, transaction_id):
    """
    Legacy function - Generate UPI QR code for payment

    Args:
        upi_id: UPI ID (e.g., user@bank)
        payee_name: Name of the payee
        amount: Amount in rupees
        transaction_id: Transaction reference ID

    Returns:
        Base64 encoded QR code image
    """
    return PaymentUtils.generate_upi_qr(upi_id, amount, transaction_id, payee_name)


def generate_payment_qr(method, upi_id=None, payee_name="MilkFlow", amount=0, transaction_id=""):
    """
    Legacy function - Generate QR code based on payment method

    Supports:
        - gpay: Google Pay
        - phonepay: PhonePay
        - paytm: PayTM
        - upi: Generic UPI
    """
    if method in ('gpay', 'phonepay', 'paytm', 'upi') and upi_id:
        return generate_upi_qr(upi_id, payee_name, amount, transaction_id)
    return None


def validate_upi_id(upi_id):
    """Legacy function - Validate UPI ID format (xxx@bank)"""
    return PaymentUtils.validate_upi_id(upi_id)


def format_currency(amount):
    """Legacy function - Format amount as Indian currency"""
    return PaymentUtils.format_currency(amount)


def get_payment_display_info(payment_method, config):
    """Legacy function - Get display information for a payment method"""
    method_info = {
        'gpay': {
            'name': 'Google Pay',
            'icon': '📱',
            'description': 'Pay using Google Pay (UPI)',
        },
        'phonepay': {
            'name': 'PhonePay',
            'icon': '📱',
            'description': 'Pay using PhonePay',
        },
        'paytm': {
            'name': 'PayTM',
            'icon': '📱',
            'description': 'Pay using PayTM',
        },
        'upi': {
            'name': 'UPI',
            'icon': '💳',
            'description': 'Pay using UPI',
        },
        'bank_transfer': {
            'name': 'Bank Transfer',
            'icon': '🏦',
            'description': 'Direct bank transfer',
        },
    }

    info = method_info.get(payment_method, {})
    info['upi_id'] = config.get('upi_ids', {}).get(payment_method, '')
    info['account_holder'] = config.get('account_holder', '')

    return info
