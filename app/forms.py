# import date to check the opened date is not in the future
from datetime import date

# import web elements from WTF
from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, BooleanField, SubmitField,
                     SelectField, DateField, IntegerField, TextAreaField)
from wtforms.validators import (DataRequired, EqualTo, InputRequired, Length,
                                NumberRange, Optional, Regexp, ValidationError)

# import the user lookups used to stop duplicate accounts
from app.auth import get_user_by_username, email_exists

# product categories (must match the CHECK constraint in database/create_tables.sql)
CATEGORIES = [('Face', 'Face'), ('Eyes', 'Eyes'), ('Lips', 'Lips'),
              ('Cheeks', 'Cheeks'), ('Brows', 'Brows')]


# create a class for the web elements needed for a Login Form
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')


# create a class for the web elements needed for a Register Form
class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[
        DataRequired(), Length(min=3, max=50),
        Regexp(r'^[A-Za-z0-9_.]+$',
               message='Username can only use letters, numbers, dots and underscores.')])
    email = StringField('Email', validators=[
        DataRequired(), Length(max=120),
        Regexp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', message='Please enter a valid email address.')])
    password = PasswordField('Password', validators=[
        DataRequired(), Length(min=8, message='Password must be at least 8 characters.')])
    password2 = PasswordField('Repeat Password',
                              validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

    # extra checks: the username and email must not already be in the users table
    def validate_username(self, field):
        if get_user_by_username(field.data):
            raise ValidationError('That username is already taken.')

    def validate_email(self, field):
        if email_exists(field.data):
            raise ValidationError('An account with that email already exists.')


# create a class for the web elements needed to add a product to the vault
class ProductForm(FlaskForm):
    barcode = StringField('Barcode (EAN/UPC)', validators=[
        Optional(), Regexp(r'^[0-9]{8,13}$', message='Barcode must be 8 to 13 digits.')])
    brand = StringField('Brand', validators=[DataRequired(), Length(max=60)])
    product_name = StringField('Product Name', validators=[DataRequired(), Length(max=100)])
    shade = StringField('Shade', validators=[Optional(), Length(max=50)])
    category = SelectField('Category', choices=CATEGORIES, validators=[DataRequired()])
    opened_date = DateField('Opened Date', validators=[DataRequired()])
    pao_months = IntegerField('PAO (months)', validators=[
        InputRequired(), NumberRange(min=1, max=60, message='PAO must be 1 to 60 months.')])
    pan_progress = IntegerField('Pan Progress (%)', default=0, validators=[
        InputRequired(), NumberRange(min=0, max=100, message='Pan progress must be 0 to 100.')])
    submit = SubmitField('Add to Vault')

    # extra check: a product cannot be opened in the future
    def validate_opened_date(self, field):
        if field.data and field.data > date.today():
            raise ValidationError('Opened date cannot be in the future.')


# create a class for the web elements needed to log usage of a product
class UsageForm(FlaskForm):
    # InputRequired (not DataRequired) so that 0 is accepted as a valid value
    pan_progress = IntegerField('New Pan Progress (%)', validators=[
        InputRequired(message='Please enter a number between 0 and 100.'),
        NumberRange(min=0, max=100, message='Pan progress must be between 0 and 100.')])
    notes = TextAreaField('Notes (optional)', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Save Usage')


# create a class for the web elements needed to add an item to the wishlist
class WishlistForm(FlaskForm):
    brand = StringField('Brand', validators=[DataRequired(), Length(max=60)])
    product_name = StringField('Product Name', validators=[DataRequired(), Length(max=100)])
    shade = StringField('Shade', validators=[Optional(), Length(max=50)])
    category = SelectField('Category', choices=CATEGORIES, validators=[DataRequired()])
    submit = SubmitField('Add to Wishlist')


# create a form with only a button, used for actions such as Remove so that
# the request is protected by the CSRF token
class EmptyForm(FlaskForm):
    submit = SubmitField('Remove')
