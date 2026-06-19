# MySQL Setup Guide for MilkFlow

## Prerequisites
- MySQL Server must be installed on your system
- Python 3.8+ with pip installed

## Installation Steps

### 1. Install MySQL Server
If you haven't installed MySQL, download and install from:
- **Windows**: https://dev.mysql.com/downloads/mysql/
- **macOS**: Use Homebrew: `brew install mysql`
- **Linux**: `sudo apt-get install mysql-server` (Ubuntu/Debian)

### 2. Start MySQL Service
**Windows:**
```
net start MySQL80
```

**macOS/Linux:**
```
mysql.server start
```

### 3. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Database Connection
Edit the `MYSQL_CONFIG` dictionary in `app.py`:
```python
MYSQL_CONFIG = {
    'host': 'localhost',      # Your MySQL host
    'user': 'root',           # Your MySQL username
    'password': 'root',       # Your MySQL password
    'database': 'milkflow',   # Database name
    'raise_on_warnings': True
}
```

### 5. Default Credentials
The default MySQL credentials are:
- **Host**: localhost
- **User**: root
- **Password**: (empty or 'root' if you set one during installation)

### 6. Create MySQL User (Optional but Recommended)
For production, create a dedicated user:
```sql
mysql -u root -p

CREATE USER 'milkflow'@'localhost' IDENTIFIED BY 'milkflow_password';
GRANT ALL PRIVILEGES ON milkflow.* TO 'milkflow'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

Then update `app.py`:
```python
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'milkflow',
    'password': 'milkflow_password',
    'database': 'milkflow',
    'raise_on_warnings': True
}
```

### 7. Run the Application
```bash
python app.py
```

The application will automatically:
- Create the `milkflow` database if it doesn't exist
- Create all necessary tables
- Create default admin user (email: admin@milk.com, password: admin123)

## Troubleshooting

### Error: "No module named 'mysql'"
Solution: Install mysql-connector-python
```bash
pip install mysql-connector-python
```

### Error: "Can't connect to MySQL server"
- Ensure MySQL service is running
- Check host/username/password in MYSQL_CONFIG
- Verify MySQL port is 3306 (default)

### Error: "Access denied for user 'root'@'localhost'"
- Check the password in MYSQL_CONFIG
- If you forgot the password, reset it:
  ```bash
  mysql -u root
  ALTER USER 'root'@'localhost' IDENTIFIED BY 'new_password';
  ```

### Error: "Unknown database 'milkflow'"
The application should automatically create it. If not:
```sql
mysql -u root -p
CREATE DATABASE milkflow;
EXIT;
```

## Database Tables

The application automatically creates:
1. **users** - User accounts (farmers, customers, admin)
2. **milk_collections** - Milk collection records from farmers
3. **orders** - Customer orders
4. **settings** - Application settings (milk price, etc.)
5. **history** - Transaction/activity history

## Default Admin Account
- **Email**: admin@milk.com
- **Password**: admin123
- **Role**: Admin

Change the password after first login!
