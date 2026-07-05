# Store POS System

A professional Point of Sale (POS) and Inventory Management System built with **Python Flask**, **MySQL**, **Bootstrap 5**, and **JavaScript**.

---

## Features

### Authentication
- User Login
- Session Management
- Role-Based Access (Admin & Sales)
- Secure Logout

---

### Dashboard

- Total Inventory Items
- Today's Withdrawals
- Low Stock Indicator
- Total Returns
- Quick Navigation Cards

---

### Inventory Management

- Add New Items
- Edit Existing Items
- Delete Items
- Search Inventory
- Low Stock Highlight
- Pagination

---

### Withdrawal Module

- Search Inventory
- Multiple Item Withdrawal
- Shopping Cart Style Interface
- Project Assignment
- Remarks
- Automatic Invoice Generation
- Stock Deduction
- Professional Printable Invoice
- Withdrawal History
- Invoice Reprint
- Pagination

---

### Return Module

- Multiple Item Returns
- Return Cart
- Project Information
- Remarks
- Automatic Return Number Generation
- Stock Restoration
- Professional Printable Return Slip
- Return History
- Return Slip Reprint
- Pagination

---

### Invoice System

Withdrawal Invoice includes:

- Company Name
- Invoice Number
- Withdrawn By
- Project
- Remark
- Date
- Items
- Quantity
- Unit
- Print Button

---

### Return Slip

Return Slip includes:

- Company Name
- Return Number
- Returned By
- Project
- Remark
- Date
- Returned Items
- Quantity
- Unit
- Print Button

---

### User Roles

#### Administrator

Can:

- Manage Users
- Add Items
- Edit Items
- Delete Items
- Process Withdrawals
- Process Returns
- View History
- Print Receipts

---

#### Sales / Storekeeper

Can:

- Login
- Process Withdrawals
- Process Returns
- View Withdrawal History
- View Return History
- Print Existing Receipts

Cannot:

- Add Inventory
- Edit Inventory
- Delete Inventory
- Manage Users

---

## Technology Stack

Backend

- Python
- Flask

Database

- MySQL

Frontend

- HTML5
- CSS3
- Bootstrap 5
- JavaScript
- Jinja2 Templates

---

## Database Tables

users

Stores login information.

```
id
username
password
role
```

items

Stores inventory.

```
id
description
quantity
unit
```

withdrawals

Stores withdrawal header information.

```
id
invoice
withdrawn_by
project
remark
created_at
```

withdrawal_items

Stores individual withdrawn items.

```
id
withdrawal_id
item_id
quantity
project
remark
```

returns_group

Stores return receipt information.

```
id
return_no
project
remark
created_by
created_at
```

returns

Stores returned items.

```
id
return_group_id
item_id
quantity
reason
created_at
```

---

## Installation

### Clone Repository

```bash
git clone https://github.com/yourusername/store-pos.git
```

---

### Create Virtual Environment

```bash
python -m venv venv
```

Windows

```bash
venv\Scripts\activate
```

Linux

```bash
source venv/bin/activate
```

---

### Install Dependencies

```bash
pip install flask
pip install mysql-connector-python
```

Or

```bash
pip install -r requirements.txt
```

---

### Configure Database

Create MySQL database

```
pos
```

Import SQL tables.

---

### Run Application

```bash
python app.py
```

Open browser

```
http://127.0.0.1:5000
```

---

## Future Improvements

- Barcode Scanner
- QR Code Scanner
- Purchase Module
- Supplier Management
- Customer Management
- Stock Adjustment
- Reports Dashboard
- PDF Export
- Excel Export
- Email Receipts
- Audit Logs
- Activity Logs
- Notifications
- Dark Mode
- Multi-Branch Support
- REST API
- Backup & Restore

---

## Project Structure

```
POS_SYSTEM/

│
├── app.py
│
├── static/
│   ├── style.css
│   └── images/
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── items.html
│   ├── edit_item.html
│   ├── withdraw.html
│   ├── withdrawals.html
│   ├── return.html
│   ├── returns.html
│   ├── print_invoice.html
│   └── print_return.html
│
└── README.md
```

---

## License

This project is intended for educational and internal organizational use. You may modify and extend it to suit your operational requirements.

---

## Author

Developed by **Stanley** using **Python Flask** and **MySQL**.
