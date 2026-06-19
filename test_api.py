import urllib.request
import json

# Test login
data = json.dumps({'email':'admin@milk.com','password':'admin123'}).encode('utf-8')
req = urllib.request.Request('http://127.0.0.1:8080/api/login', data=data, headers={'Content-Type': 'application/json'})
try:
    with urllib.request.urlopen(req) as response:
        print('Login status:', response.getcode())
        print('Login response:', json.loads(response.read().decode()))
except Exception as e:
    print('Login error:', e)

# Test prices
try:
    with urllib.request.urlopen('http://127.0.0.1:8080/api/prices') as response:
        print('Prices status:', response.getcode())
        print('Prices response:', json.loads(response.read().decode()))
except Exception as e:
    print('Prices error:', e)