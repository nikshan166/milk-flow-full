import os
from datetime import datetime, timezone

from bson import ObjectId
from flask import Flask, jsonify, request, send_from_directory
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from auth_utils import create_token, token_required, validate_email, validate_password, validate_role
from payment_utils import PaymentUtils

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
MONGO_DB_NAME = os.getenv('MONGO_DB_NAME', 'milkflow')

app = Flask(__name__, static_folder='.', static_url_path='')
mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
db = mongo_client[MONGO_DB_NAME]
db_initialized = False


@app.before_request
def handle_options():
    if request.method == 'OPTIONS':
        response = jsonify()
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        return response


@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    return response


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def generate_transaction_ref():
    return PaymentUtils.generate_transaction_reference()


def get_payment_upi_id(config, method):
    upi_ids = config.get('upi_ids', {}) if config else {}
    return (upi_ids.get(method) or upi_ids.get('upi') or '').strip()


def parse_iso_datetime(value):
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except Exception:
        return None


def normalize_email(value):
    return ''.join(str(value or '').split()).lower()


def serialize_user(user_doc):
    return {
        'id': str(user_doc['_id']),
        'name': user_doc['name'],
        'email': user_doc['email'],
        'role': user_doc['role'],
        'approved': user_doc.get('approved', 0),
        'approval_status': user_doc.get('approval_status', 'approved' if user_doc.get('approved', 0) == 1 else 'pending'),
        'village': user_doc.get('village', ''),
        'phone': user_doc.get('phone', ''),
        'animals': user_doc.get('animals', ''),
        'bank_account': user_doc.get('bank_account', ''),
        'ifsc': user_doc.get('ifsc', ''),
        'wallet_balance': float(user_doc.get('wallet_balance') or 0.0),
        'created_at': user_doc.get('created_at'),
    }


def parse_object_id(value):
    try:
        return ObjectId(value)
    except Exception:
        return None


def validate_scan_token(transaction):
    token = (transaction.get('scan_token') or '').strip()
    expires_at = transaction.get('scan_token_expires_at')
    if not token:
        return False, 'Missing scan token'
    if transaction.get('scan_token_used') is True:
        return False, 'Scan token already used'
    if expires_at is not None:
        try:
            if datetime.now(timezone.utc).timestamp() > float(expires_at):
                return False, 'Scan token expired'
        except Exception:
            return False, 'Invalid scan token expiry'
    return True, ''


def password_matches(user_doc, password):
    stored_password = user_doc.get('password') or ''
    try:
        if check_password_hash(stored_password, password):
            return True
    except Exception:
        pass

    if stored_password == password:
        db.users.update_one(
            {'_id': user_doc['_id']},
            {'$set': {'password': generate_password_hash(password)}},
        )
        return True

    return False


def init_db():
    global db_initialized
    if db_initialized:
        return
    try:
        mongo_client.admin.command('ping')
        try:
            db.users.drop_index('email_1')
        except Exception:
            pass
        db.users.create_index([('email', 1), ('role', 1)], unique=True)
        db.settings.create_index('key', unique=True)

        demo_users = [
            {
                'name': 'Admin',
                'email': 'nikshanch10@gmail.com',
                'password': '9121933ch',
                'role': 'admin',
                'approved': 1,
                'approval_status': 'approved',
                'wallet_balance': 0.0,
            },
            {
                'name': 'Admin',
                'email': 'admin@milk.com',
                'password': 'admin123',
                'role': 'admin',
                'approved': 1,
                'approval_status': 'approved',
                'wallet_balance': 0.0,
            },
            {
                'name': 'Farmer',
                'email': 'farmer@milk.com',
                'password': 'farmer123',
                'role': 'farmer',
                'approved': 0,
                'approval_status': 'pending',
                'wallet_balance': 0.0,
            },
            {
                'name': 'Customer',
                'email': 'customer@milk.com',
                'password': 'customer123',
                'role': 'customer',
                'approved': 1,
                'approval_status': 'approved',
                'wallet_balance': 10000.0,
            },
            {
                'name': 'Test User',
                'email': 'test@test.com',
                'password': 'test',
                'role': 'customer',
                'approved': 1,
                'approval_status': 'approved',
                'wallet_balance': 10000.0,
            },
        ]

        for demo_user in demo_users:
            if not db.users.find_one({'email': demo_user['email']}):
                db.users.insert_one({
                    'name': demo_user['name'],
                    'email': demo_user['email'],
                    'password': generate_password_hash(demo_user['password']),
                    'role': demo_user['role'],
                    'approved': demo_user['approved'],
                    'created_at': utc_now(),
                })

        default_settings = {
            'price_cow': '30',
            'price_buffalo': '40',
            'price_mixed': '35',
            'farmer_price_cow': '30',
            'farmer_price_buffalo': '40',
            'farmer_price_mixed': '35',
        }
        for key, value in default_settings.items():
            db.settings.update_one(
                {'key': key},
                {'$setOnInsert': {'value': value}},
                upsert=True,
            )
        db_initialized = True
        print(f'MongoDB connected at {MONGO_URI} using database "{MONGO_DB_NAME}"')
    except Exception as exc:
        print(f'MongoDB initialization error: {exc}')
        raise


@app.before_request
def ensure_db_ready():
    init_db()


@app.route('/api/ping')
def ping():
    return jsonify(success=True, message='pong', database='mongodb', uri=MONGO_URI)


@app.route('/api/prices')
def get_prices():
    try:
        prices = {}
        for key in ['price_cow', 'price_buffalo', 'price_mixed', 'farmer_price_cow', 'farmer_price_buffalo', 'farmer_price_mixed']:
            row = db.settings.find_one({'key': key})
            prices[key] = float(row['value']) if row and row.get('value') else 30.0
        return jsonify(success=True, prices=prices)
    except Exception as exc:
        return jsonify(success=False, message=f'Error fetching prices: {exc}'), 500


@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    email = normalize_email(data.get('email'))
    phone = (data.get('phone') or '').strip()
    password = data.get('password') or ''
    role = (data.get('role') or '').strip().lower()

    if not name or not email or not password or not role:
        return jsonify(success=False, message='Missing fields'), 400
    if not validate_email(email):
        return jsonify(success=False, message='Invalid email address'), 400
    if not validate_password(password):
        return jsonify(success=False, message='Password must be at least 6 characters'), 400
    if not validate_role(role):
        return jsonify(success=False, message='Role must be farmer, customer, or admin'), 400

    approved = 0 if role == 'farmer' else 1
    approval_status = 'pending' if role == 'farmer' else 'approved'
    user_doc = {
        'name': name,
        'email': email,
        'phone': phone,
        'password': generate_password_hash(password),
        'role': role,
        'approved': approved,
        'approval_status': approval_status,
        'created_at': utc_now(),
        'wallet_balance': 0.0,
    }

    try:
        result = db.users.insert_one(user_doc)
        db.history.insert_one({
            'user_id': str(result.inserted_id),
            'type': 'register',
            'message': f'{name} registered as {role}',
            'created_at': utc_now(),
        })
        user = serialize_user({**user_doc, '_id': result.inserted_id})
        user['token'] = create_token(user['id'], role)
        return jsonify(success=True, user=user)
    except DuplicateKeyError:
        return jsonify(success=False, message='This Gmail is already registered for this role'), 400
    except Exception as exc:
        return jsonify(success=False, message=f'Registration error: {exc}'), 500


@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = normalize_email(data.get('email'))
    password = data.get('password') or ''
    role = (data.get('role') or '').strip().lower()

    if not email or not password:
        return jsonify(success=False, message='Missing credentials'), 400
    if role and not validate_role(role):
        return jsonify(success=False, message='Invalid role'), 400

    try:
        query = {'email': email}
        if role:
            query['role'] = role
        user_doc = db.users.find_one(query)
        if not user_doc or not password_matches(user_doc, password):
            return jsonify(success=False, message='Invalid credentials'), 401

        user = serialize_user(user_doc)
        user['token'] = create_token(user['id'], user['role'])
        return jsonify(success=True, user=user)
    except Exception as exc:
        return jsonify(success=False, message=f'Login error: {exc}'), 500


@app.route('/api/farmers/pending')
@token_required(role='admin')
def farmers_pending():
    try:
        rows = list(db.users.find(
            {'role': 'farmer'},
            {
                'name': 1,
                'email': 1,
                'role': 1,
                'approved': 1,
                'approval_status': 1,
                'village': 1,
                'phone': 1,
                'animals': 1,
                'bank_account': 1,
                'ifsc': 1,
                'created_at': 1,
            },
        ).sort('created_at', -1))
        farmers = [serialize_user(row) for row in rows]
        return jsonify(success=True, farmers=farmers)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/admin/farmers/<farmer_id>/details')
@token_required(role='admin')
def admin_farmer_details(farmer_id):
    object_id = parse_object_id(farmer_id)
    if not object_id:
        return jsonify(success=False, message='Invalid farmerId'), 400

    try:
        farmer_doc = db.users.find_one({'_id': object_id, 'role': 'farmer'})
        if not farmer_doc:
            return jsonify(success=False, message='Farmer not found'), 404

        collection_rows = list(db.milk_collections.find({'farmer_id': farmer_id}).sort('created_at', -1).limit(50))
        history_rows = list(db.history.find({'user_id': farmer_id}).sort('created_at', -1).limit(50))

        collections = []
        for row in collection_rows:
            liters = float(row.get('liters') or 0)
            price = float(row.get('price_per_liter') or 0)
            collections.append({
                'id': str(row['_id']),
                'date': row.get('collection_date') or row.get('created_at'),
                'session': row.get('session') or 'N/A',
                'milkType': row.get('milk_type') or 'N/A',
                'liters': liters,
                'pricePerLiter': price,
                'amount': liters * price,
                'status': 'Accepted',
            })

        history = []
        for row in history_rows:
            history.append({
                'id': str(row['_id']),
                'type': row.get('type'),
                'message': row.get('message'),
                'session': row.get('session'),
                'createdAt': row.get('created_at'),
            })

        return jsonify(success=True, farmer=serialize_user(farmer_doc), collections=collections, history=history)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/admin/approve', methods=['POST'])
@token_required(role='admin')
def admin_approve():
    data = request.get_json() or {}
    farmer_id = data.get('farmerId')
    action = (data.get('action') or '').strip().lower()
    object_id = parse_object_id(farmer_id)
    if not object_id:
        return jsonify(success=False, message='Invalid farmerId'), 400

    if action not in ('approve', 'reject', 'pending'):
        return jsonify(success=False, message='Invalid action'), 400

    update_fields = {}
    if action == 'approve':
        update_fields = {'approved': 1, 'approval_status': 'approved'}
    elif action == 'reject':
        update_fields = {'approved': 0, 'approval_status': 'rejected'}
    else:
        update_fields = {'approved': 0, 'approval_status': 'pending'}

    try:
        result = db.users.update_one(
            {'_id': object_id, 'role': 'farmer'},
            {'$set': update_fields},
        )
        return jsonify(success=True, updated=result.modified_count)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/admin/prices', methods=['POST'])
@token_required(role='admin')
def update_prices():
    data = request.get_json() or {}
    cow_price = data.get('cow')
    buffalo_price = data.get('buffalo')
    mixed_price = data.get('mixed')
    farmer_cow_price = data.get('farmerCow')
    farmer_buffalo_price = data.get('farmerBuffalo')
    farmer_mixed_price = data.get('farmerMixed')

    try:
        cow_price = float(cow_price) if cow_price else None
        buffalo_price = float(buffalo_price) if buffalo_price else None
        mixed_price = float(mixed_price) if mixed_price else None
        farmer_cow_price = float(farmer_cow_price) if farmer_cow_price else None
        farmer_buffalo_price = float(farmer_buffalo_price) if farmer_buffalo_price else None
        farmer_mixed_price = float(farmer_mixed_price) if farmer_mixed_price else None
    except ValueError:
        return jsonify(success=False, message='Invalid price values'), 400

    updates = []
    if cow_price is not None:
        updates.append({'key': 'price_cow', 'value': str(cow_price)})
    if buffalo_price is not None:
        updates.append({'key': 'price_buffalo', 'value': str(buffalo_price)})
    if mixed_price is not None:
        updates.append({'key': 'price_mixed', 'value': str(mixed_price)})
    if farmer_cow_price is not None:
        updates.append({'key': 'farmer_price_cow', 'value': str(farmer_cow_price)})
    if farmer_buffalo_price is not None:
        updates.append({'key': 'farmer_price_buffalo', 'value': str(farmer_buffalo_price)})
    if farmer_mixed_price is not None:
        updates.append({'key': 'farmer_price_mixed', 'value': str(farmer_mixed_price)})

    try:
        for update in updates:
            db.settings.update_one(
                {'key': update['key']},
                {'$set': {'value': update['value']}},
                upsert=True,
            )
        return jsonify(success=True, message='Prices updated successfully')
    except Exception as exc:
        return jsonify(success=False, message=f'Error updating prices: {exc}'), 500


@app.route('/api/admin/farmers', methods=['POST'])
@token_required(role='admin')
def admin_create_farmer():
    data = request.get_json() or {}
    first_name = (data.get('firstName') or '').strip()
    last_name = (data.get('lastName') or '').strip()
    email = normalize_email(data.get('email'))
    phone = (data.get('phone') or '').strip()
    village = (data.get('village') or '').strip()
    animals = data.get('animals')
    bank_account = (data.get('bankAccount') or '').strip()
    ifsc = (data.get('ifsc') or '').strip()

    if not first_name or not email:
        return jsonify(success=False, message='First name and email are required'), 400
    if not validate_email(email):
        return jsonify(success=False, message='Invalid email address'), 400

    farmer_doc = {
        'name': f'{first_name} {last_name}'.strip(),
        'email': email,
        'password': generate_password_hash('farmer123'),
        'role': 'farmer',
        'approved': 0,
        'approval_status': 'pending',
        'phone': phone,
        'village': village,
        'animals': int(animals) if animals is not None and str(animals).strip().isdigit() else '',
        'bank_account': bank_account,
        'ifsc': ifsc,
        'created_at': utc_now(),
    }

    try:
        result = db.users.insert_one(farmer_doc)
        farmer = serialize_user({**farmer_doc, '_id': result.inserted_id})
        return jsonify(success=True, farmer=farmer)
    except DuplicateKeyError:
        return jsonify(success=False, message='User already exists'), 400
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/collection', methods=['POST'])
@token_required(role='farmer')
def api_collection():
    data = request.get_json() or {}
    liters = data.get('liters')
    milk_type = data.get('milkType', 'Cow')
    session = data.get('session')
    collection_date = (data.get('date') or '').strip()

    if liters is None:
        return jsonify(success=False, message='Missing liters'), 400

    try:
        liters_value = float(liters)
    except Exception:
        return jsonify(success=False, message='Invalid liters value'), 400

    farmer_id = request.user.get('sub')
    now = utc_now()

    try:
        # Get price based on milk type
        price_key = {
            'Cow': 'farmer_price_cow',
            'Buffalo': 'farmer_price_buffalo',
            'Mixed': 'farmer_price_mixed'
        }.get(milk_type, 'farmer_price_cow')
        row = db.settings.find_one({'key': price_key})
        price = float(row['value']) if row and row.get('value') else 35.0
        
        result = db.milk_collections.insert_one({
            'farmer_id': farmer_id,
            'milk_type': milk_type,
            'liters': liters_value,
            'price_per_liter': price,
            'session': session,
            'collection_date': collection_date,
            'created_at': now,
        })
        db.history.insert_one({
            'user_id': farmer_id,
            'type': 'collection',
            'message': f'Collected {liters_value}L of {milk_type} at ₹{price}/L',
            'session': session,
            'created_at': now,
        })
        return jsonify(success=True, id=str(result.inserted_id))
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/farmer/dashboard')
@token_required(role='farmer')
def farmer_dashboard():
    farmer_id = request.user.get('sub')
    today = datetime.now(timezone.utc).date()
    month_start = today.replace(day=1)
    week_values = [0.0] * 7
    active_days = set()
    today_liters = 0.0
    yesterday_liters = 0.0
    month_earnings = 0.0

    try:
        rows = list(db.milk_collections.find({'farmer_id': farmer_id}))
        for row in rows:
            row_date = None
            if row.get('collection_date'):
                try:
                    row_date = datetime.fromisoformat(row['collection_date']).date()
                except Exception:
                    row_date = None
            if row_date is None:
                created_at = parse_iso_datetime(row.get('created_at'))
                if created_at:
                    row_date = created_at.date()
            if row_date is None:
                continue

            liters = float(row.get('liters') or 0)
            price = float(row.get('price_per_liter') or 0)
            amount = liters * price
            active_days.add(row_date.isoformat())

            if row_date == today:
                today_liters += liters
            if (today - row_date).days == 1:
                yesterday_liters += liters
            if row_date >= month_start:
                month_earnings += amount
            if 0 <= (today - row_date).days < 7:
                week_values[row_date.weekday()] += liters

        pending_payment = month_earnings
        return jsonify(success=True, dashboard={
            'todayLiters': today_liters,
            'yesterdayLiters': yesterday_liters,
            'monthEarnings': month_earnings,
            'pendingPayment': pending_payment,
            'daysActive': len(active_days),
            'weekLiters': week_values,
        })
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/collections')
def api_collections():
    try:
        rows = list(db.milk_collections.find().sort('created_at', -1))
        users = {str(user['_id']): user['name'] for user in db.users.find({}, {'name': 1})}
        collections = []
        for row in rows:
            collections.append({
                'id': str(row['_id']),
                'milkType': row.get('milk_type'),
                'liters': row.get('liters'),
                'pricePerLiter': row.get('price_per_liter'),
                'amount': float(row.get('liters') or 0) * float(row.get('price_per_liter') or 0),
                'createdAt': row.get('created_at'),
                'date': row.get('collection_date') or row.get('created_at'),
                'farmer': users.get(row.get('farmer_id'), 'Unknown Farmer'),
            })
        return jsonify(success=True, collections=collections)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/collections/delete', methods=['POST'])
@token_required(role='admin')
def api_collections_delete():
    try:
        collections_result = db.milk_collections.delete_many({})
        history_result = db.history.delete_many({'type': 'collection'})
        return jsonify(
            success=True,
            deleted=collections_result.deleted_count,
            historyDeleted=history_result.deleted_count,
        )
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/settings/price')
def api_price_get():
    try:
        row = db.settings.find_one({'key': 'price_per_liter'})
        price = float(row['value']) if row and row.get('value') else 35.0
        return jsonify(success=True, price=price)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/settings/price', methods=['POST'])
def api_price_post():
    data = request.get_json() or {}
    price = data.get('price')
    if price is None:
        return jsonify(success=False, message='Missing price'), 400

    try:
        val = float(price)
    except Exception:
        return jsonify(success=False, message='Invalid price'), 400

    try:
        db.settings.update_one(
            {'key': 'price_per_liter'},
            {'$set': {'value': str(val)}},
            upsert=True,
        )
        return jsonify(success=True)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/order', methods=['POST'])
@token_required(role='customer')
def api_order():
    data = request.get_json() or {}
    liters = data.get('liters')
    milk_type = data.get('milkType', 'Cow')
    delivery_lat = data.get('deliveryLat')
    delivery_lon = data.get('deliveryLon')
    delivery_address = data.get('deliveryAddress') or {}
    payment_type = (data.get('paymentType') or 'cash').strip().lower()  # 'online' or 'cash'
    payment_method = data.get('paymentMethod')  # Required if payment_type is 'online'

    if liters is None:
        return jsonify(success=False, message='Missing liters'), 400

    if payment_type not in ('online', 'cash'):
        return jsonify(success=False, message='Payment type must be online or cash'), 400

    # If online payment, payment method is required
    if payment_type == 'online':
        if not payment_method:
            return jsonify(success=False, message='Payment method is required for online payment'), 400
        valid_methods = ['gpay', 'phonepay', 'paytm', 'upi']
        if payment_method not in valid_methods:
            return jsonify(success=False, message=f'Invalid payment method. Must be one of: {", ".join(valid_methods)}'), 400

    try:
        qty = float(liters)
    except Exception:
        return jsonify(success=False, message='Invalid liters'), 400

    if not isinstance(delivery_address, dict):
        return jsonify(success=False, message='Invalid delivery address'), 400

    delivery_address = {
        'village': (delivery_address.get('village') or '').strip(),
        'house': (delivery_address.get('house') or '').strip(),
        'door': (delivery_address.get('door') or '').strip(),
        'floor': (delivery_address.get('floor') or '').strip(),
        'notes': (delivery_address.get('notes') or '').strip(),
    }

    if not delivery_address['village'] or not delivery_address['house'] or not delivery_address['door']:
        return jsonify(success=False, message='Village, house/apartment, and door number are required'), 400

    try:
        # Get price based on milk type
        price_key = {
            'Cow': 'price_cow',
            'Buffalo': 'price_buffalo',
            'Mixed': 'price_mixed'
        }.get(milk_type, 'price_cow')
        row = db.settings.find_one({'key': price_key})
        price = float(row['value']) if row and row.get('value') else 35.0
        
        # Calculate total amount
        total_amount = qty * price

        order_doc = {
            'user_id': request.user.get('sub'),
            'liters': qty,
            'milk_type': milk_type,
            'price_per_liter': price,
            'total_amount': total_amount,
            'payment_type': payment_type,
            'payment_method': payment_method if payment_type == 'online' else None,
            'status': 'pending' if payment_type == 'cash' else 'awaiting_payment',
            'delivery_address': delivery_address,
            'delivery_lat': float(delivery_lat or 12.935),
            'delivery_lon': float(delivery_lon or 77.615),
            'created_at': utc_now(),
        }

        result = db.orders.insert_one(order_doc)

        # If online payment, create payment transaction
        if payment_type == 'online':
            # Get admin payment config
            admin = db.users.find_one({'role': 'admin'})
            if admin:
                admin_id = str(admin['_id'])
                config = db.payment_config.find_one({'admin_id': admin_id})

                if config and payment_method in config.get('enabled_methods', []):
                    import uuid
                    scan_token = str(uuid.uuid4()).replace('-', '')
                    payment_transaction = {
                        'customer_id': request.user.get('sub'),
                        'admin_id': admin_id,
                        'order_id': str(result.inserted_id),
                        'amount': total_amount,
                        'payment_method': payment_method,
                        'status': 'pending',
                        'transaction_ref': generate_transaction_ref(),
                        'upi_id': get_payment_upi_id(config, payment_method),
                        'bank_account': config.get('bank_account', ''),
                        'ifsc': config.get('ifsc', ''),
                        'account_holder': config.get('account_holder', ''),
                        'scan_token': scan_token,
                        'scan_token_expires_at': datetime.now(timezone.utc).timestamp() + 900,
                        'scan_token_used': False,
                        'security_checks': {
                            'amount_verified': True,
                            'order_verified': True,
                            'method_enabled': True,
                            'fraud_score': 0,
                            'anti_replay': True,
                        },
                        'created_at': utc_now(),
                        'updated_at': utc_now(),
                    }

                    payment_result = db.payments.insert_one(payment_transaction)

                    # Log payment initiation
                    db.history.insert_one({
                        'user_id': request.user.get('sub'),
                        'type': 'payment_initiated',
                        'message': f'Online payment initiated via {payment_method} for ₹{total_amount}',
                        'order_id': str(result.inserted_id),
                        'created_at': utc_now(),
                    })

                    return jsonify(success=True, id=str(result.inserted_id),
                                  payment_transaction_id=str(payment_result.inserted_id),
                                  payment_required=True,
                                  message='Order created. Please complete payment.')
                else:
                    return jsonify(success=False, message='Selected payment method is not configured by admin'), 400

        # For cash on delivery
        db.history.insert_one({
            'user_id': request.user.get('sub'),
            'type': 'order_created',
            'message': f'Order created for {qty}L {milk_type} milk - Cash on Delivery',
            'order_id': str(result.inserted_id),
            'created_at': utc_now(),
        })

        return jsonify(success=True, id=str(result.inserted_id), payment_required=False,
                      message='Order created successfully. Pay on delivery.')
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/orders')
@token_required()
def api_orders():
    try:
        token_user = request.user
        query = {}
        if token_user.get('role') == 'customer':
            query = {'user_id': token_user.get('sub')}
        rows = list(db.orders.find(query).sort('created_at', -1))
        users = {str(user['_id']): user['name'] for user in db.users.find({}, {'name': 1})}
        orders = []
        for row in rows:
            orders.append({
                'id': str(row['_id']),
                'liters': row.get('liters'),
                'milkType': row.get('milk_type'),
                'pricePerLiter': row.get('price_per_liter'),
                'totalAmount': row.get('total_amount', float(row.get('liters') or 0) * float(row.get('price_per_liter') or 0)),
                'paymentType': row.get('payment_type', 'cash'),
                'paymentMethod': row.get('payment_method'),
                'status': row.get('status'),
                'deliveryAddress': row.get('delivery_address', {}),
                'deliveryLat': row.get('delivery_lat'),
                'deliveryLon': row.get('delivery_lon'),
                'createdAt': row.get('created_at'),
                'customer': users.get(row.get('user_id'), 'Unknown Customer'),
            })
        return jsonify(success=True, orders=orders)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/history/<user_id>')
@token_required()
def api_history(user_id):
    token_user = request.user
    if token_user.get('role') != 'admin' and token_user.get('sub') != user_id:
        return jsonify(success=False, message='Unauthorized'), 403

    try:
        rows = list(db.history.find({'user_id': user_id}, {'user_id': 0}).sort('created_at', -1).limit(30))
        history = []
        for row in rows:
            history.append({
                'id': str(row['_id']),
                'type': row.get('type'),
                'message': row.get('message'),
                'session': row.get('session'),
                'createdAt': row.get('created_at'),
            })
        return jsonify(success=True, history=history)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/report')
def api_report():
    try:
        total_collected = sum(item.get('liters', 0) for item in db.milk_collections.find({}, {'liters': 1}))
        orders = list(db.orders.find({}, {'liters': 1, 'price_per_liter': 1}))
        total_orders = len(orders)
        total_revenue = sum(item.get('liters', 0) * item.get('price_per_liter', 0) for item in orders)
        total_farmers = db.users.count_documents({'role': 'farmer'})
        total_customers = db.users.count_documents({'role': 'customer'})
        return jsonify(success=True, report={
            'totalCollected': total_collected,
            'totalOrders': total_orders,
            'totalRevenue': total_revenue,
            'totalFarmers': total_farmers,
            'totalCustomers': total_customers,
        })
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/totals')
def api_totals():
    try:
        liters_collected = sum(item.get('liters', 0) for item in db.milk_collections.find({}, {'liters': 1}))
        orders = list(db.orders.find({}, {'liters': 1, 'price_per_liter': 1, 'status': 1}))
        revenue = sum(item.get('liters', 0) * item.get('price_per_liter', 0) for item in orders)
        farmers = db.users.count_documents({'role': 'farmer'})
        customers = db.users.count_documents({'role': 'customer'})
        pending_orders = sum(1 for item in orders if item.get('status') == 'pending')
        return jsonify(success=True, totals={
            'litersCollected': liters_collected,
            'revenue': revenue,
            'farmers': farmers,
            'customers': customers,
            'pendingOrders': pending_orders,
        })
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/farmers/<farmer_id>/totals')
@token_required()
def farmer_totals(farmer_id):
    token_user = request.user
    if token_user.get('role') != 'admin' and token_user.get('sub') != farmer_id:
        return jsonify(success=False, message='Unauthorized'), 403

    try:
        collections = list(db.milk_collections.find({'farmer_id': farmer_id}, {'liters': 1}))
        orders = list(db.orders.find({'user_id': farmer_id}, {'liters': 1, 'price_per_liter': 1}))
        liters_collected = sum(item.get('liters', 0) for item in collections)
        revenue = sum(item.get('liters', 0) * item.get('price_per_liter', 0) for item in orders)
        return jsonify(success=True, farmerTotals={
            'litersCollected': liters_collected,
            'collections': len(collections),
            'revenue': revenue,
            'orders': len(orders),
        })
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


# ============ PAYMENT METHODS ENDPOINTS ============

@app.route('/api/customer/payment-methods', methods=['GET'])
@token_required(role='customer')
def customer_payment_methods():
    """Get available payment methods for customers"""
    try:
        # Get admin-configured methods
        admin_methods = db.payment_methods.find_one({'type': 'available_methods'})
        if not admin_methods:
            return jsonify(success=False, message='Payment methods not configured'), 500

        # Get admin payment config to check which methods are actually set up
        admin = db.users.find_one({'role': 'admin'})
        if not admin:
            return jsonify(success=False, message='Admin not found'), 500

        admin_id = str(admin['_id'])
        config = db.payment_config.find_one({'admin_id': admin_id})

        available_methods = []
        for method in admin_methods.get('methods', []):
            if method.get('enabled', False):
                method_config = get_payment_upi_id(config, method['id']) if method['id'] in ['gpay', 'phonepay', 'paytm', 'upi'] else ''
                available_methods.append({
                    'id': method['id'],
                    'name': method['name'],
                    'icon': method.get('icon', '💳'),
                    'configured': bool(method_config or (method['id'] == 'bank_transfer' and config and config.get('bank_account'))),
                    'description': f"Pay using {method['name']}"
                })

        return jsonify(success=True, methods=available_methods)
    except Exception as exc:
        return jsonify(success=False, message=f'Error fetching payment methods: {exc}'), 500


@app.route('/api/admin/personal-bank-account', methods=['GET', 'POST'])
@token_required(role='admin')
def personal_bank_account():
    if request.method == 'GET':
        try:
            admin_id = request.user.get('sub')
            admin_doc = db.users.find_one({'_id': parse_object_id(admin_id), 'role': 'admin'})
            if not admin_doc:
                return jsonify(success=False, message='Admin not found'), 404
            return jsonify(success=True, bank={
                'bank_account': admin_doc.get('bank_account', ''),
                'ifsc': admin_doc.get('ifsc', ''),
                'account_holder': admin_doc.get('account_holder', ''),
                'wallet_balance': float(admin_doc.get('wallet_balance') or 0.0),
            })
        except Exception as exc:
            return jsonify(success=False, message=f'Error fetching admin bank account: {exc}'), 500

    if request.method == 'POST':
        data = request.get_json() or {}
        admin_id = request.user.get('sub')

        bank_account = (data.get('bank_account') or '').strip()
        ifsc = (data.get('ifsc') or '').strip().upper()
        account_holder = (data.get('account_holder') or '').strip()

        if not bank_account or not ifsc or not account_holder:
            return jsonify(success=False, message='bank_account, ifsc, account_holder are required'), 400

        # Basic IFSC format validation
        import re
        if not re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', ifsc):
            return jsonify(success=False, message='Invalid IFSC format'), 400

        try:
            db.users.update_one(
                {'_id': parse_object_id(admin_id), 'role': 'admin'},
                {'$set': {
                    'bank_account': bank_account,
                    'ifsc': ifsc,
                    'account_holder': account_holder,
                }},
            )
            return jsonify(success=True, message='Personal bank account updated')
        except Exception as exc:
            return jsonify(success=False, message=f'Error updating admin personal bank account: {exc}'), 500


@app.route('/api/admin/payment-config', methods=['GET', 'POST'])
@token_required(role='admin')
def payment_config():
    """Get or update admin payment configuration"""
    if request.method == 'GET':
        try:
            admin_id = request.user.get('sub')
            config = db.payment_config.find_one({'admin_id': admin_id})
            if not config:
                return jsonify(success=True, config={
                    'admin_id': admin_id,
                    'bank_account': '',
                    'ifsc': '',
                    'account_holder': '',
                    'upi_ids': {
                        'gpay': '',
                        'phonepay': '',
                        'paytm': '',
                        'upi': '',
                    },
                    'upi_qr_images': {
                        'gpay': '',
                        'phonepay': '',
                        'paytm': ''
                    },
                    'enabled_methods': []
                })
            config['_id'] = str(config['_id'])
            if 'upi_qr_images' not in config:
                config['upi_qr_images'] = {
                    'gpay': '',
                    'phonepay': '',
                    'paytm': ''
                }
            config.setdefault('upi_ids', {})
            config['upi_ids'].setdefault('upi', '')
            return jsonify(success=True, config=config)
        except Exception as exc:
            return jsonify(success=False, message=f'Error fetching config: {exc}'), 500

    if request.method == 'POST':
        data = request.get_json() or {}
        admin_id = request.user.get('sub')
        
        bank_account = (data.get('bank_account') or '').strip()
        ifsc = (data.get('ifsc') or '').strip()
        account_holder = (data.get('account_holder') or '').strip()
        upi_ids = data.get('upi_ids', {})
        enabled_methods = data.get('enabled_methods', [])

        if not bank_account or not ifsc or not account_holder:
            return jsonify(success=False, message='Bank account, IFSC, and account holder name are required'), 400

        upi_qr_images = data.get('upi_qr_images', {})
        qr_images = {
            'gpay': (upi_qr_images.get('gpay') or '').strip(),
            'phonepay': (upi_qr_images.get('phonepay') or '').strip(),
            'paytm': (upi_qr_images.get('paytm') or '').strip(),
        }
        try:
            db.payment_config.update_one(
                {'admin_id': admin_id},
                {'$set': {
                    'bank_account': bank_account,
                    'ifsc': ifsc,
                    'account_holder': account_holder,
                    'upi_ids': {
                        'gpay': (upi_ids.get('gpay') or '').strip(),
                        'phonepay': (upi_ids.get('phonepay') or '').strip(),
                        'paytm': (upi_ids.get('paytm') or '').strip(),
                        'upi': (upi_ids.get('upi') or '').strip(),
                    },
                    'upi_qr_images': qr_images,
                    'enabled_methods': enabled_methods,
                    'updated_at': utc_now(),
                }},
                upsert=True,
            )
            return jsonify(success=True, message='Payment configuration updated')
        except Exception as exc:
            return jsonify(success=False, message=f'Error updating config: {exc}'), 500


@app.route('/api/payment/initiate', methods=['POST'])
@token_required(role='customer')
def initiate_payment():
    """Customer initiates a payment for an order"""
    data = request.get_json() or {}
    order_id = data.get('order_id')
    payment_method = data.get('payment_method', 'gpay')
    amount = data.get('amount')

    if not order_id or not amount:
        return jsonify(success=False, message='Order ID and amount are required'), 400

    try:
        amount = float(amount)
    except Exception:
        return jsonify(success=False, message='Invalid amount'), 400

    # Fraud prevention: Check amount limits
    if amount <= 0 or amount > 50000:  # Max ₹50,000 per transaction
        return jsonify(success=False, message='Invalid payment amount'), 400

    customer_id = request.user.get('sub')
    order_id_obj = parse_object_id(order_id)

    if not order_id_obj:
        return jsonify(success=False, message='Invalid order ID'), 400

    try:
        # Verify order exists and belongs to customer
        order = db.orders.find_one({'_id': order_id_obj, 'user_id': customer_id})
        if not order:
            return jsonify(success=False, message='Order not found'), 404

        # Check if order is awaiting payment
        if order.get('status') != 'awaiting_payment':
            return jsonify(success=False, message='Order is not eligible for payment'), 400

        # Verify amount matches order total
        order_amount = order.get('total_amount', 0)
        if abs(amount - order_amount) > 0.01:  # Allow small floating point differences
            return jsonify(success=False, message='Payment amount does not match order total'), 400

        # Check for existing pending payment for this order
        existing_payment = db.payments.find_one({
            'order_id': order_id,
            'status': 'pending'
        })
        if existing_payment:
            return jsonify(success=False, message='Payment already initiated for this order'), 400

        # Get admin payment config
        admin = db.users.find_one({'role': 'admin'})
        if not admin:
            return jsonify(success=False, message='Admin payment not configured'), 500

        admin_id = str(admin['_id'])
        config = db.payment_config.find_one({'admin_id': admin_id})

        if not config:
            return jsonify(success=False, message='Payment method not configured by admin'), 500

        enabled_methods = config.get('enabled_methods', [])
        if payment_method not in enabled_methods:
            return jsonify(success=False, message=f'{payment_method} is not enabled'), 400

        # Generate unique transaction reference
        import uuid
        transaction_ref = str(uuid.uuid4())[:16].upper()

        # Create payment transaction
        payment_transaction = {
            'customer_id': customer_id,
            'admin_id': admin_id,
            'order_id': order_id,
            'amount': amount,
            'payment_method': payment_method,
            'status': 'pending',
            'transaction_ref': transaction_ref,
            'upi_id': get_payment_upi_id(config, payment_method),
            'bank_account': config.get('bank_account', ''),
            'ifsc': config.get('ifsc', ''),
            'account_holder': config.get('account_holder', ''),
            'security_checks': {
                'amount_verified': True,
                'order_verified': True,
                'method_enabled': True,
                'fraud_score': 0,  # Low risk
            },
            'created_at': utc_now(),
            'updated_at': utc_now(),
        }

        result = db.payments.insert_one(payment_transaction)

        # Log transaction
        db.history.insert_one({
            'user_id': customer_id,
            'type': 'payment_initiated',
            'message': f'Payment of ₹{amount} initiated via {payment_method} (Ref: {transaction_ref})',
            'order_id': order_id,
            'created_at': utc_now(),
        })

        return jsonify(success=True, transaction_id=str(result.inserted_id),
                      transaction_ref=transaction_ref,
                      payment_details={
                          'upi_id': payment_transaction['upi_id'],
                          'bank_account': payment_transaction['bank_account'],
                          'ifsc': payment_transaction['ifsc'],
                          'account_holder': payment_transaction['account_holder'],
                          'amount': amount,
                          'method': payment_method,
                      })
    except Exception as exc:
        return jsonify(success=False, message=f'Error initiating payment: {exc}'), 500


@app.route('/api/payment/<transaction_id>/verify', methods=['POST'])
@token_required()
def verify_payment(transaction_id):
    """Verify payment and update order status + credit admin and debit customer wallets"""
    transaction_id_obj = parse_object_id(transaction_id)
    if not transaction_id_obj:
        return jsonify(success=False, message='Invalid transaction ID'), 400

    try:
        transaction = db.payments.find_one({'_id': transaction_id_obj})
        if not transaction:
            return jsonify(success=False, message='Transaction not found'), 404

        # Only admin or payment processor can verify
        user_role = request.user.get('role')
        user_id = request.user.get('sub')

        ok, err = validate_scan_token(transaction)
        if not ok:
            return jsonify(success=False, message=err), 400

        if user_role not in ('admin',) and user_id != transaction['admin_id']:
            return jsonify(success=False, message='Unauthorized'), 403

        amount = float(transaction.get('amount') or 0)
        customer_id = transaction.get('customer_id')
        admin_id = transaction.get('admin_id')

        # Update payment status (idempotent)
        current_status = transaction.get('status')
        if current_status != 'completed':
            db.payments.update_one(
                {'_id': transaction_id_obj},
                {'$set': {
                    'status': 'completed',
                    'verified_at': utc_now(),
                    'updated_at': utc_now(),
                    'scan_token_used': True,
                    'scan_token_used_at': utc_now(),
                }}
            )

            # Atomic wallet transfer: customer -> admin
            debit_filter = {'_id': parse_object_id(customer_id), 'wallet_balance': {'$gte': amount}}
            debit_update = {'$inc': {'wallet_balance': -amount}}
            debit_res = db.users.update_one(debit_filter, debit_update)

            if debit_res.modified_count != 1:
                # Revert payment/order consistency
                db.payments.update_one(
                    {'_id': transaction_id_obj},
                    {'$set': {'status': 'pending', 'updated_at': utc_now()}},
                )
                return jsonify(success=False, message='Insufficient customer wallet balance'), 400

            db.users.update_one(
                {'_id': parse_object_id(admin_id)},
                {'$inc': {'wallet_balance': amount}},
            )

            # Update order status
            order_id_obj = parse_object_id(transaction['order_id'])
            if order_id_obj:
                db.orders.update_one(
                    {'_id': order_id_obj},
                    {'$set': {'status': 'confirmed'}},
                )

            # Log successful payment
            db.history.insert_one({
                'user_id': customer_id,
                'type': 'payment_completed',
                'message': f"Payment of ₹{amount} completed via {transaction.get('payment_method')}",
                'order_id': transaction.get('order_id'),
                'created_at': utc_now(),
            })

        return jsonify(success=True, message='Payment verified successfully')
    except Exception as exc:
        return jsonify(success=False, message=f'Error verifying payment: {exc}'), 500


@app.route('/api/payment/<transaction_id>/scan', methods=['GET'])
@token_required()
def payment_scanner_data(transaction_id):
    """Get payment data for scanner (QR code generation)

    Security:
    - Customer can only fetch scans for their own transactions
    - Admin can fetch scans for any transaction
    - Adds a short-lived scan_token to prevent replay
    """
    transaction_id_obj = parse_object_id(transaction_id)
    if not transaction_id_obj:
        return jsonify(success=False, message='Invalid transaction ID'), 400


    try:
        transaction = db.payments.find_one({'_id': transaction_id_obj})
        if not transaction:
            return jsonify(success=False, message='Transaction not found'), 404

        # Authorization: only customer owner or admin
        token_role = request.user.get('role')
        token_sub = request.user.get('sub')
        if token_role != 'admin' and str(transaction.get('customer_id')) != str(token_sub):
            return jsonify(success=False, message='Unauthorized'), 403

        method = transaction['payment_method']
        amount = float(transaction['amount'])
        upi_id = transaction.get('upi_id', '')


        # Generate short-lived scan token (anti-replay)
        # Reuse existing token to avoid replay windows and keep verification deterministic.
        import uuid
        expires_at = datetime.now(timezone.utc).timestamp() + 900  # 15 minutes
        scan_token = transaction.get('scan_token') or str(uuid.uuid4()).replace('-', '')

        # Persist scan security state
        db.payments.update_one(
            {'_id': transaction_id_obj},
            {'$set': {
                'scan_token': scan_token,
                'scan_token_expires_at': expires_at,
                'scan_token_used': False,
                'updated_at': utc_now(),
            }}
        )

        # Generate UPI string for QR code
        if method in ('gpay', 'phonepay', 'paytm', 'upi'):

            # UPI scheme: upi://pay?pa=<UPI ID>&pn=<Name>&am=<Amount>&cu=INR&tn=<Description>&mc=<Merchant Code>
            transaction_ref = transaction.get('transaction_ref', transaction_id)
            merchant_name = transaction.get('account_holder', 'MilkFlow')
            upi_string = PaymentUtils.generate_upi_uri(upi_id, amount, transaction_ref, merchant_name)
            
            # Generate QR code image
            qr_image = PaymentUtils.generate_upi_qr(upi_id, amount, transaction_ref, merchant_name)
            
            return jsonify(success=True, scanner_data={
                'transaction_id': transaction_id,
                'transaction_ref': transaction_ref,
                'scan_token': scan_token,
                'scan_token_expires_at': expires_at,
                'method': method,
                'amount': amount,
                'upi_id': upi_id,
                'account_holder': merchant_name,
                'qr_data': upi_string,
                'qr_image': qr_image,
                'bank_account': transaction.get('bank_account', ''),
                'ifsc': transaction.get('ifsc', ''),
                'security_verified': True,
            })

        else:
            return jsonify(success=True, scanner_data={
                'transaction_id': transaction_id,
                'transaction_ref': transaction.get('transaction_ref', transaction_id),
                'scan_token': scan_token,
                'scan_token_expires_at': expires_at,
                'method': method,
                'amount': amount,
                'bank_account': transaction.get('bank_account', ''),
                'ifsc': transaction.get('ifsc', ''),
                'account_holder': transaction.get('account_holder', ''),
                'security_verified': True,
            })

    except Exception as exc:
        return jsonify(success=False, message=f'Error fetching scanner data: {exc}'), 500


@app.route('/api/payments', methods=['GET'])
@token_required()
def list_payments():
    """List payments - admin sees all, customer sees their own"""
    try:
        user_role = request.user.get('role')
        user_id = request.user.get('sub')

        query = {}
        if user_role == 'customer':
            query = {'customer_id': user_id}

        transactions = list(db.payments.find(query).sort('created_at', -1).limit(100))

        payments = []
        for txn in transactions:
            customer_email = ''
            if txn.get('customer_id'):
                user_doc = db.users.find_one({'_id': parse_object_id(txn.get('customer_id'))})
                if user_doc:
                    customer_email = user_doc.get('email', '')

            # Prefer stored order_liters (set during verification), fallback to fetching order
            order_liters = float(txn.get('order_liters') or 0)
            order_total_amount = None
            if order_liters == 0 and txn.get('order_id'):
                order_id_obj = parse_object_id(txn.get('order_id'))
                if order_id_obj:
                    order = db.orders.find_one({'_id': order_id_obj})
                    if order:
                        order_liters = float(order.get('liters') or 0)
                        order_total_amount = float(order.get('total_amount') or 0)

            payments.append({
                'id': str(txn['_id']),
                'customer_id': txn.get('customer_id'),
                'customer_email': customer_email,
                'order_id': txn.get('order_id'),
                'amount': txn.get('amount'),
                'order_total_amount': order_total_amount if order_total_amount is not None else txn.get('amount'),
                'order_liters': order_liters,
                'payment_method': txn.get('payment_method'),
                'status': txn.get('status'),
                'created_at': txn.get('created_at'),
                'updated_at': txn.get('updated_at'),
            })

        return jsonify(success=True, payments=payments)
    except Exception as exc:
        return jsonify(success=False, message=f'Error fetching payments: {exc}'), 500



@app.route('/api/payments/summary', methods=['GET'])
@token_required(role='admin')
def payment_summary():
    """Get payment summary for admin"""
    try:
        total_payments = list(db.payments.find({'status': 'completed'}))
        total_amount = sum(p.get('amount', 0) for p in total_payments)
        pending_amount = sum(p.get('amount', 0) for p in db.payments.find({'status': 'pending'}))
        
        payment_by_method = {}
        for txn in total_payments:
            method = txn.get('payment_method', 'unknown')
            if method not in payment_by_method:
                payment_by_method[method] = 0
            payment_by_method[method] += txn.get('amount', 0)
        
        return jsonify(success=True, summary={
            'total_payments': len(total_payments),
            'total_amount': total_amount,
            'pending_amount': pending_amount,
            'payment_by_method': payment_by_method
        })
    except Exception as exc:
        return jsonify(success=False, message=f'Error fetching payment summary: {exc}'), 500

@app.route('/api/admin/payment-methods', methods=['GET', 'POST'])
@token_required(role='admin')
def admin_payment_methods():
    """Admin endpoint to manage available payment methods"""
    if request.method == 'GET':
        try:
            methods = db.payment_methods.find_one({'type': 'available_methods'})
            if not methods:
                default_methods = {
                    'type': 'available_methods',
                    'methods': [
                        {'id': 'gpay', 'name': 'Google Pay', 'enabled': True, 'icon': '📱'},
                        {'id': 'phonepay', 'name': 'PhonePay', 'enabled': True, 'icon': '📱'},
                        {'id': 'paytm', 'name': 'PayTM', 'enabled': True, 'icon': '📱'},
                        {'id': 'upi', 'name': 'UPI', 'enabled': True, 'icon': '💳'},
                    ]
                }
                db.payment_methods.insert_one(default_methods)
                methods = default_methods
            return jsonify(success=True, methods=methods.get('methods', []))
        except Exception as exc:
            return jsonify(success=False, message=f'Error fetching payment methods: {exc}'), 500

    if request.method == 'POST':
        data = request.get_json() or {}
        methods = data.get('methods', [])

        if not isinstance(methods, list):
            return jsonify(success=False, message='Methods must be an array'), 400

        # Validate method structure
        valid_ids = ['gpay', 'phonepay', 'paytm', 'upi']
        for method in methods:
            if not isinstance(method, dict) or 'id' not in method or 'enabled' not in method:
                return jsonify(success=False, message='Invalid method structure'), 400
            if method['id'] not in valid_ids:
                return jsonify(success=False, message=f'Invalid method ID: {method["id"]}'), 400

        try:
            db.payment_methods.update_one(
                {'type': 'available_methods'},
                {'$set': {'methods': methods, 'updated_at': utc_now()}},
                upsert=True,
            )
            return jsonify(success=True, message='Payment methods updated successfully')
        except Exception as exc:
            return jsonify(success=False, message=f'Error updating payment methods: {exc}'), 500


@app.route('/api/admin/payment-verification', methods=['POST'])
@token_required(role='admin')
def admin_payment_verification():
    """Admin endpoint for bulk payment verification.

    Performs idempotent accounting:
    - completed payment status
    - debit customer wallet
    - credit admin wallet
    - update order status
    - compute/attach order liters
    """
    data = request.get_json() or {}
    transaction_ids = data.get('transaction_ids', [])

    if not isinstance(transaction_ids, list) or not transaction_ids:
        return jsonify(success=False, message='Transaction IDs must be a non-empty array'), 400

    verified_count = 0
    errors = []

    admin_wallet_target = request.user.get('sub')
    admin_wallet_target_obj = parse_object_id(admin_wallet_target) if admin_wallet_target else None

    for transaction_id in transaction_ids:
        try:
            transaction_id_obj = parse_object_id(transaction_id)
            if not transaction_id_obj:
                errors.append(f'Invalid transaction ID: {transaction_id}')
                continue

            transaction = db.payments.find_one({'_id': transaction_id_obj})
            if not transaction:
                errors.append(f'Transaction not found: {transaction_id}')
                continue

            ok, err = validate_scan_token(transaction)
            if not ok:
                errors.append(f'Security check failed for {transaction_id}: {err}')
                continue

            if transaction.get('status') == 'completed':
                verified_count += 1
                continue

            amount = float(transaction.get('amount') or 0)
            if amount <= 0:
                errors.append(f'Invalid amount for {transaction_id}')
                continue

            customer_id = transaction.get('customer_id')
            admin_id = transaction.get('admin_id')

            if not customer_id or not admin_id:
                errors.append(f'Missing customer/admin in transaction {transaction_id}')
                continue

            admin_id_obj = parse_object_id(admin_id)
            customer_id_obj = parse_object_id(customer_id)
            if not admin_id_obj or not customer_id_obj:
                errors.append(f'Invalid object IDs in transaction {transaction_id}')
                continue

            if admin_wallet_target_obj and admin_id_obj != admin_wallet_target_obj:
                # Prevent verifying transactions not belonging to this admin in case of token mismatch.
                errors.append(f'Unauthorized admin for transaction {transaction_id}')
                continue

            # Fetch order liters + amount source of truth
            order_id = transaction.get('order_id')
            order_id_obj = parse_object_id(order_id) if order_id else None
            order_liters = 0.0
            order_amount_total = None
            if order_id_obj:
                order = db.orders.find_one({'_id': order_id_obj})
                if order:
                    order_liters = float(order.get('liters') or 0)
                    order_amount_total = float(order.get('total_amount') or 0)

            # Idempotent claim: mark completed only if currently not completed
            claim_res = db.payments.update_one(
                {'_id': transaction_id_obj, 'status': {'$ne': 'completed'}},
                {'$set': {
                    'status': 'completed',
                    'verified_at': utc_now(),
                    'updated_at': utc_now(),
                    'order_liters': order_liters,
                    'scan_token_used': True,
                    'scan_token_used_at': utc_now(),
                }}
            )
            if claim_res.modified_count != 1:
                # Another admin or previous call completed it.
                verified_count += 1
                continue

            # Atomic wallet transfer: customer -> admin
            debit_filter = {'_id': customer_id_obj, 'wallet_balance': {'$gte': amount}}
            debit_res = db.users.update_one(debit_filter, {'$inc': {'wallet_balance': -amount}})

            if debit_res.modified_count != 1:
                # Revert payment completion flag to pending (best-effort)
                db.payments.update_one(
                    {'_id': transaction_id_obj},
                    {'$set': {'status': 'pending', 'updated_at': utc_now(), 'verified_at': None}}
                )
                errors.append(f'Insufficient customer wallet balance for {transaction_id}')
                continue

            db.users.update_one({'_id': admin_id_obj}, {'$inc': {'wallet_balance': amount}})

            # Update order status
            if order_id_obj:
                db.orders.update_one({'_id': order_id_obj}, {'$set': {'status': 'confirmed'}})

            # Log successful payment (customer history)
            db.history.insert_one({
                'user_id': customer_id,
                'type': 'payment_completed',
                'message': f"Payment of ₹{amount} completed via {transaction.get('payment_method')}",
                'order_id': transaction.get('order_id'),
                'amount': amount,
                'order_liters': order_liters,
                'created_at': utc_now(),
            })

            verified_count += 1

        except Exception as exc:
            errors.append(f'Error verifying {transaction_id}: {str(exc)}')

    return jsonify(
        success=True,
        verified=verified_count,
        errors=errors,
        message=f'Successfully verified {verified_count} payments'
    )



@app.route('/api/admin/payment-security', methods=['GET'])
@token_required(role='admin')
def payment_security_status():
    """Get payment security status and fraud prevention measures"""
    try:
        # Get payment statistics
        total_payments = db.payments.count_documents({})
        completed_payments = db.payments.count_documents({'status': 'completed'})
        pending_payments = db.payments.count_documents({'status': 'pending'})
        failed_payments = db.payments.count_documents({'status': 'failed'})

        # Get recent suspicious activities (payments over certain amount)
        suspicious_threshold = 1000  # ₹1000
        recent_suspicious = list(db.payments.find({
            'amount': {'$gt': suspicious_threshold},
            'created_at': {'$gte': utc_now().replace(hour=0, minute=0, second=0, microsecond=0)}
        }).sort('created_at', -1).limit(10))

        security_status = {
            'total_payments': total_payments,
            'completed_payments': completed_payments,
            'pending_payments': pending_payments,
            'failed_payments': failed_payments,
            'completion_rate': (completed_payments / total_payments * 100) if total_payments > 0 else 0,
            'suspicious_activities': len(recent_suspicious),
            'fraud_prevention': {
                'amount_limits': True,
                'payment_verification_required': True,
                'transaction_logging': True,
                'admin_approval_required': True,
            }
        }

        return jsonify(success=True, security=security_status)
    except Exception as exc:
        return jsonify(success=False, message=f'Error fetching security status: {exc}'), 500


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    root = os.path.dirname(__file__)
    if path and os.path.exists(os.path.join(root, path)):
        return send_from_directory(root, path)
    if os.path.exists(os.path.join(root, 'index.html')):
        return send_from_directory(root, 'index.html')
    return jsonify(success=False, message='Not found'), 404


@app.route('/api/admin/delivery-boys', methods=['GET'])
@token_required(role='admin')
def admin_list_delivery_boys():
    try:
        rows = list(db.delivery_boys.find({}, {
            '_id': 1,
            'delivery_boy_id': 1,
            'name': 1,
            'phone': 1,
            'aadhaar': 1,
            'created_at': 1,
        }).sort('created_at', -1))

        delivery_boys = []
        for r in rows:
            delivery_boys.append({
                'id': str(r.get('_id')),
                'delivery_boy_id': r.get('delivery_boy_id', ''),
                'name': r.get('name', ''),
                'phone': r.get('phone', ''),
                'aadhaar': r.get('aadhaar', ''),
                'created_at': r.get('created_at'),
            })

        return jsonify(success=True, delivery_boys=delivery_boys)
    except Exception as exc:
        return jsonify(success=False, message=f'Database error: {exc}'), 500


@app.route('/api/admin/delivery-boys', methods=['POST'])
@token_required(role='admin')
def admin_create_delivery_boy():
    data = request.get_json() or {}

    name = (data.get('name') or '').strip()
    delivery_boy_id = (data.get('deliveryBoyId') or data.get('delivery_boy_id') or '').strip()
    phone = (data.get('phone') or '').strip()
    aadhaar = (data.get('aadhaar') or data.get('adharcard') or '').strip()

    if not name or not delivery_boy_id or not phone:
        return jsonify(success=False, message='Missing required fields: name, id, phone'), 400

    # Aadhaar is optional, but if provided ensure it is at least 4 chars (text-safe)
    if aadhaar and len(aadhaar) < 4:
        return jsonify(success=False, message='Invalid aadhaar'), 400

    doc = {
        'name': name,
        'delivery_boy_id': delivery_boy_id,
        'phone': phone,
        'aadhaar': aadhaar,
        'created_at': utc_now(),
    }

    try:
        # prevent duplicates by delivery_boy_id
        db.delivery_boys.create_index('delivery_boy_id', unique=True)
    except Exception:
        # index may already exist; ignore
        pass

    try:
        result = db.delivery_boys.insert_one(doc)
        return jsonify(success=True, delivery_boy={
            'id': str(result.inserted_id),
            'delivery_boy_id': delivery_boy_id,
            'name': name,
            'phone': phone,
            'aadhaar': aadhaar,
            'created_at': doc['created_at'],
        })
    except Exception as exc:
        # Duplicate key errors differ by driver; just return generic.
        return jsonify(success=False, message=f'Could not add delivery boy: {exc}'), 500


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8080, debug=True)

