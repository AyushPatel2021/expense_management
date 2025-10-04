from flask import render_template, url_for, flash, redirect, request, Blueprint, abort, current_app
from app import db
from app.forms import RegistrationForm, LoginForm, ChangePasswordForm, AdminUserForm, ProfileForm, ForgetPasswordForm, ExpenseForm
from app.models import User, Expense
from flask_login import login_user, current_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import requests
import os

def convert_currency(amount, from_currency, to_currency):
    if from_currency == to_currency:
        return amount
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_currency}"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        rate = data['rates'].get(to_currency)
        if rate:
            return amount * rate
        else:
            return amount  # fallback to original if rate not found
    except Exception as e:
        print(f"Currency conversion error: {e}")
        return amount  # fallback

main = Blueprint('main', __name__)

def admin_required(func):
    from functools import wraps
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return func(*args, **kwargs)
    return decorated_view

@main.route("/admin/users")
@login_required
@admin_required
def admin_user_list():
    users = User.query.filter(User.role != 'admin').all()
    return render_template('admin/user_list.html', users=users, title='User Management')


@main.route("/admin/users/create", methods=['GET', 'POST'])
@login_required
@admin_required
def admin_user_create():
    form = AdminUserForm()

    # Get admin user's country to assign to new user
    admin_country = current_user.country if current_user.is_authenticated else 'United States'

    # We do not show country in form, so no need to populate country choices

    # Generate random password before validation
    if not form.password.data:
        random_password = generate_random_password()
        form.password.data = random_password
        form.confirm_password.data = random_password

    # Get all users for drag-and-drop list
    users = User.query.filter(User.role != 'admin').all()

    if form.validate_on_submit():
        # Create user with admin's country and currency
        currency_code = current_user.currency if current_user.is_authenticated else 'USD'

        user = User(
            name=form.name.data,
            email=form.email.data,
            country=admin_country,
            currency=currency_code,
            role=form.role.data,
            employee_id=form.employee_id.data.id if form.employee_id.data else None,
            description=form.description.data,
            is_manager_approver=form.is_manager_approver.data,
            minimal_approval_percentage=form.minimal_approval_percentage.data
        )
        user.set_password(form.password.data)

        try:
            db.session.add(user)
            db.session.commit()

            # Update sequence_dict based on drag and drop order and active users
            ordered_users = request.form.getlist('ordered_users')
            active_users = request.form.getlist('active_users')
            sequence_dict = {i+1: int(uid) for i, uid in enumerate(ordered_users) if uid in active_users}
            user.sequence_dict = sequence_dict
            db.session.add(user)
            db.session.commit()

            flash(f"User '{user.name}' created successfully!", 'success')
            return redirect(url_for('main.admin_user_list'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating user: {str(e)}', 'danger')

    return render_template('admin/user_form.html', form=form, title='Create User', users=users)


@main.route("/admin/users/delete/<int:user_id>", methods=['POST'])
@login_required
@admin_required
def admin_user_delete(user_id):
    user = User.query.get_or_404(user_id)
    
    # Prevent deleting admins (though list excludes them, extra safety)
    if user.role == 'admin':
        flash('Cannot delete admin users.', 'danger')
        return redirect(url_for('main.admin_user_list'))
    
    try:
        # Optional: Handle employees (e.g., set their manager to None)
        if user.employees:
            for employee in user.employees:
                employee.employee_id = None  # Reassign or nullify
        
        db.session.delete(user)
        db.session.commit()
        flash(f"User  '{user.name}' deleted successfully!", 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}', 'danger')
    
    return redirect(url_for('main.admin_user_list'))


@main.route("/admin/users/edit/<int:user_id>", methods=['GET', 'POST'])
@login_required
@admin_required
def admin_user_edit(user_id):
    user = User.query.get_or_404(user_id)
    form = AdminUserForm(user=user, obj=user)

    # Get all users for drag-and-drop list
    users = User.query.filter(User.role != 'admin').all()
    if user.sequence_dict:
        ordered_ids = list(user.sequence_dict.values())
        ordered_users = [u for u in users if u.id in ordered_ids]
        ordered_users.sort(key=lambda u: list(user.sequence_dict.values()).index(u.id))
        remaining = [u for u in users if u.id not in ordered_ids]
        users = ordered_users + remaining

    if request.method == 'GET':
        form.employee_id.data = user.manager
        # Show masked password on edit
        form.password.data = generate_random_password()
    if form.validate_on_submit():
        # Keep country and currency unchanged (same as admin)
        # Do not update password on edit

        user.name = form.name.data
        # Do not update email on edit to avoid creating new user
        # user.email = form.email.data
        user.role = form.role.data
        user.employee_id = form.employee_id.data.id if form.employee_id.data else None
        user.description = form.description.data
        user.is_manager_approver = form.is_manager_approver.data
        user.minimal_approval_percentage = form.minimal_approval_percentage.data
        try:
            db.session.commit()

            # Update sequence_dict based on drag and drop order and active users
            ordered_users = request.form.getlist('ordered_users')
            active_users = request.form.getlist('active_users')
            sequence_dict = {i+1: int(uid) for i, uid in enumerate(ordered_users) if uid in active_users}
            user.sequence_dict = sequence_dict
            db.session.add(user)
            db.session.commit()

            flash('User updated successfully.', 'success')
            return redirect(url_for('main.admin_user_list'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating user: {str(e)}', 'danger')
    else:
        print(form.errors)

    return render_template('admin/user_form.html', form=form, title='Edit User', users=users, user=user)


@main.route("/admin/users/send_password/<int:user_id>")
@login_required
@admin_required
def admin_send_password(user_id):
    user = User.query.get_or_404(user_id)
    new_password = generate_random_password()
    user.set_password(new_password)
    db.session.commit()

    # Send email
    msg = Message('Your New Password', sender='noreply@demo.com', recipients=[user.email])
    msg.body = f'Your new password is: {new_password}\nPlease log in and change it immediately.'
    mail.send(msg)

    flash(f'New password sent to {user.email}', 'success')
    return redirect(url_for('main.admin_user_list'))

@main.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    else:
        return redirect(url_for('main.login'))

@main.route("/home")
@login_required
def home():
    if current_user.role == 'admin':
        return redirect(url_for('main.admin_user_list'))
    elif current_user.role == 'employee':
        return redirect(url_for('main.expense_list'))
    elif current_user.role == 'manager':
        return redirect(url_for('main.manager_approvals'))
    return render_template('index.html')


def employee_required(func):
    from functools import wraps
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'employee':
            abort(403)
        return func(*args, **kwargs)
    return decorated_view

def manager_required(func):
    from functools import wraps
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'manager':
            abort(403)
        return func(*args, **kwargs)
    return decorated_view


@main.route("/expenses")
@login_required
@employee_required
def expense_list():
    expenses = Expense.query.filter_by(paid_by_id=current_user.id).all()
    return render_template('expense_list.html', expenses=expenses, title='My Expenses')


@main.route("/expenses/add", methods=['GET', 'POST'])
@login_required
@employee_required
def add_expense():
    form = ExpenseForm()
    form.state.data = 'draft'  # Set default state for new expenses
    if form.validate_on_submit():
        receipt_filename = None
        if form.receipt.data:
            receipt_file = form.receipt.data
            receipt_filename = secure_filename(receipt_file.filename)
            receipt_path = os.path.join(current_app.root_path, 'static', 'uploads', receipt_filename)
            os.makedirs(os.path.dirname(receipt_path), exist_ok=True)
            receipt_file.save(receipt_path)

        expense = Expense(
            receipt=receipt_filename,
            description=form.description.data,
            category=form.category.data,
            total_amount=form.total_amount.data,
            currency=form.currency.data,
            expense_date=form.expense_date.data,
            paid_by_id=form.paid_by.data,
            remark=form.remark.data,
            state='draft'
        )
        db.session.add(expense)
        db.session.commit()
        flash('Expense created successfully!', 'success')
        return redirect(url_for('main.expense_list'))
    else:
        print(form.errors)
    return render_template('add_expense.html', form=form, title='Add Expense')


@main.route("/expenses/edit/<int:expense_id>", methods=['GET', 'POST'])
@login_required
@employee_required
def edit_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    if expense.paid_by_id != current_user.id:
        abort(403)
    form = ExpenseForm(obj=expense)
    if form.validate_on_submit():
        if form.receipt.data:
            receipt_file = form.receipt.data
            receipt_filename = secure_filename(receipt_file.filename)
            receipt_path = os.path.join(current_app.root_path, 'static', 'uploads', receipt_filename)
            os.makedirs(os.path.dirname(receipt_path), exist_ok=True)
            receipt_file.save(receipt_path)
            expense.receipt = receipt_filename

        expense.description = form.description.data
        expense.category = form.category.data
        expense.total_amount = form.total_amount.data
        expense.currency = form.currency.data
        expense.expense_date = form.expense_date.data
        expense.paid_by_id = form.paid_by.data
        expense.remark = form.remark.data
        db.session.commit()
        flash('Expense updated successfully!', 'success')
        return redirect(url_for('main.expense_list'))
    return render_template('edit_expense.html', form=form, title='Edit Expense')


@main.route("/expenses/submit/<int:expense_id>", methods=['POST'])
@login_required
@employee_required
def submit_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    if expense.paid_by_id != current_user.id or expense.state != 'draft':
        abort(403)
    expense.state = 'waiting for approval'
    db.session.commit()
    flash('Expense submitted for approval!', 'success')
    return redirect(url_for('main.expense_list'))

@main.route("/manager/approvals")
@login_required
@manager_required
def manager_approvals():
    # Get expenses from employees of this manager that are waiting for approval
    expenses = Expense.query.join(User, Expense.paid_by).filter(
        User.employee_id == current_user.id,
        Expense.state == 'waiting for approval'
    ).all()
    # Convert amounts to manager's currency
    for expense in expenses:
        expense.converted_amount = convert_currency(expense.total_amount, expense.currency, current_user.currency)
    return render_template('manager_approval_list.html', expenses=expenses, title='Pending Approvals')

@main.route("/manager/approve/<int:expense_id>", methods=['POST'])
@login_required
@manager_required
def approve_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    # Check if the expense is from one of the manager's employees and waiting for approval
    if expense.paid_by.employee_id != current_user.id or expense.state != 'waiting for approval':
        abort(403)
    expense.state = 'approved'
    expense.approver_id = current_user.id
    expense.approved_datetime = datetime.utcnow()
    db.session.commit()
    flash('Expense approved successfully!', 'success')
    return redirect(url_for('main.manager_approvals'))

@main.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = RegistrationForm()
    # Fetch countries from API for the country select field
    countries_data = []
    try:
        response = requests.get('https://restcountries.com/v3.1/all?fields=name,currencies')
        if response.status_code == 200:
            countries_data = response.json()
    except Exception as e:
        countries_data = []
    # Prepare choices for SelectField as (country_name, country_name)
    if countries_data:
        country_choices = sorted([(country['name']['common'], country['name']['common']) for country in countries_data])
    else:
        country_choices = [('United States', 'United States'), ('India', 'India'), ('United Kingdom', 'United Kingdom')]  # default countries
    form.country.choices = country_choices

    if form.validate_on_submit():
        # Find selected country currency
        selected_country = form.country.data
        currency_code = ''
        for country in countries_data:
            if country['name']['common'] == selected_country:
                # currencies is a dict with currency code as key
                if 'currencies' in country and country['currencies']:
                    currency_code = list(country['currencies'].keys())[0]
                break
        if not currency_code:
            currency_code = 'USD'
        hashed_password = generate_password_hash(form.password.data)  # use werkzeug

        user = User(
            name=form.name.data,
            email=form.email.data,
            password_hash=hashed_password,
            country=selected_country,
            currency=currency_code,
            role='admin'  # default role
        )
        try:
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash('Your account has been created! You are now logged in.', 'success')
            if user.role == 'admin':
                return redirect(url_for('main.admin_user_list'))
            else:
                return redirect(url_for('main.home'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error registering user: {str(e)}', 'danger')
    return render_template('register.html', title='Register', form=form)

@main.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            elif user.role == 'admin':
                return redirect(url_for('main.admin_user_list'))
            else:
                return redirect(url_for('main.home'))
        else:
            flash('Login Unsuccessful. Please check email and password.', 'danger')
    return render_template('login.html', title='Login', form=form)

import random
import string
from flask_mail import Message
from app import mail

def generate_random_password(length=10):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for i in range(length))

@main.route("/forget_password", methods=['GET', 'POST'])
def forget_password():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = ForgetPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            new_password = generate_random_password()
            user.set_password(new_password)
            db.session.commit()
            # Send email with new password
            msg = Message('Your New Password', sender='noreply@demo.com', recipients=[user.email])
            msg.body = f'Your new password is: {new_password}\nPlease log in and change your password immediately.'
            mail.send(msg)
            flash('A new password has been sent to your email.', 'success')
            return redirect(url_for('main.login'))
        else:
            flash('Email not found. Please check and try again.', 'danger')
    return render_template('forget_password.html', title='Forget Password', form=form)

@main.route("/profile", methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm()
    # Populate countries
    countries_data = []
    try:
        response = requests.get('https://restcountries.com/v3.1/all?fields=name,currencies')
        if response.status_code == 200:
            countries_data = response.json()
    except Exception:
        countries_data = []
    
    country_choices = sorted(
        [(c['name']['common'], c['name']['common']) for c in countries_data]
    ) if countries_data else [('United States', 'United States'), ('India', 'India'), ('United Kingdom', 'United Kingdom')]
    
    form.country.choices = country_choices

    if request.method == 'GET':
        form.name.data = current_user.name
        form.country.data = current_user.country

    if form.validate_on_submit():
        current_user.name = form.name.data
        current_user.country = form.country.data

        # Update currency based on selected country
        selected_country = form.country.data
        currency_code = ''
        for country in countries_data:
            if country['name']['common'] == selected_country:
                if 'currencies' in country and country['currencies']:
                    currency_code = list(country['currencies'].keys())[0]
                break
        if not currency_code:
            currency_code = 'USD'
        current_user.currency = currency_code

        if form.photo.data:
            filename = secure_filename(form.photo.data.filename)
            upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            filepath = os.path.join(upload_folder, filename)
            form.photo.data.save(filepath)
            current_user.photo = f'uploads/{filename}'

        try:
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('main.profile'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating profile: {str(e)}', 'danger')

    return render_template('profile.html', title='Profile', form=form)

@main.route("/change_password", methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        # Check if new password is different from current password
        if current_user.check_password(form.password.data):
            flash('New password must be different from the current password.', 'danger')
            return redirect(url_for('main.change_password'))
        current_user.set_password(form.password.data)
        db.session.commit()
        flash('Your password has been updated!', 'success')
        return redirect(url_for('main.home'))
    return render_template('change_password.html', title='Change Password', form=form)

@main.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('main.home'))

# Add other application routes here
