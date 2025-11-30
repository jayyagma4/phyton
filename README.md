# ShopHub - E-Commerce Application

A full-featured, modern e-commerce platform built with Python Flask, featuring products, shopping cart, checkout, payments, reviews, wishlists, and advanced search.

## Features

### Core Features
- **Product Catalog**: Browse products by category with pagination
- **Shopping Cart**: Add/remove items, update quantities
- **User Authentication**: Register and login functionality
- **Checkout Process**: Complete shipping and payment information
- **Payment Processing**: Stripe integration for secure payments
- **Order Management**: View order history and order details
- **Admin Panel**: Manage products (add, edit, delete)
- **Responsive Design**: Modern UI with Bootstrap 5

### Modern Features (NEW!)
- **Advanced Search**: Real-time search across product names, descriptions, and categories
- **Product Reviews**: 5-star rating system with customer reviews and comments
- **Wishlist**: Save favorite products for later purchase
- **Product Images**: Support for multiple product images
- **Email Notifications**: Order confirmation and status updates (configurable)
- **User Profiles**: View saved addresses and order history

## Tech Stack

- **Backend**: Flask (Python)
- **Database**: SQLite with SQLAlchemy ORM
- **Frontend**: HTML5, CSS3, Bootstrap 5, JavaScript
- **Payment**: Stripe API
- **Authentication**: Flask-Login with password hashing

## Installation

### Prerequisites
- Python 3.8+
- pip (Python package manager)

### Setup

1. **Clone/Download the project**
```bash
cd c:\xampp\htdocs\Phyton
```

2. **Create a virtual environment** (recommended)
```bash
python -m venv venv
venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
Edit `.env` file and add your Stripe keys:
```
SECRET_KEY=your-secret-key-change-in-production
STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key
STRIPE_PUBLIC_KEY=pk_test_your_stripe_public_key
FLASK_ENV=development
```

5. **Initialize the database**
```bash
python -c "from app import app; app.app_context().push(); from app import db; db.create_all(); print('Database initialized')"
```

Or use the CLI command:
```bash
flask init-db
```

6. **Run the application**
```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Usage

### For Customers

1. **Register**: Create a new account at `/register`
2. **Login**: Sign in with your credentials at `/login`
3. **Browse Products**: View products on the home page, filter by category
4. **Add to Cart**: Click "Add to Cart" on any product
5. **View Cart**: Click the cart icon in the navigation
6. **Checkout**: Proceed to checkout and enter shipping information
7. **Payment**: Complete payment using Stripe (test mode)
8. **View Orders**: Check your order history in "My Orders"

### For Admins

Access admin features at `/admin/products` to:
- Add new products
- Edit existing products
- Delete products
- Manage inventory

## API Endpoints

### Authentication
- `POST /register` - Register new user
- `POST /login` - Login user
- `GET /logout` - Logout user

### Products & Search
- `GET /` - View all products
- `GET /product/<id>` - View product details
- `GET /search?q=<query>` - Search products
- `GET /api/products` - Get products as JSON
- `GET /api/search?q=<query>` - Get search results as JSON

### Cart
- `GET /cart` - View shopping cart
- `GET /api/cart` - Get cart items as JSON
- `POST /api/cart/add` - Add item to cart
- `PUT /api/cart/update/<id>` - Update cart item quantity
- `DELETE /api/cart/remove/<id>` - Remove item from cart
- `POST /api/cart/clear` - Clear entire cart

### Wishlist (NEW!)
- `GET /wishlist` - View wishlist
- `GET /api/wishlist` - Get wishlist items as JSON
- `POST /api/wishlist/add/<product_id>` - Add to wishlist
- `DELETE /api/wishlist/remove/<item_id>` - Remove from wishlist
- `GET /api/wishlist/check/<product_id>` - Check if product in wishlist

### Reviews (NEW!)
- `GET /api/reviews/<product_id>` - Get product reviews
- `POST /api/reviews/<product_id>` - Add review (requires login)

### Checkout & Orders
- `GET /checkout` - View checkout page
- `POST /api/checkout` - Process checkout
- `GET /orders` - View order history
- `GET /order/<id>` - View order details
- `GET /api/orders` - Get orders as JSON

### Payment
- `POST /api/payment/intent` - Create Stripe payment intent
- `POST /api/payment/confirm` - Confirm payment

## Database Models

### User
- id, username, email, password, created_at
- Relationships: orders, reviews, wishlist

### Product
- id, name, description, price, stock, category, image_url, image_urls, created_at
- Relationships: cart_items, order_items, reviews, wishlist_items

### Cart
- id, user_id, created_at
- Relationships: items

### CartItem
- id, cart_id, product_id, quantity, added_at
- Relationships: cart, product

### Order
- id, user_id, total_amount, status, payment_method, stripe_payment_id, shipping_address, created_at
- Relationships: items, user

### OrderItem
- id, order_id, product_id, quantity, price
- Relationships: order, product

### Review (NEW!)
- id, user_id, product_id, rating (1-5), title, comment, created_at
- Relationships: user, product

### Wishlist (NEW!)
- id, user_id, product_id, added_at
- Relationships: user, product

## Testing with Stripe

Use these test card numbers in development:

- **Successful payment**: 4242 4242 4242 4242
- **Card declined**: 4000 0000 0000 0002
- **Requires authentication**: 4000 0025 0000 3155

Use any future expiry date and any 3-digit CVC.

## File Structure

```
Phyton/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables
├── ecommerce.db          # SQLite database (created on first run)
└── templates/
    ├── base.html         # Base template
    ├── index.html        # Home page
    ├── product_detail.html
    ├── login.html
    ├── register.html
    ├── cart.html
    ├── checkout.html
    ├── orders.html
    ├── order_detail.html
    ├── 404.html
    └── 500.html
```

## Security Notes

- Change `SECRET_KEY` in production
- Use environment variables for sensitive data
- Enable HTTPS in production
- Validate all user inputs
- Use strong passwords
- Keep dependencies updated

## Troubleshooting

### Database Issues
If you encounter database errors, delete `ecommerce.db` and reinitialize:
```bash
rm ecommerce.db
python -c "from app import app; app.app_context().push(); from app import db; db.create_all()"
```

### Port Already in Use
If port 5000 is busy, modify the last line in `app.py`:
```python
app.run(debug=True, port=5001)
```

### Stripe Integration
Make sure your Stripe keys are correctly set in `.env` file. Test keys start with `sk_test_` and `pk_test_`.

## New Features Added

✅ **Search Functionality** - Search products by name, description, or category
✅ **Product Reviews** - 5-star rating system with customer reviews
✅ **Wishlist** - Save favorite products for later
✅ **Email Notifications** - Order confirmations (configurable)
✅ **Product Images** - Support for multiple images per product

## Future Enhancements

- Email notifications (full implementation)
- Inventory management dashboard
- Order tracking with real-time updates
- Multiple payment methods (PayPal, Apple Pay)
- Coupon/discount codes
- Analytics dashboard
- Product comparison tool
- User testimonials
- Live chat support
- Mobile app version

## License

This project is open source and available for educational purposes.

## Support

For issues or questions, please check the code comments or modify the application as needed.
