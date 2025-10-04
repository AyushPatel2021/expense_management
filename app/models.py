from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class User(db.Model, UserMixin):
    __tablename__ = 'users'  # explicit table name

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(512), nullable=False)  # long enough for modern hashes
    country = db.Column(db.String(100), nullable=False)
    currency = db.Column(db.String(10), nullable=False)
    photo = db.Column(db.String(200), nullable=True)  # path to uploaded photo
    role = db.Column(db.String(20), nullable=False, default='admin')
    employee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # self-referential FK for manager
    manager = db.relationship('User', remote_side=[id], backref='employees', lazy='select')
    description = db.Column(db.Text, nullable=True)  # description about rules
    is_manager_approver = db.Column(db.Boolean, default=False)
    minimal_approval_percentage = db.Column(db.Float, nullable=True)
    sequence_dict = db.Column(db.JSON, nullable=True)

    # Use werkzeug hashing consistently
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"User('{self.name}', '{self.email}')"


class Expense(db.Model):
    __tablename__ = 'expenses'

    id = db.Column(db.Integer, primary_key=True)
    receipt = db.Column(db.String(200), nullable=True)  # path to uploaded receipt
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), nullable=False)
    expense_date = db.Column(db.Date, nullable=False)

    paid_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    paid_by = db.relationship(
        'User',
        foreign_keys=[paid_by_id],        # 👈 explicitly tell which FK
        backref='expenses_paid',
        lazy=True
    )

    remark = db.Column(db.Text, nullable=True)
    state = db.Column(db.String(20), nullable=False, default='draft')  # draft, waiting for approval, approved

    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    approver = db.relationship(
        'User',
        foreign_keys=[approver_id],       # 👈 explicitly tell which FK
        backref='approved_expenses',
        lazy=True
    )

    approved_datetime = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"Expense('{self.description}', '{self.total_amount}')"




