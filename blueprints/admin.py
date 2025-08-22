from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from models import User, Product, Rental, Order, RentalBooking, Notification

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    """Decorator to require admin role"""
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    # Get analytics data
    total_users = User.query.count()
    total_farmers = User.query.filter_by(role='farmer').count()
    total_consumers = User.query.filter_by(role='consumer').count()
    pending_farmers = User.query.filter_by(role='farmer', is_approved=False).count()
    
    total_products = Product.query.count()
    total_rentals = Rental.query.count()
    total_orders = Order.query.count()
    total_bookings = RentalBooking.query.count()
    
    # Revenue calculations
    total_product_revenue = db.session.query(func.sum(Order.total_price)).filter(
        Order.payment_status == 'paid'
    ).scalar() or 0
    
    total_rental_revenue = db.session.query(func.sum(RentalBooking.total_price)).filter(
        RentalBooking.payment_status == 'paid'
    ).scalar() or 0
    
    total_revenue = total_product_revenue + total_rental_revenue
    
    # Recent activities
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    recent_bookings = RentalBooking.query.order_by(RentalBooking.created_at.desc()).limit(5).all()
    
    # Top products
    top_products = db.session.query(
        Product.name,
        func.sum(Order.quantity).label('total_sold'),
        func.sum(Order.total_price).label('total_revenue')
    ).join(Order).filter(Order.payment_status == 'paid').group_by(Product.id).order_by(
        func.sum(Order.total_price).desc()
    ).limit(5).all()
    
    # Top farmers
    top_farmers = db.session.query(
        User.name,
        func.sum(Order.total_price).label('total_revenue')
    ).join(Product, User.id == Product.farmer_id).join(Order).filter(
        Order.payment_status == 'paid'
    ).group_by(User.id).order_by(func.sum(Order.total_price).desc()).limit(5).all()
    
    return render_template('admin/dashboard.html',
                         total_users=total_users,
                         total_farmers=total_farmers,
                         total_consumers=total_consumers,
                         pending_farmers=pending_farmers,
                         total_products=total_products,
                         total_rentals=total_rentals,
                         total_orders=total_orders,
                         total_bookings=total_bookings,
                         total_revenue=total_revenue,
                         recent_orders=recent_orders,
                         recent_bookings=recent_bookings,
                         top_products=top_products,
                         top_farmers=top_farmers)

@admin_bp.route('/manage-users')
@login_required
@admin_required
def manage_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/manage_users.html', users=users)

@admin_bp.route('/approve-farmer/<int:user_id>')
@login_required
@admin_required
def approve_farmer(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.role != 'farmer':
        flash('User is not a farmer.', 'error')
        return redirect(url_for('admin.manage_users'))
    
    user.is_approved = True
    db.session.commit()
    
    # Create notification for farmer
    notification = Notification(
        user_id=user.id,
        title='Account Approved!',
        message='Your farmer account has been approved by the admin. You can now start listing products and equipment.'
    )
    db.session.add(notification)
    db.session.commit()
    
    flash(f'Farmer {user.name} has been approved!', 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/reject-farmer/<int:user_id>')
@login_required
@admin_required
def reject_farmer(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.role != 'farmer':
        flash('User is not a farmer.', 'error')
        return redirect(url_for('admin.manage_users'))
    
    user.is_approved = False
    db.session.commit()
    
    # Create notification for farmer
    notification = Notification(
        user_id=user.id,
        title='Account Status Update',
        message='Your farmer account approval has been revoked by the admin.'
    )
    db.session.add(notification)
    db.session.commit()
    
    flash(f'Farmer {user.name} approval has been revoked!', 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/delete-user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.role == 'admin':
        flash('Cannot delete admin users.', 'error')
        return redirect(url_for('admin.manage_users'))
    
    # Check for dependencies
    if user.role == 'farmer':
        product_count = Product.query.filter_by(farmer_id=user.id).count()
        rental_count = Rental.query.filter_by(farmer_id=user.id).count()
        if product_count > 0 or rental_count > 0:
            flash('Cannot delete farmer with existing products or rentals.', 'error')
            return redirect(url_for('admin.manage_users'))
    
    if user.role == 'consumer':
        order_count = Order.query.filter_by(consumer_id=user.id).count()
        booking_count = RentalBooking.query.filter_by(consumer_id=user.id).count()
        if order_count > 0 or booking_count > 0:
            flash('Cannot delete consumer with existing orders or bookings.', 'error')
            return redirect(url_for('admin.manage_users'))
    
    db.session.delete(user)
    db.session.commit()
    
    flash(f'User {user.name} has been deleted!', 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/analytics')
@login_required
@admin_required
def analytics():
    # Monthly revenue data
    monthly_revenue = db.session.query(
        func.strftime('%Y-%m', Order.created_at).label('month'),
        func.sum(Order.total_price).label('revenue')
    ).filter(Order.payment_status == 'paid').group_by(
        func.strftime('%Y-%m', Order.created_at)
    ).order_by('month').all()
    
    # Product category analysis
    product_stats = db.session.query(
        func.count(Product.id).label('total_products'),
        func.avg(Product.price).label('avg_price')
    ).first()
    
    # Order status distribution
    order_status_dist = db.session.query(
        Order.status,
        func.count(Order.id).label('count')
    ).group_by(Order.status).all()
    
    # Rental status distribution
    rental_status_dist = db.session.query(
        RentalBooking.status,
        func.count(RentalBooking.id).label('count')
    ).group_by(RentalBooking.status).all()
    
    # User registration trend
    user_registration_trend = db.session.query(
        func.strftime('%Y-%m', User.created_at).label('month'),
        func.count(User.id).label('registrations')
    ).group_by(func.strftime('%Y-%m', User.created_at)).order_by('month').all()
    
    return render_template('admin/analytics.html',
                         monthly_revenue=monthly_revenue,
                         product_stats=product_stats,
                         order_status_dist=order_status_dist,
                         rental_status_dist=rental_status_dist,
                         user_registration_trend=user_registration_trend)

@admin_bp.route('/manage-products')
@login_required
@admin_required
def manage_products():
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('admin/manage_products.html', products=products)

@admin_bp.route('/manage-rentals')
@login_required
@admin_required
def manage_rentals():
    rentals = Rental.query.order_by(Rental.created_at.desc()).all()
    return render_template('admin/manage_rentals.html', rentals=rentals)

@admin_bp.route('/toggle-product-status/<int:product_id>')
@login_required
@admin_required
def toggle_product_status(product_id):
    product = Product.query.get_or_404(product_id)
    product.is_active = not product.is_active
    db.session.commit()
    
    status = 'activated' if product.is_active else 'deactivated'
    flash(f'Product {product.name} has been {status}!', 'success')
    return redirect(url_for('admin.manage_products'))

@admin_bp.route('/toggle-rental-status/<int:rental_id>')
@login_required
@admin_required
def toggle_rental_status(rental_id):
    rental = Rental.query.get_or_404(rental_id)
    rental.is_active = not rental.is_active
    db.session.commit()
    
    status = 'activated' if rental.is_active else 'deactivated'
    flash(f'Rental {rental.machine_name} has been {status}!', 'success')
    return redirect(url_for('admin.manage_rentals'))
