#!/usr/bin/env python
"""Test all user logins"""
import json
import urllib.request
import urllib.error

API_BASE = 'http://localhost:8080'

# Test users
test_accounts = [
    ('admin@milk.com', 'admin123', 'Admin'),
    ('farmer@milk.com', 'farmer123', 'Farmer'),
    ('customer@milk.com', 'customer123', 'Customer'),
]

print('Testing Login for All User Roles')
print('=' * 70)

for email, password, user_type in test_accounts:
    try:
        payload = json.dumps({'email': email, 'password': password}).encode()
        req = urllib.request.Request(
            f'{API_BASE}/api/login',
            data=payload,
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            if data.get('success'):
                user = data['user']
                status = 'Approved' if user['approved'] else 'Pending'
                print(f"\n✓ {user_type} Login Success")
                print(f"  Email: {user['email']}")
                print(f"  Role: {user['role']}")
                print(f"  Status: {status}")
                print(f"  Token: {user['token'][:30]}...")
            else:
                print(f"\n✗ {user_type} Login Failed: {data.get('message')}")
    except urllib.error.HTTPError as e:
        print(f"\n✗ {user_type} Login Error: HTTP {e.code}")
    except Exception as e:
        print(f"\n✗ {user_type} Login Exception: {e}")

print("\n" + "=" * 70)
print("Login Summary:")
print("- Admin (admin@milk.com / admin123) -> Full access")
print("- Farmer (farmer@milk.com / farmer123) -> Needs admin approval")
print("- Customer (customer@milk.com / customer123) -> Approved")
