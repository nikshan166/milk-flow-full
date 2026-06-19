# MilkFlow Login Credentials

## Test Accounts

### 1. ADMIN Account
- **Email:** nikshanch10@gmail.com
- **Password:** 9121933ch
- **Role:** Admin (Full access to all features)
- **Status:** Approved ✓
- **Access:** Can approve farmers, manage prices, view reports

### 2. FARMER Account
- **Email:** farmer@milk.com
- **Password:** farmer123
- **Role:** Farmer (Milk supplier)
- **Status:** Pending (⏳ Needs admin approval to access app)
- **Access:** Can submit milk collections (once approved)

### 3. CUSTOMER Account
- **Email:** customer@milk.com
- **Password:** customer123
- **Role:** Customer (Milk buyer)
- **Status:** Approved ✓
- **Access:** Can view available milk and place orders

---

## Login Page
Open http://localhost:8080 in your browser and use any of the credentials above to test.

## Features by Role

### Admin Dashboard
- View pending farmer approvals
- Set milk price per liter
- View all transactions and reports
- Manage user accounts

### Farmer Dashboard (once approved)
- Submit daily milk collections
- View collection history
- Track payments
- See price per liter

### Customer Dashboard
- Browse available milk
- Place orders
- View order history
- Make payments

---

## API Testing
All endpoints support JWT Bearer token authentication.
Example: 
```
Authorization: Bearer <token>
```

Login endpoint: `POST /api/login`
- Returns JWT token for API calls
- Token valid for all authenticated endpoints
