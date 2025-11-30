from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import stripe
import os
from dotenv import load_dotenv
from flask_mail import Mail, Message
from sqlalchemy import or_, func

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ecommerce.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', True)
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME', 'your-email@gmail.com')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD', 'your-app-password')

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
mail = Mail(app)

stripe.api_key = os.getenv('STRIPE_SECRET_KEY', 'sk_test_your_key_here')

# ==================== DATABASE MODELS ====================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    orders = db.relationship('Order', backref='user', lazy=True)
    reviews = db.relationship('Review', backref='user', lazy=True, cascade='all, delete-orphan')
    wishlist = db.relationship('Wishlist', backref='user', lazy=True, cascade='all, delete-orphan')

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    category = db.Column(db.String(50))
    image_url = db.Column(db.String(255))
    image_urls = db.Column(db.Text)  # JSON array of multiple images
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    cart_items = db.relationship('CartItem', backref='product', lazy=True, cascade='all, delete-orphan')
    order_items = db.relationship('OrderItem', backref='product', lazy=True)
    reviews = db.relationship('Review', backref='product', lazy=True, cascade='all, delete-orphan')
    wishlist_items = db.relationship('Wishlist', backref='product', lazy=True, cascade='all, delete-orphan')

class Cart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    items = db.relationship('CartItem', backref='cart', lazy=True, cascade='all, delete-orphan')

class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('cart.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, paid, shipped, delivered
    payment_method = db.Column(db.String(50))
    stripe_payment_id = db.Column(db.String(255))
    shipping_address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    title = db.Column(db.String(200))
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Wishlist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

# ==================== LOGIN MANAGER ====================

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==================== AUTHENTICATION ROUTES ====================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if User.query.filter_by(username=username).first():
            return jsonify({'error': 'Username already exists'}), 400
        
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already exists'}), 400
        
        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        
        cart = Cart(user_id=user.id)
        db.session.add(cart)
        db.session.commit()
        
        return jsonify({'message': 'Registration successful'}), 201
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            return jsonify({'message': 'Login successful'}), 200
        
        return jsonify({'error': 'Invalid username or password'}), 401
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/api/user/me')
@login_required
def get_current_user():
    return jsonify({
        'id': current_user.id,
        'username': current_user.username,
        'email': current_user.email,
        'is_admin': current_user.is_admin
    }), 200

# ==================== PRODUCT ROUTES ====================

@app.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', None)
    
    query = Product.query
    if category:
        query = query.filter_by(category=category)
    
    products = query.paginate(page=page, per_page=12)
    categories = db.session.query(Product.category).distinct().all()
    
    return render_template('index.html', products=products, categories=categories)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('product_detail.html', product=product)

@app.route('/api/products')
def get_products():
    products = Product.query.all()
    return jsonify([{
        'id': p.id,
        'name': p.name,
        'price': p.price,
        'stock': p.stock,
        'category': p.category,
        'image_url': p.image_url
    } for p in products])

@app.route('/search')
def search():
    query = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    
    if query:
        products = Product.query.filter(
            or_(
                Product.name.ilike(f'%{query}%'),
                Product.description.ilike(f'%{query}%'),
                Product.category.ilike(f'%{query}%')
            )
        ).paginate(page=page, per_page=12)
    else:
        products = Product.query.paginate(page=page, per_page=12)
    
    return render_template('search.html', products=products, query=query)

@app.route('/api/search')
def api_search():
    query = request.args.get('q', '')
    results = Product.query.filter(
        or_(
            Product.name.ilike(f'%{query}%'),
            Product.description.ilike(f'%{query}%')
        )
    ).limit(10).all()
    
    return jsonify([{
        'id': p.id,
        'name': p.name,
        'price': p.price,
        'image_url': p.image_url
    } for p in results])

# ==================== CART ROUTES ====================

@app.route('/cart')
@login_required
def cart():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart:
        cart = Cart(user_id=current_user.id)
        db.session.add(cart)
        db.session.commit()
    
    return render_template('cart.html', cart=cart)

@app.route('/api/cart', methods=['GET'])
@login_required
def get_cart():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart:
        return jsonify({'items': [], 'total': 0})
    
    items = []
    total = 0
    for item in cart.items:
        item_total = item.product.price * item.quantity
        total += item_total
        items.append({
            'id': item.id,
            'product_id': item.product_id,
            'name': item.product.name,
            'price': item.product.price,
            'quantity': item.quantity,
            'image_url': item.product.image_url,
            'subtotal': item_total
        })
    
    return jsonify({'items': items, 'total': total})

@app.route('/api/cart/add', methods=['POST'])
@login_required
def add_to_cart():
    data = request.get_json()
    product_id = data.get('product_id')
    quantity = data.get('quantity', 1)
    
    product = Product.query.get_or_404(product_id)
    
    if product.stock < quantity:
        return jsonify({'error': 'Insufficient stock'}), 400
    
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart:
        cart = Cart(user_id=current_user.id)
        db.session.add(cart)
        db.session.commit()
    
    cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
    
    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(cart_id=cart.id, product_id=product_id, quantity=quantity)
        db.session.add(cart_item)
    
    db.session.commit()
    return jsonify({'message': 'Item added to cart'}), 200

@app.route('/api/cart/remove/<int:item_id>', methods=['DELETE'])
@login_required
def remove_from_cart(item_id):
    item = CartItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    return jsonify({'message': 'Item removed from cart'}), 200

@app.route('/api/cart/update/<int:item_id>', methods=['PUT'])
@login_required
def update_cart_item(item_id):
    data = request.get_json()
    quantity = data.get('quantity', 1)
    
    item = CartItem.query.get_or_404(item_id)
    
    if quantity <= 0:
        db.session.delete(item)
    else:
        if item.product.stock < quantity:
            return jsonify({'error': 'Insufficient stock'}), 400
        item.quantity = quantity
    
    db.session.commit()
    return jsonify({'message': 'Cart updated'}), 200

@app.route('/api/cart/clear', methods=['POST'])
@login_required
def clear_cart():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if cart:
        CartItem.query.filter_by(cart_id=cart.id).delete()
        db.session.commit()
    return jsonify({'message': 'Cart cleared'}), 200

# ==================== CHECKOUT ROUTES ====================

@app.route('/checkout')
@login_required
def checkout():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart or not cart.items:
        return redirect(url_for('cart'))
    
    total = sum(item.product.price * item.quantity for item in cart.items)
    return render_template('checkout.html', total=total)

@app.route('/api/checkout', methods=['POST'])
@login_required
def process_checkout():
    data = request.get_json()
    shipping_address = data.get('shipping_address')
    
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart or not cart.items:
        return jsonify({'error': 'Cart is empty'}), 400
    
    total = sum(item.product.price * item.quantity for item in cart.items)
    
    order = Order(
        user_id=current_user.id,
        total_amount=total,
        shipping_address=shipping_address,
        status='pending'
    )
    db.session.add(order)
    db.session.flush()
    
    for item in cart.items:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            quantity=item.quantity,
            price=item.product.price
        )
        db.session.add(order_item)
        item.product.stock -= item.quantity
    
    db.session.commit()
    
    return jsonify({
        'order_id': order.id,
        'total': total,
        'client_secret': 'test_secret'
    }), 201

# ==================== PAYMENT ROUTES ====================

@app.route('/api/payment/intent', methods=['POST'])
@login_required
def create_payment_intent():
    data = request.get_json()
    order_id = data.get('order_id')
    
    order = Order.query.get_or_404(order_id)
    
    if order.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        intent = stripe.PaymentIntent.create(
            amount=int(order.total_amount * 100),
            currency='usd',
            metadata={'order_id': order_id}
        )
        
        return jsonify({
            'client_secret': intent.client_secret,
            'payment_intent_id': intent.id
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/payment/confirm', methods=['POST'])
@login_required
def confirm_payment():
    data = request.get_json()
    order_id = data.get('order_id')
    payment_intent_id = data.get('payment_intent_id')
    
    order = Order.query.get_or_404(order_id)
    
    if order.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        
        if intent.status == 'succeeded':
            order.status = 'paid'
            order.stripe_payment_id = payment_intent_id
            order.payment_method = 'stripe'
            
            cart = Cart.query.filter_by(user_id=current_user.id).first()
            if cart:
                CartItem.query.filter_by(cart_id=cart.id).delete()
            
            db.session.commit()
            
            return jsonify({
                'message': 'Payment successful',
                'order_id': order_id,
                'status': 'paid'
            }), 200
        else:
            return jsonify({'error': 'Payment not completed'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# ==================== ORDER ROUTES ====================

@app.route('/orders')
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('orders.html', orders=user_orders)

@app.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    
    if order.user_id != current_user.id:
        return redirect(url_for('index'))
    
    return render_template('order_detail.html', order=order)

@app.route('/api/orders')
@login_required
def get_orders():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return jsonify([{
        'id': o.id,
        'total_amount': o.total_amount,
        'status': o.status,
        'created_at': o.created_at.isoformat(),
        'items_count': len(o.items)
    } for o in orders])

# ==================== REVIEW ROUTES ====================

@app.route('/api/reviews/<int:product_id>', methods=['GET'])
def get_reviews(product_id):
    reviews = Review.query.filter_by(product_id=product_id).order_by(Review.created_at.desc()).all()
    avg_rating = db.session.query(func.avg(Review.rating)).filter_by(product_id=product_id).scalar() or 0
    
    return jsonify({
        'reviews': [{
            'id': r.id,
            'username': r.user.username,
            'rating': r.rating,
            'title': r.title,
            'comment': r.comment,
            'created_at': r.created_at.isoformat()
        } for r in reviews],
        'average_rating': float(avg_rating),
        'total_reviews': len(reviews)
    })

@app.route('/api/reviews/<int:product_id>', methods=['POST'])
@login_required
def add_review(product_id):
    product = Product.query.get_or_404(product_id)
    data = request.get_json()
    
    existing_review = Review.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing_review:
        return jsonify({'error': 'You already reviewed this product'}), 400
    
    review = Review(
        user_id=current_user.id,
        product_id=product_id,
        rating=data.get('rating'),
        title=data.get('title'),
        comment=data.get('comment')
    )
    db.session.add(review)
    db.session.commit()
    
    return jsonify({'message': 'Review added successfully'}), 201

# ==================== WISHLIST ROUTES ====================

@app.route('/wishlist')
@login_required
def wishlist():
    wishlist_items = Wishlist.query.filter_by(user_id=current_user.id).all()
    return render_template('wishlist.html', wishlist_items=wishlist_items)

@app.route('/api/wishlist', methods=['GET'])
@login_required
def get_wishlist():
    items = Wishlist.query.filter_by(user_id=current_user.id).all()
    return jsonify([{
        'id': item.id,
        'product_id': item.product_id,
        'name': item.product.name,
        'price': item.product.price,
        'image_url': item.product.image_url,
        'added_at': item.added_at.isoformat()
    } for item in items])

@app.route('/api/wishlist/add/<int:product_id>', methods=['POST'])
@login_required
def add_to_wishlist(product_id):
    product = Product.query.get_or_404(product_id)
    
    existing = Wishlist.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing:
        return jsonify({'error': 'Already in wishlist'}), 400
    
    wishlist = Wishlist(user_id=current_user.id, product_id=product_id)
    db.session.add(wishlist)
    db.session.commit()
    
    return jsonify({'message': 'Added to wishlist'}), 201

@app.route('/api/wishlist/remove/<int:item_id>', methods=['DELETE'])
@login_required
def remove_from_wishlist(item_id):
    item = Wishlist.query.get_or_404(item_id)
    
    if item.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    db.session.delete(item)
    db.session.commit()
    
    return jsonify({'message': 'Removed from wishlist'}), 200

@app.route('/api/wishlist/check/<int:product_id>', methods=['GET'])
@login_required
def check_wishlist(product_id):
    item = Wishlist.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    return jsonify({'in_wishlist': item is not None})

# ==================== ADMIN ROUTES ====================

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_users = User.query.count()
    total_revenue = db.session.query(func.sum(Order.total_amount)).scalar() or 0
    
    return render_template('admin_dashboard.html',
                         total_products=total_products,
                         total_orders=total_orders,
                         total_users=total_users,
                         total_revenue=total_revenue)

@app.route('/admin/products/add', methods=['GET'])
@login_required
def admin_add_product():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    return render_template('admin_add_product.html')

@app.route('/admin/products/edit', methods=['GET'])
@login_required
def admin_edit_product():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    return render_template('admin_edit_product.html')

@app.route('/admin/orders', methods=['GET'])
@login_required
def admin_orders():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    return render_template('admin_orders.html')

@app.route('/admin/users', methods=['GET'])
@login_required
def admin_users():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    return render_template('admin_users.html')

@app.route('/admin/settings', methods=['GET'])
@login_required
def admin_settings():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    return render_template('admin_settings.html')

@app.route('/admin/analytics', methods=['GET'])
@login_required
def admin_analytics():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    return render_template('admin_analytics.html')

@app.route('/admin/products', methods=['GET', 'POST'])
@login_required
def admin_products():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        data = request.get_json()
        product = Product(
            name=data.get('name'),
            description=data.get('description'),
            price=data.get('price'),
            stock=data.get('stock'),
            category=data.get('category'),
            image_url=data.get('image_url')
        )
        db.session.add(product)
        db.session.commit()
        return jsonify({'message': 'Product added', 'id': product.id}), 201
    
    products = Product.query.all()
    return render_template('admin_products.html', products=products)

@app.route('/api/admin/products', methods=['GET'])
@login_required
def get_all_products():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    products = Product.query.all()
    products_data = []
    
    for product in products:
        products_data.append({
            'id': product.id,
            'name': product.name,
            'description': product.description,
            'price': product.price,
            'stock': product.stock,
            'category': product.category,
            'image_url': product.image_url,
            'created_at': product.created_at.isoformat()
        })
    
    return jsonify({'products': products_data}), 200

@app.route('/api/admin/products/<int:product_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def manage_product(product_id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'GET':
        return jsonify({
            'id': product.id,
            'name': product.name,
            'description': product.description,
            'price': product.price,
            'stock': product.stock,
            'category': product.category,
            'image_url': product.image_url,
            'created_at': product.created_at.isoformat()
        }), 200
    
    if request.method == 'PUT':
        data = request.get_json()
        product.name = data.get('name', product.name)
        product.description = data.get('description', product.description)
        product.price = data.get('price', product.price)
        product.stock = data.get('stock', product.stock)
        product.category = data.get('category', product.category)
        product.image_url = data.get('image_url', product.image_url)
        db.session.commit()
        return jsonify({'message': 'Product updated'}), 200
    
    elif request.method == 'DELETE':
        db.session.delete(product)
        db.session.commit()
        return jsonify({'message': 'Product deleted'}), 200

# ==================== ADMIN ORDERS API ====================

@app.route('/api/admin/orders', methods=['GET'])
@login_required
def get_all_orders():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    orders = Order.query.all()
    orders_data = []
    
    for order in orders:
        items_data = []
        for item in order.items:
            items_data.append({
                'id': item.id,
                'product': {
                    'id': item.product.id,
                    'name': item.product.name
                },
                'quantity': item.quantity,
                'price': item.price
            })
        
        orders_data.append({
            'id': order.id,
            'user': {
                'id': order.user.id,
                'username': order.user.username,
                'email': order.user.email
            },
            'items': items_data,
            'total_amount': order.total_amount,
            'status': order.status,
            'payment_method': order.payment_method,
            'shipping_address': order.shipping_address,
            'created_at': order.created_at.isoformat()
        })
    
    return jsonify({'orders': orders_data}), 200

@app.route('/api/admin/orders/<int:order_id>', methods=['GET', 'PUT'])
@login_required
def manage_order(order_id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    order = Order.query.get_or_404(order_id)
    
    if request.method == 'GET':
        items_data = []
        for item in order.items:
            items_data.append({
                'id': item.id,
                'product': {
                    'id': item.product.id,
                    'name': item.product.name
                },
                'quantity': item.quantity,
                'price': item.price
            })
        
        return jsonify({
            'id': order.id,
            'user': {
                'id': order.user.id,
                'username': order.user.username,
                'email': order.user.email
            },
            'items': items_data,
            'total_amount': order.total_amount,
            'status': order.status,
            'payment_method': order.payment_method,
            'shipping_address': order.shipping_address,
            'created_at': order.created_at.isoformat()
        }), 200
    
    elif request.method == 'PUT':
        data = request.get_json()
        new_status = data.get('status')
        
        if new_status not in ['pending', 'paid', 'shipped', 'delivered', 'cancelled']:
            return jsonify({'error': 'Invalid status'}), 400
        
        order.status = new_status
        db.session.commit()
        return jsonify({'message': 'Order status updated'}), 200

# ==================== ADMIN USERS API ====================

@app.route('/api/admin/users', methods=['GET'])
@login_required
def get_all_users():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    users = User.query.all()
    users_data = []
    
    for user in users:
        users_data.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_admin': user.is_admin,
            'created_at': user.created_at.isoformat()
        })
    
    return jsonify({'users': users_data}), 200

@app.route('/api/admin/users/<int:user_id>', methods=['GET', 'DELETE'])
@login_required
def manage_user(user_id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    user = User.query.get_or_404(user_id)
    
    if request.method == 'GET':
        return jsonify({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_admin': user.is_admin,
            'created_at': user.created_at.isoformat()
        }), 200
    
    elif request.method == 'DELETE':
        # Prevent deleting the current admin user
        if user.id == current_user.id:
            return jsonify({'error': 'Cannot delete your own account'}), 400
        
        # Delete user's related data
        Cart.query.filter_by(user_id=user.id).delete()
        Order.query.filter_by(user_id=user.id).delete()
        Review.query.filter_by(user_id=user.id).delete()
        Wishlist.query.filter_by(user_id=user.id).delete()
        
        # Delete user
        db.session.delete(user)
        db.session.commit()
        return jsonify({'message': 'User deleted successfully'}), 200

# ==================== ADMIN SETTINGS API ====================

# Store settings in a simple dictionary (in production, use a database table)
store_settings = {
    'store_name': 'ShopHub',
    'store_email': 'info@shophub.com',
    'store_phone': '+1 (555) 123-4567',
    'store_address': '123 Main Street, City, State 12345',
    'shipping_cost': 9.99,
    'free_shipping_threshold': 100.00,
    'shipping_days': 5,
    'tax_rate': 8.5,
    'currency': 'USD',
    'email_notifications': True,
    'admin_email': 'admin@shophub.com',
    'email_template': 'default'
}

@app.route('/api/admin/settings', methods=['GET', 'POST'])
@login_required
def manage_settings():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    if request.method == 'GET':
        return jsonify({'settings': store_settings}), 200
    
    elif request.method == 'POST':
        data = request.get_json()
        
        # Update settings
        for key, value in data.items():
            if key in store_settings:
                store_settings[key] = value
        
        return jsonify({'message': 'Settings saved successfully', 'settings': store_settings}), 200

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(error):
    return render_template('500.html'), 500

# ==================== DATABASE INITIALIZATION ====================

@app.cli.command()
def init_db():
    """Initialize the database with sample data."""
    db.create_all()
    
    if Product.query.first():
        print("Database already initialized")
        return
    
    sample_products = [
        # Urban Shoes
        Product(
            name='Urban Street Sneakers - Black',
            description='Premium black sneakers perfect for urban lifestyle. Comfortable, durable, and stylish for everyday wear.',
            price=89.99,
            stock=45,
            category='Footwear',
            image_url='https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=500&h=500&fit=crop'
        ),
        Product(
            name='High-Top Canvas Shoes',
            description='Classic high-top canvas shoes with premium materials. Perfect for skateboarding and street culture.',
            price=79.99,
            stock=38,
            category='Footwear',
            image_url='https://images.unsplash.com/photo-1525966222134-fcfa99b8ae77?w=500&h=500&fit=crop'
        ),
        Product(
            name='White Leather Sneakers',
            description='Clean white leather sneakers. Versatile and timeless, goes with any urban outfit.',
            price=99.99,
            stock=52,
            category='Footwear',
            image_url='https://images.unsplash.com/photo-1460353581641-37baddab0fa2?w=500&h=500&fit=crop'
        ),
        Product(
            name='Air Max Running Shoes',
            description='High-performance running shoes with air cushioning. Great for sports and casual wear.',
            price=129.99,
            stock=30,
            category='Footwear',
            image_url='https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=500&h=500&fit=crop'
        ),
        
        # Urban Shirts
        Product(
            name='Oversized Graphic T-Shirt',
            description='Trendy oversized graphic tee with urban design. 100% cotton, comfortable for all-day wear.',
            price=34.99,
            stock=60,
            category='Clothing',
            image_url='https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=500&h=500&fit=crop'
        ),
        Product(
            name='Streetwear Hoodie - Gray',
            description='Premium gray hoodie with kangaroo pocket. Perfect for layering in urban style.',
            price=59.99,
            stock=48,
            category='Clothing',
            image_url='https://images.unsplash.com/photo-1556821552-5f5e3c1f5b5f?w=500&h=500&fit=crop'
        ),
        Product(
            name='Black Crew Neck T-Shirt',
            description='Essential black crew neck tee. High-quality cotton, perfect base for any urban outfit.',
            price=24.99,
            stock=75,
            category='Clothing',
            image_url='https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=500&h=500&fit=crop'
        ),
        Product(
            name='Vintage Denim Jacket',
            description='Classic vintage-style denim jacket. Timeless piece for urban fashion.',
            price=89.99,
            stock=25,
            category='Clothing',
            image_url='https://images.unsplash.com/photo-1551028719-00167b16ebc5?w=500&h=500&fit=crop'
        ),
        Product(
            name='Urban Polo Shirt',
            description='Stylish polo shirt with modern cut. Great for casual or semi-formal occasions.',
            price=44.99,
            stock=55,
            category='Clothing',
            image_url='https://images.unsplash.com/photo-1578656387180-8066ba6f2400?w=500&h=500&fit=crop'
        ),
        
        # Urban Pants
        Product(
            name='Slim Fit Black Jeans',
            description='Premium slim fit black jeans. Perfect for urban street style with comfortable stretch.',
            price=69.99,
            stock=50,
            category='Pants',
            image_url='https://images.unsplash.com/photo-1542272604-787c62d465d1?w=500&h=500&fit=crop'
        ),
        Product(
            name='Cargo Pants - Olive',
            description='Functional cargo pants in olive green. Multiple pockets and comfortable fit for urban exploration.',
            price=74.99,
            stock=35,
            category='Pants',
            image_url='https://images.unsplash.com/photo-1542272604-787c62d465d1?w=500&h=500&fit=crop'
        ),
        Product(
            name='Chino Pants - Beige',
            description='Classic beige chino pants. Versatile and comfortable for casual or business casual wear.',
            price=59.99,
            stock=42,
            category='Pants',
            image_url='https://images.unsplash.com/photo-1542272604-787c62d465d1?w=500&h=500&fit=crop'
        ),
        Product(
            name='Joggers - Black',
            description='Comfortable black joggers with tapered ankles. Perfect for urban casual style.',
            price=54.99,
            stock=58,
            category='Pants',
            image_url='https://images.unsplash.com/photo-1542272604-787c62d465d1?w=500&h=500&fit=crop'
        ),
        Product(
            name='Ripped Denim Jeans',
            description='Trendy ripped denim jeans. Edgy urban style with comfortable fit.',
            price=79.99,
            stock=40,
            category='Pants',
            image_url='https://images.unsplash.com/photo-1542272604-787c62d465d1?w=500&h=500&fit=crop'
        ),
        
        # Electronics
        Product(
            name='Wireless Earbuds Pro',
            description='Premium wireless earbuds with noise cancellation. Perfect for urban commuting.',
            price=149.99,
            stock=35,
            category='Electronics',
            image_url='https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500&h=500&fit=crop'
        ),
        Product(
            name='Portable Bluetooth Speaker',
            description='Compact Bluetooth speaker with great sound quality. Perfect for on-the-go music.',
            price=79.99,
            stock=45,
            category='Electronics',
            image_url='https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=500&h=500&fit=crop'
        ),
    ]
    
    for product in sample_products:
        db.session.add(product)
    
    db.session.commit()
    print("Database initialized with 17 urban fashion and electronics products")

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Initialize products if database is empty
        if Product.query.count() == 0:
            sample_products = [
                # Urban Shoes
                Product(name='Urban Street Sneakers - Black', description='Premium black sneakers perfect for urban lifestyle. Comfortable, durable, and stylish for everyday wear.', price=89.99, stock=45, category='Footwear', image_url='/static/images/products/urban-street-sneakers-black.jpg'),
                Product(name='High-Top Canvas Shoes', description='Classic high-top canvas shoes with premium materials. Perfect for skateboarding and street culture.', price=79.99, stock=38, category='Footwear', image_url='/static/images/products/high-top-canvas-shoes.jpg'),
                Product(name='White Leather Sneakers', description='Clean white leather sneakers. Versatile and timeless, goes with any urban outfit.', price=99.99, stock=52, category='Footwear', image_url='/static/images/products/white-leather-sneakers.jpg'),
                Product(name='Air Max Running Shoes', description='High-performance running shoes with air cushioning. Great for sports and casual wear.', price=129.99, stock=30, category='Footwear', image_url='/static/images/products/air-max-running-shoes.jpg'),
                # Urban Shirts
                Product(name='Oversized Graphic T-Shirt', description='Trendy oversized graphic tee with urban design. 100% cotton, comfortable for all-day wear.', price=34.99, stock=60, category='Clothing', image_url='/static/images/products/oversized-graphic-tshirt.jpg'),
                Product(name='Streetwear Hoodie - Gray', description='Premium gray hoodie with kangaroo pocket. Perfect for layering in urban style.', price=59.99, stock=48, category='Clothing', image_url='/static/images/products/streetwear-hoodie-gray.jpg'),
                Product(name='Black Crew Neck T-Shirt', description='Essential black crew neck tee. High-quality cotton, perfect base for any urban outfit.', price=24.99, stock=75, category='Clothing', image_url='/static/images/products/black-crew-neck-tshirt.jpg'),
                Product(name='Vintage Denim Jacket', description='Classic vintage-style denim jacket. Timeless piece for urban fashion.', price=89.99, stock=25, category='Clothing', image_url='/static/images/products/vintage-denim-jacket.jpg'),
                Product(name='Urban Polo Shirt', description='Stylish polo shirt with modern cut. Great for casual or semi-formal occasions.', price=44.99, stock=55, category='Clothing', image_url='/static/images/products/urban-polo-shirt.jpg'),
                # Urban Pants
                Product(name='Slim Fit Black Jeans', description='Premium slim fit black jeans. Perfect for urban street style with comfortable stretch.', price=69.99, stock=50, category='Pants', image_url='/static/images/products/slim-fit-black-jeans.jpg'),
                Product(name='Cargo Pants - Olive', description='Functional cargo pants in olive green. Multiple pockets and comfortable fit for urban exploration.', price=74.99, stock=35, category='Pants', image_url='/static/images/products/cargo-pants-olive.jpg'),
                Product(name='Chino Pants - Beige', description='Classic beige chino pants. Versatile and comfortable for casual or business casual wear.', price=59.99, stock=42, category='Pants', image_url='/static/images/products/chino-pants-beige.jpg'),
                Product(name='Joggers - Black', description='Comfortable black joggers with tapered ankles. Perfect for urban casual style.', price=54.99, stock=58, category='Pants', image_url='/static/images/products/joggers-black.jpg'),
                Product(name='Ripped Denim Jeans', description='Trendy ripped denim jeans. Edgy urban style with comfortable fit.', price=79.99, stock=40, category='Pants', image_url='/static/images/products/ripped-denim-jeans.jpg'),
                # Electronics
                Product(name='Wireless Earbuds Pro', description='Premium wireless earbuds with noise cancellation. Perfect for urban commuting.', price=149.99, stock=35, category='Electronics', image_url='/static/images/products/wireless-earbuds-pro.jpg'),
                Product(name='Portable Bluetooth Speaker', description='Compact Bluetooth speaker with great sound quality. Perfect for on-the-go music.', price=79.99, stock=45, category='Electronics', image_url='/static/images/products/portable-bluetooth-speaker.jpg'),
            ]
            for product in sample_products:
                db.session.add(product)
            db.session.commit()
            print("✅ Products initialized successfully!")
    app.run(debug=True)
