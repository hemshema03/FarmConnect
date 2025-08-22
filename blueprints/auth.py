from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from flask_mail import Message
from app import db, mail
from models import User, Notification
from utils import generate_verification_token, send_notification_email
import secrets

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'consumer')
        
        # Validate input
        if not name or not email or not password:
            flash('All fields are required.', 'error')
            return render_template('auth/register.html')
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('auth/register.html')
        
        # Create user
        verification_token = generate_verification_token()
        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role=role,
            verification_token=verification_token,
            is_approved=True if role == 'consumer' else False
        )
        
        db.session.add(user)
        db.session.commit()
        
        # Send verification email
        try:
            msg = Message(
                'Verify Your FarmConnect Account',
                recipients=[email]
            )
            verification_url = url_for('auth.verify_email', token=verification_token, _external=True)
            msg.html = f'''
            <h2>Welcome to FarmConnect!</h2>
            <p>Please click the link below to verify your email:</p>
            <a href="{verification_url}">Verify Email</a>
            <p>If you cannot click the link, copy and paste this URL into your browser:</p>
            <p>{verification_url}</p>
            '''
            mail.send(msg)
            flash('Registration successful! Please check your email to verify your account.', 'success')
        except Exception as e:
            flash('Registration successful! However, verification email could not be sent.', 'warning')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password_hash, password):
            if not user.is_verified:
                flash('Please verify your email before logging in.', 'error')
                return render_template('auth/login.html')
            
            if user.role == 'farmer' and not user.is_approved:
                flash('Your farmer account is pending admin approval.', 'error')
                return render_template('auth/login.html')
            
            login_user(user)
            flash(f'Welcome back, {user.name}!', 'success')
            
            # Create welcome notification
            notification = Notification(
                user_id=user.id,
                title='Welcome Back!',
                message=f'You have successfully logged in to FarmConnect.'
            )
            db.session.add(notification)
            db.session.commit()
            
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'error')
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@auth_bp.route('/verify-email/<token>')
def verify_email(token):
    user = User.query.filter_by(verification_token=token).first()
    
    if user:
        user.is_verified = True
        user.verification_token = None
        db.session.commit()
        
        # Create notification
        notification = Notification(
            user_id=user.id,
            title='Email Verified!',
            message='Your email has been successfully verified. You can now log in to FarmConnect.'
        )
        db.session.add(notification)
        db.session.commit()
        
        flash('Email verified successfully! You can now log in.', 'success')
    else:
        flash('Invalid or expired verification token.', 'error')
    
    return render_template('auth/verify_email.html')

@auth_bp.route('/resend-verification', methods=['POST'])
def resend_verification():
    email = request.form.get('email')
    user = User.query.filter_by(email=email, is_verified=False).first()
    
    if user:
        # Generate new token
        user.verification_token = generate_verification_token()
        db.session.commit()
        
        try:
            msg = Message(
                'Verify Your FarmConnect Account',
                recipients=[email]
            )
            verification_url = url_for('auth.verify_email', token=user.verification_token, _external=True)
            msg.html = f'''
            <h2>Welcome to FarmConnect!</h2>
            <p>Please click the link below to verify your email:</p>
            <a href="{verification_url}">Verify Email</a>
            '''
            mail.send(msg)
            flash('Verification email sent!', 'success')
        except Exception as e:
            flash('Could not send verification email.', 'error')
    else:
        flash('Email not found or already verified.', 'error')
    
    return redirect(url_for('auth.login'))
