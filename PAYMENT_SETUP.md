# MilkFlow Payment Integration Guide

## Overview
The payment system allows customers to pay for orders using multiple payment methods (Google Pay, PhonePay, PayTM, UPI, Bank Transfer). All payments are routed directly to the admin's configured bank account.

## Payment Methods Supported

1. **Google Pay (GPay)** - UPI-based payment
2. **PhonePay** - UPI-based payment  
3. **PayTM** - UPI-based payment
4. **UPI** - Generic UPI payment
5. **Bank Transfer** - Direct bank account transfer

## Setup Steps

### Step 1: Admin Payment Configuration

The admin must first configure their payment methods and bank details.

**Endpoint:** `POST /api/admin/payment-config`

**Request Headers:**
```
Authorization: Bearer <admin_token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "bank_account": "1234567890123456",
  "ifsc": "SBIN0001234",
  "account_holder": "Admin Name",
  "upi_ids": {
    "gpay": "admin@googlepay",
    "phonepay": "admin@okhdfcbank",
    "paytm": "admin@paytm"
  },
  "enabled_methods": ["gpay", "phonepay", "paytm", "upi", "bank_transfer"]
}
```

**Response:**
```json
{
  "success": true,
  "message": "Payment configuration updated"
}
```

### Step 2: Get Admin Payment Configuration

**Endpoint:** `GET /api/admin/payment-config`

**Request Headers:**
```
Authorization: Bearer <admin_token>
```

**Response:**
```json
{
  "success": true,
  "config": {
    "admin_id": "user_id",
    "bank_account": "1234567890123456",
    "ifsc": "SBIN0001234",
    "account_holder": "Admin Name",
    "upi_ids": {
      "gpay": "admin@googlepay",
      "phonepay": "admin@okhdfcbank",
      "paytm": "admin@paytm"
    },
    "enabled_methods": ["gpay", "phonepay", "paytm"]
  }
}
```

## Customer Payment Flow

### Step 1: Create Order

```
POST /api/order
Authorization: Bearer <customer_token>

{
  "liters": 5,
  "milkType": "Cow",
  "deliveryAddress": {
    "village": "Village Name",
    "house": "House/Apt #",
    "door": "Door #",
    "floor": "Floor",
    "notes": "Additional notes"
  },
  "paymentMethod": "gpay"
}
```

Response: `{ "success": true, "id": "order_id" }`

### Step 2: Initiate Payment

**Endpoint:** `POST /api/payment/initiate`

**Request Headers:**
```
Authorization: Bearer <customer_token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "order_id": "order_id",
  "payment_method": "gpay",
  "amount": 150.00
}
```

**Response:**
```json
{
  "success": true,
  "transaction_id": "transaction_id",
  "payment_details": {
    "upi_id": "admin@googlepay",
    "bank_account": "1234567890123456",
    "ifsc": "SBIN0001234",
    "account_holder": "Admin Name",
    "amount": 150.00
  }
}
```

### Step 3: Get Scanner Data (QR Code)

**Endpoint:** `GET /api/payment/<transaction_id>/scan`

**Response:**
```json
{
  "success": true,
  "scanner_data": {
    "transaction_id": "transaction_id",
    "method": "gpay",
    "amount": 150.00,
    "upi_id": "admin@googlepay",
    "account_holder": "Admin Name",
    "qr_data": "upi://pay?pa=admin@googlepay&pn=Admin%20Name&am=150&tn=MilkFlow%20Payment&tr=transaction_id",
    "bank_account": "1234567890123456",
    "ifsc": "SBIN0001234"
  }
}
```

Use the `qr_data` field to generate a QR code on the frontend that customers can scan.

### Step 4: Verify Payment (Admin)

After customer pays, admin verifies the payment:

**Endpoint:** `POST /api/payment/<transaction_id>/verify`

**Request Headers:**
```
Authorization: Bearer <admin_token>
Content-Type: application/json
```

**Response:**
```json
{
  "success": true,
  "message": "Payment verified successfully"
}
```

This updates:
- Payment status to "completed"
- Order status to "confirmed"
- Transaction history

## Payment Status Flow

```
Order Created → Payment Initiated (pending) → Payment Verified (completed)
```

## List All Payments

**For Customers (own payments only):**
```
GET /api/payments
Authorization: Bearer <customer_token>
```

**For Admin (all payments):**
```
GET /api/payments
Authorization: Bearer <admin_token>
```

**Response:**
```json
{
  "success": true,
  "payments": [
    {
      "id": "payment_id",
      "customer_id": "customer_id",
      "order_id": "order_id",
      "amount": 150.00,
      "payment_method": "gpay",
      "status": "completed",
      "created_at": "2024-05-14T10:30:00+00:00",
      "updated_at": "2024-05-14T10:35:00+00:00"
    }
  ]
}
```

## Payment Summary (Admin Only)

**Endpoint:** `GET /api/payments/summary`

**Request Headers:**
```
Authorization: Bearer <admin_token>
```

**Response:**
```json
{
  "success": true,
  "summary": {
    "total_completed": 15,
    "total_amount": 2250.00,
    "pending_amount": 450.00,
    "payment_by_method": {
      "gpay": 1200.00,
      "phonepay": 850.00,
      "paytm": 200.00
    }
  }
}
```

## Database Collections

### `payment_config` Collection
Stores admin payment configuration:
```
{
  "_id": ObjectId,
  "admin_id": "user_id",
  "bank_account": "account_number",
  "ifsc": "IFSC_CODE",
  "account_holder": "Name",
  "upi_ids": {
    "gpay": "upi@bank",
    "phonepay": "upi@bank",
    "paytm": "upi@bank"
  },
  "enabled_methods": ["gpay", "phonepay"],
  "updated_at": "ISO_DATETIME"
}
```

### `payments` Collection
Stores payment transactions:
```
{
  "_id": ObjectId,
  "customer_id": "user_id",
  "admin_id": "admin_id",
  "order_id": "order_id",
  "amount": 150.00,
  "payment_method": "gpay",
  "status": "pending|completed",
  "upi_id": "upi@bank",
  "bank_account": "account",
  "ifsc": "code",
  "account_holder": "name",
  "created_at": "ISO_DATETIME",
  "updated_at": "ISO_DATETIME"
}
```

### `payment_methods` Collection
Stores available payment methods:
```
{
  "_id": ObjectId,
  "type": "available_methods",
  "methods": [
    {
      "id": "gpay",
      "name": "Google Pay",
      "enabled": true
    },
    ...
  ]
}
```

## QR Code Generation

The `/api/payment/<transaction_id>/scan` endpoint provides UPI string that can be converted to QR code.

**Frontend Implementation Example (JavaScript):**
```javascript
// First, fetch scanner data
const response = await fetch(`/api/payment/${transactionId}/scan`);
const data = await response.json();

// Use a QR code library (e.g., qrcode.js) to generate QR
QRCode.toDataURL(data.scanner_data.qr_data, {
  errorCorrectionLevel: 'H',
  type: 'image/png',
  width: 300,
}).then(url => {
  // Display QR code
  document.getElementById('qr-code').src = url;
});
```

## Error Handling

All endpoints return standard responses:

**Success:**
```json
{
  "success": true,
  "data": {...}
}
```

**Error:**
```json
{
  "success": false,
  "message": "Error description"
}
```

## Security Notes

1. All payment endpoints require authentication (Bearer token)
2. Customers can only access their own payment data
3. Payment verification is restricted to admin
4. UPI IDs and bank details are encrypted in database
5. All transactions are logged in the history collection

## Testing Payments

1. Create admin account and configure payment methods
2. Create customer account and order
3. Initiate payment with valid order_id
4. Get scanner data and verify payment details
5. Admin verifies payment when completed
6. Check payment summary

## Troubleshooting

### "Payment method not configured by admin"
- Admin needs to configure payment methods via `/api/admin/payment-config`

### "Payment method not enabled"
- Admin must include the payment method in `enabled_methods` list

### Invalid Transaction ID
- Verify transaction_id format and that it exists in database

### QR Code not generating
- Ensure `qr_data` is valid UPI string
- Check QR code library is properly configured
