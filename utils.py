from flask_mail import Message
from app import mail
from PIL import Image
import secrets
import os

def generate_verification_token():
    """Generate a random verification token"""
    return secrets.token_urlsafe(32)

def allowed_file(filename):
    """Check if file extension is allowed"""
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def resize_image(image_path, size=(800, 600)):
    """Resize image while maintaining aspect ratio"""
    try:
        with Image.open(image_path) as img:
            # Convert to RGB if necessary (for PNG with transparency)
            if img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGB')
            
            # Calculate aspect ratio
            aspect_ratio = img.width / img.height
            target_aspect_ratio = size[0] / size[1]
            
            if aspect_ratio > target_aspect_ratio:
                # Image is wider, fit to width
                new_width = size[0]
                new_height = int(size[0] / aspect_ratio)
            else:
                # Image is taller, fit to height
                new_height = size[1]
                new_width = int(size[1] * aspect_ratio)
            
            # Resize image
            img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Save optimized image
            img_resized.save(image_path, 'JPEG', quality=85, optimize=True)
            
    except Exception as e:
        print(f"Error resizing image: {e}")
        raise

def send_notification_email(recipient, subject, body):
    """Send notification email"""
    try:
        msg = Message(subject, recipients=[recipient])
        msg.html = body
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

def format_currency(amount):
    """Format amount as currency"""
    return f"₹{amount:,.2f}"

def calculate_days_between(start_date, end_date):
    """Calculate number of days between two dates"""
    return (end_date - start_date).days
