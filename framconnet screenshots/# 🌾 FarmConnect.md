# 🌾 FarmConnect

An AI-powered agriculture marketplace built with Flask that connects **farmers** and **consumers** through a single platform. Farmers can sell agricultural products, rent farming equipment, manage orders, and interact with an AI-powered farming assistant, while consumers can purchase products and book agricultural equipment online.

---

## 📖 Overview

FarmConnect is designed to simplify agricultural commerce by providing a digital platform where farmers can directly reach consumers without intermediaries. The system also offers equipment rental, order management, notifications, secure authentication, and AI-assisted farming guidance.

---

## ✨ Key Features

### 👨‍🌾 Farmer Module
- Farmer Registration & Login
- Product Management
- Equipment Rental Management
- Order Management
- Dashboard Analytics

### 🛒 Consumer Module
- Browse Agricultural Products
- Purchase Products
- Rent Farming Equipment
- Booking History
- User Dashboard

### 🤖 AI Farming Assistant
- AI-powered farming guidance
- Crop-related assistance
- Agricultural recommendations

### 👨‍💼 Admin Module
- Manage Users
- Manage Products
- Manage Rentals
- Order Monitoring
- Dashboard Overview

### 🔐 Authentication
- User Registration
- Secure Login
- Email Verification
- Role-Based Access Control

---

# 🛠 Tech Stack

| Category | Technologies |
|-----------|-------------|
| Backend | Flask, Python |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite, SQLAlchemy |
| Authentication | Flask-Login |
| Email Service | Flask-Mail |
| Payment Gateway | Razorpay |
| Image Processing | Pillow |

---

# 📂 Project Structure

```text
FarmConnect/
│
├── blueprints/
├── static/
├── templates/
├── screenshots/
│
├── app.py
├── main.py
├── models.py
├── utils.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

# 📸 Application Preview

## 🏠 Home Page

![Home](screenshots/home.png)

---

## 👨‍🌾 Farmer Dashboard

![Farmer Dashboard](screenshots/farmer-dashboard.png)

---

## 🛒 Marketplace

![Marketplace](screenshots/marketplace.png)

---

## 🚜 Equipment Rental

![Equipment Rental](screenshots/equipment-rental.png)

---

## 🤖 AI Farming Assistant

![AI Assistant](screenshots/ai-assistant.png)

---

## 👤 User Dashboard

![User Dashboard](screenshots/user-dashboard.png)

---

## 👨‍💼 Admin Dashboard

![Admin Dashboard](screenshots/admin-dashboard.png)

---

# 🚀 Installation

### Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/FarmConnect.git
```

### Navigate to the project

```bash
cd FarmConnect
```

### Create a virtual environment

```bash
python -m venv venv
```

### Activate virtual environment

Windows

```bash
venv\Scripts\activate
```

Linux / macOS

```bash
source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the application

```bash
python main.py
```

The application will start at

```
http://127.0.0.1:5000
```

---

# 🔑 Environment Variables

Create a `.env` file and configure the following values if required.

```
SESSION_SECRET=

MAIL_USERNAME=
MAIL_PASSWORD=

RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
```

---

# 📌 Future Enhancements

- Product Recommendation System
- AI Crop Disease Detection
- Real-Time Chat Between Farmers & Consumers
- Online Payment Enhancements
- GPS-Based Nearby Farmer Search
- Cloud Deployment (AWS)

---

# 👨‍💻 Author

**Hemachandran M**

M.Sc. Software Systems

---

# ⭐ Support

If you found this project useful, consider giving it a ⭐ on GitHub.