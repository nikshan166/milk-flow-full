# Payment API Quick Reference

## Admin Payment Setup Endpoints

### Configure Payment Methods
```
POST /api/admin/payment-config
Authorization: Bearer <token>
```
Sets bank account, UPI IDs, and enabled payment methods for admin.

### Get Payment Configuration
```
GET /api/admin/payment-config
Authorization: Bearer <token>
```

### Get Available Payment Methods
```
GET /api/admin/payment-methods
Authorization: Bearer <token>
```

---

## Customer Payment Endpoints

### Initiate Payment for Order
```
POST /api/payment/initiate
Authorization: Bearer <customer_token>

{
  "order_id": "order_id",
  "payment_method": "gpay|phonepay|paytm|upi|bank_transfer",
  "amount": 150.00
}
```
Returns: `transaction_id` and payment details (UPI ID, bank account, etc.)

### Get QR Code Data for Scanner
```
GET /api/payment/<transaction_id>/scan
```
Returns UPI string and QR code data for customer to scan and pay.

### List Customer Payments
```
GET /api/payments
Authorization: Bearer <customer_token>
```

---

## Admin Payment Management Endpoints

### Verify Payment (After Customer Pays)
```
POST /api/payment/<transaction_id>/verify
Authorization: Bearer <admin_token>
```
Updates payment status to "completed" and order status to "confirmed".

### List All Payments
```
GET /api/payments
Authorization: Bearer <admin_token>
```

### Get Payment Summary
```
GET /api/payments/summary
Authorization: Bearer <admin_token>
```
Returns: total completed payments, total amount, pending amount, breakdown by method.

---

## Complete Payment Flow

1. **Admin Setup (One Time)**
   ```
   POST /api/admin/payment-config
   ```
   Configure bank account and UPI IDs

2. **Customer Orders Milk**
   ```
   POST /api/order
   ```

3. **Customer Initiates Payment**
   ```
   POST /api/payment/initiate
   ```
   Receives `transaction_id`

4. **Customer Scans QR Code**
   ```
   GET /api/payment/<transaction_id>/scan
   ```
   Gets QR code data, scans with phone, pays via Google Pay/PhonePay/PayTM

5. **Admin Verifies Payment**
   ```
   POST /api/payment/<transaction_id>/verify
   ```
   Payment marked as completed, order confirmed

---

## Sample Request/Response

### 1. Initiate Payment Request
```json
POST /api/payment/initiate
{
  "order_id": "60d5ec49c1234567890abcd1",
  "payment_method": "gpay",
  "amount": 150.00
}
```

### Response
```json
{
  "success": true,
  "transaction_id": "60d5ec49c1234567890abcd2",
  "payment_details": {
    "upi_id": "admin@googlepay",
    "bank_account": "1234567890123456",
    "ifsc": "SBIN0001234",
    "account_holder": "MilkFlow Admin",
    "amount": 150.00
  }
}
```

### 2. Get Scanner Data (QR Code)
```
GET /api/payment/60d5ec49c1234567890abcd2/scan
```

### Response
```json
{
  "success": true,
  "scanner_data": {
    "transaction_id": "60d5ec49c1234567890abcd2",
    "method": "gpay",
    "amount": 150.00,
    "upi_id": "admin@googlepay",
    "account_holder": "MilkFlow Admin",
    "qr_data": "upi://pay?pa=admin@googlepay&pn=MilkFlow%20Admin&am=150&tn=MilkFlow%20Payment&tr=60d5ec49c1234567890abcd2",
    "bank_account": "1234567890123456",
    "ifsc": "SBIN0001234"
  }
}
```

---

## Database Collections Created

- `payment_config` - Admin payment configuration
- `payments` - Payment transactions
- `payment_methods` - Available payment methods

---

## Files Added/Modified

- **app.py** - Added payment endpoints
- **payment_utils.py** - Payment utility functions (QR code generation, validation)
- **requirements.txt** - Added qrcode and Pillow libraries
- **PAYMENT_SETUP.md** - Detailed setup documentation

---

## Payment Methods

| Method | Type | Requires |
|--------|------|----------|
| GPay | UPI | UPI ID |
| PhonePay | UPI | UPI ID |
| PayTM | UPI | UPI ID |
| UPI | UPI | UPI ID |
| Bank Transfer | Direct | Bank Account, IFSC |

All methods route money directly to admin's configured bank account.
