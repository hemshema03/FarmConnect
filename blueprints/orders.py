from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import login_required, current_user
from app import db
from models import Product, Order, RentalBooking, Notification
from datetime import datetime
import uuid

orders_bp = Blueprint('orders', __name__, url_prefix='/orders')

@orders_bp.route('/add-to-cart/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    if current_user.role != 'consumer':
        flash('Only consumers can add items to cart.', 'error')
        return redirect(url_for('products.marketplace'))
    
    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get('quantity', 1))
    
    if quantity <= 0:
        flash('Invalid quantity.', 'error')
        return redirect(url_for('products.product_detail', product_id=product_id))
    
    # Initialize cart if not exists
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    product_key = str(product_id)
    
    if product_key in cart:
        cart[product_key]['quantity'] += quantity
    else:
        cart[product_key] = {
            'quantity': quantity,
            'price': product.price,
            'name': product.name
        }
    
    session['cart'] = cart
    flash(f'{product.name} added to cart!', 'success')
    return redirect(url_for('products.marketplace'))

@orders_bp.route('/cart')
@login_required
def cart():
    if current_user.role != 'consumer':
        flash('Only consumers can view cart.', 'error')
        return redirect(url_for('products.marketplace'))
    
    cart = session.get('cart', {})
    cart_items = []
    total = 0
    
    for product_id, item in cart.items():
        product = Product.query.get(int(product_id))
        if product:
            item_total = item['quantity'] * product.price
            cart_items.append({
                'product': product,
                'quantity': item['quantity'],
                'item_total': item_total
            })
            total += item_total
    
    return render_template('orders/cart.html', cart_items=cart_items, total=total)

@orders_bp.route('/update-cart', methods=['POST'])
@login_required
def update_cart():
    if current_user.role != 'consumer':
        flash('Only consumers can update cart.', 'error')
        return redirect(url_for('products.marketplace'))
    
    cart = session.get('cart', {})
    
    for product_id in list(cart.keys()):
        quantity = request.form.get(f'quantity_{product_id}')
        if quantity:
            quantity = int(quantity)
            if quantity <= 0:
                del cart[product_id]
            else:
                cart[product_id]['quantity'] = quantity
    
    session['cart'] = cart
    flash('Cart updated successfully!', 'success')
    return redirect(url_for('orders.cart'))

@orders_bp.route('/remove-from-cart/<int:product_id>', methods=['POST'])
@login_required
def remove_from_cart(product_id):
    if current_user.role != 'consumer':
        flash('Only consumers can remove items from cart.', 'error')
        return redirect(url_for('products.marketplace'))
    
    cart = session.get('cart', {})
    product_key = str(product_id)
    
    if product_key in cart:
        del cart[product_key]
        session['cart'] = cart
        flash('Item removed from cart!', 'success')
    
    return redirect(url_for('orders.cart'))

@orders_bp.route('/checkout')
@login_required
def checkout():
    if current_user.role != 'consumer':
        flash('Only consumers can checkout.', 'error')
        return redirect(url_for('products.marketplace'))
    
    cart = session.get('cart', {})
    if not cart:
        flash('Your cart is empty.', 'error')
        return redirect(url_for('orders.cart'))
    
    cart_items = []
    total = 0
    
    for product_id, item in cart.items():
        product = Product.query.get(int(product_id))
        if product:
            item_total = item['quantity'] * product.price
            cart_items.append({
                'product': product,
                'quantity': item['quantity'],
                'item_total': item_total
            })
            total += item_total
    
    # Generate mock Razorpay order ID
    mock_order_id = f"order_{uuid.uuid4().hex[:16]}"
    
    return render_template('orders/checkout.html', cart_items=cart_items, total=total, order_id=mock_order_id)

@orders_bp.route('/process-payment', methods=['POST'])
@login_required
def process_payment():
    if current_user.role != 'consumer':
        flash('Only consumers can make payments.', 'error')
        return redirect(url_for('products.marketplace'))
    
    cart = session.get('cart', {})
    if not cart:
        flash('Your cart is empty.', 'error')
        return redirect(url_for('orders.cart'))
    
    # Simulate payment processing
    payment_status = request.form.get('payment_status', 'paid')  # Mock payment result
    mock_payment_id = f"pay_{uuid.uuid4().hex[:16]}"
    mock_order_id = request.form.get('order_id')
    
    # Create orders for each item in cart
    orders_created = []
    
    for product_id, item in cart.items():
        product = Product.query.get(int(product_id))
        if product:
            total_price = item['quantity'] * product.price
            
            order = Order(
                consumer_id=current_user.id,
                product_id=product.id,
                quantity=item['quantity'],
                total_price=total_price,
                payment_status=payment_status,
                status='pending' if payment_status == 'paid' else 'cancelled',
                razorpay_order_id=mock_order_id,
                razorpay_payment_id=mock_payment_id if payment_status == 'paid' else None
            )
            
            db.session.add(order)
            orders_created.append(order)
    
    db.session.commit()
    
    # Create notifications
    for order in orders_created:
        # Notification for consumer
        consumer_notification = Notification(
            user_id=current_user.id,
            title='Order Placed Successfully',
            message=f'Your order for {order.product.name} has been placed and is awaiting farmer confirmation.'
        )
        
        # Notification for farmer
        farmer_notification = Notification(
            user_id=order.product.farmer_id,
            title='New Order Received',
            message=f'New order for {order.product.name} from {current_user.name}.'
        )
        
        db.session.add(consumer_notification)
        db.session.add(farmer_notification)
    
    db.session.commit()
    
    # Clear cart
    session['cart'] = {}
    
    if payment_status == 'paid':
        flash('Payment successful! Your orders have been placed.', 'success')
    else:
        flash('Payment failed. Please try again.', 'error')
    
    return redirect(url_for('orders.order_history'))

@orders_bp.route('/order-history')
@login_required
def order_history():
    if current_user.role == 'consumer':
        orders = Order.query.filter_by(consumer_id=current_user.id).order_by(Order.created_at.desc()).all()
    elif current_user.role == 'farmer':
        # Get orders for farmer's products
        orders = db.session.query(Order).join(Product).filter(
            Product.farmer_id == current_user.id
        ).order_by(Order.created_at.desc()).all()
    else:  # admin
        orders = Order.query.order_by(Order.created_at.desc()).all()
    
    return render_template('orders/order_history.html', orders=orders)

@orders_bp.route('/rental-history')
@login_required
def rental_history():
    if current_user.role == 'consumer':
        bookings = RentalBooking.query.filter_by(consumer_id=current_user.id).order_by(RentalBooking.created_at.desc()).all()
    elif current_user.role == 'farmer':
        # Get bookings for farmer's equipment
        from models import Rental
        bookings = db.session.query(RentalBooking).join(Rental).filter(
            Rental.farmer_id == current_user.id
        ).order_by(RentalBooking.created_at.desc()).all()
    else:  # admin
        bookings = RentalBooking.query.order_by(RentalBooking.created_at.desc()).all()
    
    return render_template('orders/rental_history.html', bookings=bookings)

@orders_bp.route('/update-order-status/<int:order_id>', methods=['POST'])
@login_required
def update_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    
    # Check permissions
    if current_user.role == 'farmer' and order.product.farmer_id != current_user.id:
        flash('You can only update orders for your products.', 'error')
        return redirect(url_for('orders.order_history'))
    elif current_user.role == 'consumer' and order.consumer_id != current_user.id:
        flash('You can only update your own orders.', 'error')
        return redirect(url_for('orders.order_history'))
    elif current_user.role not in ['farmer', 'consumer', 'admin']:
        flash('Unauthorized.', 'error')
        return redirect(url_for('orders.order_history'))
    
    new_status = request.form.get('status')
    valid_statuses = ['pending', 'confirmed', 'delivered', 'cancelled']
    
    if new_status not in valid_statuses:
        flash('Invalid status.', 'error')
        return redirect(url_for('orders.order_history'))
    
    old_status = order.status
    order.status = new_status
    order.updated_at = datetime.utcnow()
    db.session.commit()
    
    # Create notification for the other party
    if current_user.role == 'farmer':
        notification_user_id = order.consumer_id
    else:
        notification_user_id = order.product.farmer_id
    
    notification = Notification(
        user_id=notification_user_id,
        title='Order Status Updated',
        message=f'Order for {order.product.name} status changed from {old_status} to {new_status}.'
    )
    db.session.add(notification)
    db.session.commit()
    
    flash(f'Order status updated to {new_status}!', 'success')
    return redirect(url_for('orders.order_history'))

@orders_bp.route('/notifications')
@login_required
def notifications():
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    return render_template('orders/notifications.html', notifications=notifications)

@orders_bp.route('/mark-notification-read/<int:notification_id>', methods=['POST'])
@login_required
def mark_notification_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    
    if notification.user_id != current_user.id:
        flash('Unauthorized.', 'error')
        return redirect(url_for('orders.notifications'))
    
    notification.is_read = True
    db.session.commit()
    
    return redirect(url_for('orders.notifications'))

@orders_bp.route('/api/notifications')
@login_required
def api_notifications():
    """API endpoint for real-time notifications"""
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    recent_notifications = Notification.query.filter_by(user_id=current_user.id).order_by(
        Notification.created_at.desc()
    ).limit(5).all()
    
    return jsonify({
        'unread_count': unread_count,
        'notifications': [{
            'id': n.id,
            'title': n.title,
            'message': n.message,
            'is_read': n.is_read,
            'created_at': n.created_at.strftime('%Y-%m-%d %H:%M')
        } for n in recent_notifications]
    })
