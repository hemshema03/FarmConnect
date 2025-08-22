# FarmConnect - E-commerce Platform for Agricultural Community

## Overview

FarmConnect is a Flask-based multi-vendor e-commerce platform designed to bridge the gap between farmers and consumers. The platform facilitates direct sales of fresh agricultural produce and equipment rental services, incorporating integrated payment processing and an AI-powered farming assistant. The system supports role-based access control for farmers, consumers, and administrators, with comprehensive order management and analytics capabilities.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Core Framework and Structure
FarmConnect follows Flask's application factory pattern with modular blueprint architecture. The application is organized using Flask blueprints for different functional areas (auth, products, rentals, orders, admin, assistant), promoting separation of concerns and maintainability. The main application factory (`create_app()`) handles configuration and extension initialization.

### Database Architecture
The system uses SQLAlchemy ORM with a declarative base model approach. The database schema includes:
- **User Model**: Supports role-based access (farmer/consumer/admin) with email verification and approval workflows
- **Product Model**: Manages farmer listings with image support and active status tracking
- **Rental Model**: Handles equipment listings with availability management
- **Order/RentalBooking Models**: Process transactions with payment status tracking
- **Notification Model**: Provides user communication system

The database relationships use proper foreign keys and cascading deletes to maintain data integrity.

### Authentication and Authorization
Flask-Login manages user sessions with role-based access control. The system implements:
- Email-based registration with token verification
- Password hashing using Werkzeug security
- Admin approval workflow for farmer accounts
- Session security with ProxyFix middleware for deployment
- Role-specific decorators for route protection

### File Management System
Image uploads are handled through local storage with Pillow image processing. The system includes:
- File type validation for security
- Automatic image resizing to optimize storage and performance
- Secure filename handling to prevent directory traversal attacks
- Organized storage structure in static/uploads directory

### Payment Integration
Razorpay integration provides payment processing capabilities in test mode, supporting both product purchases and equipment rental payments. The system handles payment status tracking and order fulfillment workflows.

### AI Assistant Implementation
A JSON-based knowledge base powers the farming assistant, using keyword matching algorithms to provide agricultural advice. The assistant covers topics like crop cultivation, soil health, pest management, and equipment usage.

### Frontend Architecture
The frontend uses Bootstrap 5 with a dark theme, implementing:
- Mobile-first responsive design
- Component-based Jinja2 templates with inheritance
- Dynamic cart management with session storage
- Real-time notification system with JavaScript polling
- Progressive enhancement for better user experience

### Admin System
Comprehensive admin dashboard provides:
- User management with farmer approval workflows
- Product and rental content moderation
- Analytics dashboard with revenue tracking
- System-wide oversight capabilities

## External Dependencies

### Third-Party Services
- **Razorpay**: Payment gateway integration for processing transactions (configured for test mode)
- **Gmail SMTP**: Email service for user verification and notifications using Flask-Mail
- **Bootstrap CDN**: Frontend framework delivered via CDN for UI components and styling
- **Font Awesome CDN**: Icon library for consistent visual elements

### Python Packages
- **Flask Ecosystem**: Core framework with SQLAlchemy ORM, Flask-Login for authentication, and Flask-Mail for email services
- **Pillow**: Image processing library for upload handling and optimization
- **Werkzeug**: WSGI utilities including security helpers for password hashing

### Database
- **SQLite**: Primary database for development with configuration support for PostgreSQL migration
- **SQLAlchemy**: Database abstraction layer with connection pooling and migration support

### Frontend Assets
- **Bootstrap 5**: CSS framework with dark theme implementation
- **Font Awesome**: Comprehensive icon library
- **Custom CSS**: Minimal overrides for brand-specific styling

The architecture prioritizes scalability, security, and user experience while maintaining simplicity in deployment and maintenance. The modular design allows for easy feature extensions and third-party service integrations.