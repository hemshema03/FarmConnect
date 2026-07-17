from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from datetime import datetime, date
from app import db
from models import Rental, RentalBooking, Notification
from utils import allowed_file, resize_image
import os

rentals_bp = Blueprint('rentals', __name__, url_prefix='/rentals')

@rentals_bp.route('/equipment')
def equipment():
    search = request.args.get('search', '')
    rentals = Rental.query.filter(Rental.is_active == True)
    
    if search:
        rentals = rentals.filter(Rental.machine_name.contains(search) | Rental.description.contains(search))
    
    rentals = rentals.all()
    return render_template('rentals/equipment.html', rentals=rentals, search=search)

@rentals_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_rental():
    if current_user.role != 'farmer':
        flash('Only farmers can add equipment for rent.', 'error')
        return redirect(url_for('rentals.my_equipment'))
    
    if request.method == 'POST':
        machine_name = request.form.get('machine_name')
        description = request.form.get('description')
        price_per_day = request.form.get('price_per_day')
        
        # Validate input
        if not machine_name or not price_per_day:
            flash('Machine name and price per day are required.', 'error')
            return render_template('rentals/add_rental.html')
        
        try:
            price_per_day = float(price_per_day)
            if price_per_day <= 0:
                raise ValueError("Price must be positive")
        except ValueError:
            flash('Invalid price.', 'error')
            return render_template('rentals/add_rental.html')
        
        # Handle file upload
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                import time
                filename = f"{int(time.time())}_{filename}"
                
                upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(os.path.dirname(upload_path), exist_ok=True)
                
                try:
                    file.save(upload_path)
                    resize_image(upload_path, (800, 600))
                    image_path = f"uploads/{filename}"
                except Exception as e:
                    flash('Error processing image.', 'error')
                    return render_template('rentals/add_rental.html')
        
        # Create rental
        rental = Rental(
            farmer_id=current_user.id,
            machine_name=machine_name,
            description=description,
            price_per_day=price_per_day,
            image_path=image_path
        )
        
        db.session.add(rental)
        db.session.commit()
        
        flash('Equipment added for rent successfully!', 'success')
        return redirect(url_for('rentals.equipment'))
    
    return render_template('rentals/add_rental.html')

@rentals_bp.route('/<int:rental_id>')
def rental_detail(rental_id):
    rental = Rental.query.get_or_404(rental_id)
    return render_template('rentals/rental_detail.html', rental=rental)

@rentals_bp.route('/book/<int:rental_id>', methods=['POST'])
@login_required
def book_rental(rental_id):
    if current_user.role != 'consumer':
        flash('Only consumers can book equipment.', 'error')
        return redirect(url_for('rentals.equipment'))
    
    rental = Rental.query.get_or_404(rental_id)
    start_date_str = request.form.get('start_date')
    end_date_str = request.form.get('end_date')
    
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        if start_date < date.today():
            flash('Start date cannot be in the past.', 'error')
            return redirect(url_for('rentals.rental_detail', rental_id=rental_id))
        
        if end_date <= start_date:
            flash('End date must be after start date.', 'error')
            return redirect(url_for('rentals.rental_detail', rental_id=rental_id))
        
        # Check availability
        overlapping_bookings = RentalBooking.query.filter(
            RentalBooking.rental_id == rental_id,
            RentalBooking.status.in_(['pending', 'confirmed', 'ongoing']),
            RentalBooking.start_date < end_date,
            RentalBooking.end_date > start_date
        ).count()
        
        if overlapping_bookings > 0:
            flash('Equipment not available for selected dates.', 'error')
            return redirect(url_for('rentals.rental_detail', rental_id=rental_id))
        
        # Calculate total price
        days = (end_date - start_date).days
        total_price = days * rental.price_per_day
        
        # Create booking
        booking = RentalBooking(
            consumer_id=current_user.id,
            rental_id=rental_id,
            start_date=start_date,
            end_date=end_date,
            total_price=total_price
        )
        
        db.session.add(booking)
        db.session.commit()
        
        # Create notifications
        consumer_notification = Notification(
            user_id=current_user.id,
            title='Rental Booking Created',
            message=f'Your booking for {rental.machine_name} has been created and is pending approval.'
        )
        
        farmer_notification = Notification(
            user_id=rental.farmer_id,
            title='New Rental Booking',
            message=f'New booking request for {rental.machine_name} from {current_user.name}.'
        )
        
        db.session.add(consumer_notification)
        db.session.add(farmer_notification)
        db.session.commit()
        
        flash('Rental booking created successfully! Awaiting farmer approval.', 'success')
        return redirect(url_for('orders.rental_history'))
        
    except ValueError:
        flash('Invalid date format.', 'error')
        return redirect(url_for('rentals.rental_detail', rental_id=rental_id))

@rentals_bp.route('/my-equipment')
@login_required
def my_equipment():
    if current_user.role != 'farmer':
        flash('Only farmers can view this page.', 'error')
        return redirect(url_for('rentals.equipment'))
    
    rentals = Rental.query.filter_by(farmer_id=current_user.id).all()
    return render_template('rentals/my_equipment.html', rentals=rentals)

@rentals_bp.route('/my-bookings')
@login_required
def my_bookings():
    if current_user.role != 'farmer':
        flash('Only farmers can view this page.', 'error')
        return redirect(url_for('rentals.equipment'))
    
    # Get all bookings for farmer's equipment
    bookings = db.session.query(RentalBooking).join(Rental).filter(
        Rental.farmer_id == current_user.id
    ).order_by(RentalBooking.created_at.desc()).all()
    
    return render_template('rentals/my_bookings.html', bookings=bookings)

@rentals_bp.route('/update-booking-status/<int:booking_id>', methods=['POST'])
@login_required
def update_booking_status(booking_id):
    booking = RentalBooking.query.get_or_404(booking_id)
    rental = booking.rental
    
    if rental.farmer_id != current_user.id and current_user.role != 'admin':
        flash('You can only update your own bookings.', 'error')
        return redirect(url_for('rentals.my_bookings'))
    
    new_status = request.form.get('status')
    valid_statuses = ['pending', 'confirmed', 'ongoing', 'completed', 'cancelled']
    
    if new_status not in valid_statuses:
        flash('Invalid status.', 'error')
        return redirect(url_for('rentals.my_bookings'))
    
    old_status = booking.status
    booking.status = new_status
    db.session.commit()
    
    # Create notification for consumer
    notification = Notification(
        user_id=booking.consumer_id,
        title='Rental Status Updated',
        message=f'Your booking for {rental.machine_name} status changed from {old_status} to {new_status}.'
    )
    db.session.add(notification)
    db.session.commit()
    
    flash(f'Booking status updated to {new_status}!', 'success')
    return redirect(url_for('rentals.my_bookings'))


@rentals_bp.route('/edit/<int:rental_id>', methods=['GET', 'POST'])
@login_required
def edit_rental(rental_id):
    rental = Rental.query.get_or_404(rental_id)

    # only the farmer who owns it can edit
    if rental.farmer_id != current_user.id:
        flash('You are not authorized to edit this equipment.', 'error')
        return redirect(url_for('rentals.my_equipment'))

    if request.method == 'POST':
        rental.machine_name = request.form.get('machine_name')
        rental.description = request.form.get('description')
        price_per_day = request.form.get('price_per_day')

        try:
            rental.price_per_day = float(price_per_day)
        except ValueError:
            flash('Invalid price.', 'error')
            return render_template('rentals/edit_rental.html', rental=rental)

        # Handle optional new image
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                import time
                filename = f"{int(time.time())}_{filename}"

                upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(os.path.dirname(upload_path), exist_ok=True)
                file.save(upload_path)
                resize_image(upload_path, (800, 600))
                rental.image_path = f"uploads/{filename}"

        db.session.commit()
        flash('Equipment updated successfully!', 'success')
        return redirect(url_for('rentals.my_equipment'))

    return render_template('rentals/edit_rental.html', rental=rental)


@rentals_bp.route("/search_rentals")
def search_rentals():
    query = request.args.get("query", "").strip()
    if not query:
        return jsonify([])

    rentals = Rental.query.filter(Rental.machine_name.ilike(f"%{query}%")).limit(5).all()
    return jsonify([
        {"id": r.id, "machine_name": r.machine_name, "price_per_day": float(r.price_per_day)}
        for r in rentals
    ])

