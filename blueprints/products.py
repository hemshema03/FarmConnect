from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from PIL import Image
import os
from app import db
from models import Product, Order, User, Notification
from utils import allowed_file, resize_image

products_bp = Blueprint('products', __name__, url_prefix='/products')

@products_bp.route('/marketplace')
def marketplace():
    search = request.args.get('search', '')
    products = Product.query.filter(Product.is_active == True)
    
    if search:
        products = products.filter(Product.name.contains(search) | Product.description.contains(search))
    
    products = products.all()
    return render_template('products/marketplace.html', products=products, search=search)

@products_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if current_user.role != 'farmer':
        flash('Only farmers can add products.', 'error')
        return redirect(url_for('products.marketplace'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = request.form.get('price')
        
        # Validate input
        if not name or not price:
            flash('Name and price are required.', 'error')
            return render_template('products/add_product.html')
        
        try:
            price = float(price)
            if price <= 0:
                raise ValueError("Price must be positive")
        except ValueError:
            flash('Invalid price.', 'error')
            return render_template('products/add_product.html')
        
        # Handle file upload
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # Add timestamp to filename to avoid conflicts
                import time
                filename = f"{int(time.time())}_{filename}"
                
                upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(os.path.dirname(upload_path), exist_ok=True)
                
                try:
                    # Save and resize image
                    file.save(upload_path)
                    resize_image(upload_path, (800, 600))
                    image_path = f"uploads/{filename}"
                except Exception as e:
                    flash('Error processing image.', 'error')
                    return render_template('products/add_product.html')
        
        # Create product
        product = Product(
            farmer_id=current_user.id,
            name=name,
            description=description,
            price=price,
            image_path=image_path
        )
        
        db.session.add(product)
        db.session.commit()
        
        flash('Product added successfully!', 'success')
        return redirect(url_for('products.marketplace'))
    
    return render_template('products/add_product.html')

@products_bp.route('/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('products/product_detail.html', product=product)

@products_bp.route('/my-products')
@login_required
def my_products():
    if current_user.role != 'farmer':
        flash('Only farmers can view this page.', 'error')
        return redirect(url_for('products.marketplace'))
    
    products = Product.query.filter_by(farmer_id=current_user.id).all()
    return render_template('products/my_products.html', products=products)

@products_bp.route('/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if product.farmer_id != current_user.id and current_user.role != 'admin':
        flash('You can only edit your own products.', 'error')
        return redirect(url_for('products.marketplace'))
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        
        try:
            price = float(request.form.get('price'))
            if price <= 0:
                raise ValueError("Price must be positive")
            product.price = price
        except ValueError:
            flash('Invalid price.', 'error')
            return render_template('products/edit_product.html', product=product)
        
        # Handle new image upload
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
                    product.image_path = f"uploads/{filename}"
                except Exception as e:
                    flash('Error processing image.', 'error')
        
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('products.my_products'))
    
    return render_template('products/edit_product.html', product=product)

@products_bp.route('/delete/<int:product_id>', methods=['POST'])
@login_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if product.farmer_id != current_user.id and current_user.role != 'admin':
        flash('You can only delete your own products.', 'error')
        return redirect(url_for('products.marketplace'))
    
    # Check if product has pending orders
    pending_orders = Order.query.filter_by(product_id=product_id, status='pending').count()
    if pending_orders > 0:
        flash('Cannot delete product with pending orders.', 'error')
        return redirect(url_for('products.my_products'))
    
    db.session.delete(product)
    db.session.commit()
    
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('products.my_products'))
from flask import jsonify, request


@products_bp.route("/search_products")
def search_products():
    query = request.args.get("query", "").strip()
    if not query:
        return jsonify([])

    products = Product.query.filter(Product.name.ilike(f"%{query}%")).limit(5).all()
    return jsonify([
        {"id": p.id, "name": p.name, "price": float(p.price)}
        for p in products
    ])
