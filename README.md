# Odoo Hackathon 2025 Submission

A web application built from scratch for the Odoo Hackathon 2025. This project follows professional development practices with a focus on a robust backend architecture.

---

### Tech Stack

-   **Backend:** Python, Flask
-   **Database:** PostgreSQL
-   **ORM:** SQLAlchemy
-   **Frontend:** Jinja2 Templating, TailwindCSS (via CDN)
-   **Libraries:** Flask-WTF (Forms & Validation), Flask-Login (User Session Management), Flask-Bcrypt (Password Hashing)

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
