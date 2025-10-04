# Employee Expense Management System

A comprehensive web application for managing employee expenses with approval workflows. Built with Flask, this application supports role-based access for admins, managers, and employees, enabling efficient expense tracking, submission, and approval processes.

---

### Tech Stack

-   **Backend:** Python, Flask
-   **Database:** PostgreSQL
-   **ORM:** SQLAlchemy
-   **Frontend:** Jinja2 Templating, TailwindCSS (via CDN)
-   **Libraries:** Flask-WTF (Forms & Validation), Flask-Login (User Session Management), Flask-Bcrypt (Password Hashing)

---

### Features

- **Role-Based Access Control**: Supports Admin, Manager, and Employee roles with specific permissions.
- **User Management**: Admins can create, edit, delete, and manage users, assign managers, and configure approval sequences.
- **Expense Management**: Employees can add, edit, and submit expenses with receipt uploads, categorization, and remarks.
- **Approval Workflow**: Managers can review and approve expenses from their assigned employees, with currency conversion support.
- **Currency Conversion**: Automatic conversion of expense amounts to the manager's preferred currency using external API.
- **Profile Management**: Users can update their profiles, including photo uploads and country settings.
- **Password Management**: Secure password hashing, change password, and forget password with email notifications.
- **File Uploads**: Support for uploading receipts and profile photos.
- **Email Notifications**: Automated emails for password resets and notifications.

---

### Project Structure

```
expense_management/
├── app/
│   ├── __init__.py          # Flask app factory and configuration
│   ├── models.py            # Database models (User, Expense)
│   ├── routes.py            # Application routes and logic
│   ├── forms.py             # WTForms for user input validation
│   ├── static/              # Static files (CSS, JS, uploads)
│   │   └── uploads/         # Uploaded files (receipts, photos)
│   └── templates/           # Jinja2 templates
│       ├── admin/           # Admin-specific templates
│       ├── base.html        # Base template
│       └── ...              # Other templates (login, register, etc.)
├── config.py                # Configuration settings
├── run.py                   # Entry point to run the application
├── requirements.txt         # Python dependencies
├── example.env              # Example environment variables
├── .gitignore               # Git ignore rules
└── README.md                # This file
```

---

### Local Setup Instructions

These instructions will guide you through setting up and running the project locally.

**1. Install Python**

Ensure you have Python 3.8 or higher installed. You can download it from [python.org](https://www.python.org/downloads/).

**2. Install PostgreSQL**

Install PostgreSQL on your system. You can download it from [postgresql.org](https://www.postgresql.org/download/).

**3. Create a PostgreSQL User and Database**

After installing PostgreSQL, create a user and database for the application:

```bash
sudo -u postgres psql
CREATE USER hackathon_user WITH PASSWORD 'password123';
CREATE DATABASE hackathon_db OWNER hackathon_user;
\q
```

**4. Clone the Repository**

```bash
git clone https://github.com/AyushPatel2021/expense_management.git
cd expense_management
```

**5. Create a Python Virtual Environment**

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

**6. Install Dependencies**

Install the required Python packages:

```bash
pip install -r requirements.txt
```

**7. Set Up Environment Variables**

Copy the example environment file and configure it:

```bash
cp example.env .env
```

Edit `.env` and ensure the `DATABASE_URL` matches your PostgreSQL setup (default should work if you followed step 3).

**8. Run the Application**

Start the Flask development server:

```bash
python run.py
```

The application will be available at `http://localhost:5000`.

---

### Usage

1. **Registration**: New users can register as admins. Admins can then create additional users (employees and managers) via the admin panel.

2. **Login**: Users log in with their email and password. Based on their role, they are redirected to the appropriate dashboard.

3. **Admin Dashboard** (`/admin/users`):
   - View, create, edit, and delete users.
   - Assign roles (admin, manager, employee), managers, and approval sequences.
   - Send password reset emails to users.

4. **Employee Dashboard** (`/expenses`):
   - View personal expenses.
   - Add new expenses with details, categories, receipts, and remarks.
   - Edit draft expenses.
   - Submit expenses for approval.

5. **Manager Dashboard** (`/manager/approvals`):
   - View pending expenses from assigned employees.
   - Approve expenses (amounts are converted to manager's currency for review).

6. **Profile Management** (`/profile`):
   - Update personal information, country, and upload profile photos.

7. **Password Management**:
   - Change password via `/change_password`.
   - Reset password via `/forget_password` (requires email setup).

---

### Environment Variables

The application uses the following environment variables (configured in `.env`):

- `SECRET_KEY`: Secret key for Flask sessions (auto-generated if not set).
- `DATABASE_URL`: PostgreSQL database URI (e.g., `postgresql://user:password@localhost/dbname`).
- `MAIL_SERVER`: SMTP server for email notifications (e.g., `smtp.gmail.com`).
- `MAIL_PORT`: SMTP port (default: 587).
- `MAIL_USE_TLS`: Enable TLS for email (set to any value to enable).
- `MAIL_USERNAME`: SMTP username.
- `MAIL_PASSWORD`: SMTP password.
