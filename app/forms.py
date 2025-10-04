from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField, FloatField, DateField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, NumberRange, Optional
from app.models import User
from wtforms_sqlalchemy.fields import QuerySelectField
import requests

def manager_query():
    return User.query.filter_by(role='manager').all()

class RegistrationForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    country = SelectField('Country', choices=[], validators=[DataRequired()], validate_choice=False)
    submit = SubmitField('Sign Up')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('That email is taken. Please choose a different one.')

class AdminUserForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField(
        'Password',
        validators=[Optional(), Length(min=6)]
    )

    confirm_password = PasswordField(
        'Confirm Password',
        validators=[Optional(), EqualTo('password', message="Passwords must match")]
    )
    role = SelectField('Role', choices=[('manager', 'Manager'), ('employee', 'Employee')], validators=[DataRequired()])
    employee_id = QuerySelectField(
        'Manager',
        query_factory=lambda: User.query.filter_by(role='manager').all(),
        allow_blank=True,
        get_label='name'
    )
    description = TextAreaField('Description about Rules', validators=[Length(max=500)])
    is_manager_approver = BooleanField('Is Manager Approver')
    minimal_approval_percentage = FloatField('Minimal Approval Percentage', validators=[NumberRange(min=0, max=100)])
    submit = SubmitField('Submit')

    def __init__(self, user=None, *args, **kwargs):
        super(AdminUserForm, self).__init__(*args, **kwargs)
        self.user = user

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user and (not self.user or user.id != self.user.id):
            raise ValidationError('That email is taken. Please choose a different one.')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')



class ForgetPasswordForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Send Reset Password')

from flask_wtf.file import FileField, FileAllowed

class ChangePasswordForm(FlaskForm):
    password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm New Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Change Password')

class ProfileForm(FlaskForm):
    photo = FileField('Profile Photo', validators=[FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    name = StringField('Name', validators=[DataRequired(), Length(min=2, max=100)])
    country = SelectField('Country', choices=[], validators=[DataRequired()])
    submit = SubmitField('Update Profile')


from flask_login import current_user
from wtforms import FileField
from flask_wtf.file import FileAllowed, FileRequired

class ExpenseForm(FlaskForm):
    receipt = FileField('Receipt', validators=[FileAllowed(['jpg', 'jpeg', 'png', 'pdf'], 'Images and PDFs only!')])
    description = TextAreaField('Description', validators=[DataRequired()])
    category = SelectField('Category', choices=[
        ('Food', 'Food'),
        ('Travel', 'Travel'),
        ('Accommodation', 'Accommodation'),
        ('Transport', 'Transport'),
        ('Entertainment', 'Entertainment'),
        ('Other', 'Other')
    ], validators=[DataRequired()])
    total_amount = FloatField('Total Amount', validators=[DataRequired()])
    currency = SelectField('Currency', choices=[], validators=[DataRequired()])
    expense_date = DateField('Expense Date', validators=[DataRequired()])
    paid_by = SelectField('Paid By', coerce=int, validators=[DataRequired()])
    remark = TextAreaField('Remark')
    state = SelectField('State', choices=[
        ('draft', 'Draft'),
        ('waiting for approval', 'Waiting for Approval'),
        ('approved', 'Approved')
    ], default='draft')
    approver_id = SelectField('Approver', coerce=int, validators=[Optional()])
    approved_datetime = StringField('Approved DateTime', render_kw={'readonly': True})
    submit = SubmitField('Submit')

    def __init__(self, *args, **kwargs):
        super(ExpenseForm, self).__init__(*args, **kwargs)
        # Populate paid_by choices with users
        from app.models import User
        self.paid_by.choices = [(user.id, user.name) for user in User.query.all()]
        self.approver_id.choices = [(0, 'Select Approver')] + [(user.id, user.name) for user in User.query.all()]

        # Set default paid_by to current user if not set
        if not self.paid_by.data:
            self.paid_by.data = current_user.id

        # Fetch currencies from API and populate choices
        try:
            response = requests.get('https://restcountries.com/v3.1/all?fields=name,currencies', timeout=5)
            response.raise_for_status()
            data = response.json()
            currency_set = set()
            for country in data:
                currencies = country.get('currencies', {})
                for code in currencies.keys():
                    currency_set.add(code)
            currency_choices = sorted([(code, code) for code in currency_set])
        except Exception:
            # Fallback to common currencies
            currency_choices = [
                ('USD', 'USD'),
                ('EUR', 'EUR'),
                ('GBP', 'GBP'),
                ('JPY', 'JPY'),
                ('INR', 'INR')
            ]
        self.currency.choices = currency_choices

        # Set default currency to current user's currency if not set or invalid
        if not self.currency.data or self.currency.data not in dict(self.currency.choices):
            self.currency.data = current_user.currency
