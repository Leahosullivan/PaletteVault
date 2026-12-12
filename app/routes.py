# import the Flask functions used by the routes
from flask import render_template, redirect, url_for, request, flash, abort
# import the Flask-Login functions used to sign users in and out and protect pages
from flask_login import current_user, login_user, logout_user, login_required
# import urlsplit to check the 'next' page is inside PaletteVault
from urllib.parse import urlsplit
# import app variable from app package
from app import app
# import the form classes from our forms.py file
from app.forms import (LoginForm, RegistrationForm, ProductForm, UsageForm, WishlistForm,
                       EmptyForm)
# import the product database functions
from app.products import get_vault, find_by_barcode, add_product
# import the usage logging database functions
from app.usage import get_products_with_usage, get_product, get_usage_history, log_usage
# import the user account functions
from app.auth import get_user_by_username, create_user
# import the wishlist database functions
from app.wishlist import (get_wishlist, get_wishlist_item, add_wishlist_item,
                          delete_wishlist_item)


# create an association for the URL /
@app.route('/')
# create an association for the URL /index
@app.route('/index')
# only signed-in users can see their vault
@login_required
# create the index page to display the vault collection from the database
def index():
    products = get_vault(current_user.id)

    # dashboard figures calculated from the database rows
    expiring = [p for p in products if p['status'] != 'Fresh']
    avg_pan = round(sum(p['pan_progress'] for p in products) / len(products)) if products else 0

    return render_template('index.html', title='Home', products=products,
                           expiring_count=len(expiring), avg_pan=avg_pan)


# create an association for the URL /products/add
@app.route('/products/add', methods=['GET', 'POST'])
@login_required
# Use Case 1: scan or type a barcode, look it up, then save the product
def add():
    form = ProductForm()
    lookup = None

    # GET /products/add?wishlist_id=... comes from the "I Bought It" button on the Wishlist
    wishlist_item = None
    wishlist_id = request.args.get('wishlist_id', type=int)
    if wishlist_id:
        wishlist_item = get_wishlist_item(wishlist_id, current_user.id)
        if wishlist_item and request.method == 'GET':
            form.brand.data = wishlist_item['brand']
            form.product_name.data = wishlist_item['product_name']
            form.shade.data = wishlist_item['shade']
            form.category.data = wishlist_item['category']

    # GET /products/add?barcode=... comes from the scan bar on the Home page
    barcode = request.args.get('barcode', '').strip()
    if request.method == 'GET' and barcode:
        form.barcode.data = barcode
        lookup = find_by_barcode(barcode)
        if lookup:
            form.brand.data = lookup['brand']
            form.product_name.data = lookup['product_name']
            form.shade.data = lookup['shade']
            form.category.data = lookup['category']
            form.pao_months.data = lookup['pao_months']
        else:
            # alternative flow: barcode not found, user enters details manually
            flash('Barcode not found in PaletteVault - please enter the details manually.',
                  'info')

    if form.validate_on_submit():
        add_product(current_user.id, {
            'barcode': form.barcode.data,
            'brand': form.brand.data.strip(),
            'product_name': form.product_name.data.strip(),
            'shade': form.shade.data.strip() if form.shade.data else '',
            'category': form.category.data,
            'opened_date': form.opened_date.data,
            'pao_months': form.pao_months.data,
            'pan_progress': form.pan_progress.data,
        })
        # a bought wishlist item moves into the vault, so remove it from the wishlist
        if wishlist_item:
            delete_wishlist_item(wishlist_item['wishlist_id'], current_user.id)
        flash(f'{form.product_name.data} was added to your vault.', 'success')
        return redirect(url_for('index'))

    return render_template('add_product.html', title='Add Product', form=form, lookup=lookup,
                           wishlist_item=wishlist_item)


# create an association for the URL /usage
@app.route('/usage')
@login_required
# list the user's products so one can be picked for logging
def usage():
    products = get_products_with_usage(current_user.id)
    return render_template('usage.html', title='Usage Log', products=products)


# create an association for the URL /usage/<product_id>
@app.route('/usage/<int:product_id>', methods=['GET', 'POST'])
@login_required
# Use Case 3: log new pan progress for one product and show its history
def log_product_usage(product_id):
    product = get_product(product_id, current_user.id)
    if product is None:
        abort(404)

    form = UsageForm()

    if form.validate_on_submit():
        log_usage(product_id, form.pan_progress.data, form.notes.data)
        flash(f"Usage saved - {product['product_name']} is now at "
              f"{form.pan_progress.data}% pan progress.", 'success')
        return redirect(url_for('log_product_usage', product_id=product_id))

    # pre-fill the box with the current value the first time the page loads
    if form.pan_progress.data is None and not form.is_submitted():
        form.pan_progress.data = product['pan_progress']

    history = get_usage_history(product_id)
    return render_template('log_usage.html', title='Log Usage', product=product,
                           form=form, history=history)


# create an association for the URL /wishlist (GET to show the list, POST to add an item)
@app.route('/wishlist', methods=['GET', 'POST'])
@login_required
# Feature 4: show the user's wishlist and add new items to it
def wishlist():
    form = WishlistForm()

    if form.validate_on_submit():
        add_wishlist_item(current_user.id, {
            'brand': form.brand.data.strip(),
            'product_name': form.product_name.data.strip(),
            'shade': form.shade.data.strip() if form.shade.data else '',
            'category': form.category.data,
        })
        flash(f'{form.product_name.data} was added to your wishlist.', 'success')
        return redirect(url_for('wishlist'))

    items = get_wishlist(current_user.id)
    # one empty form supplies the CSRF token for every Remove button
    return render_template('wishlist.html', title='Wishlist', form=form, items=items,
                           delete_form=EmptyForm())


# create an association for the URL /wishlist/<wishlist_id>/delete (POST only, so a link
# cannot delete an item by accident)
@app.route('/wishlist/<int:wishlist_id>/delete', methods=['POST'])
@login_required
# Feature 4: remove an item from the wishlist
def delete_wishlist(wishlist_id):
    item = get_wishlist_item(wishlist_id, current_user.id)
    if item is None:
        abort(404)

    form = EmptyForm()
    if form.validate_on_submit():
        delete_wishlist_item(wishlist_id, current_user.id)
        flash(f"{item['product_name']} was removed from your wishlist.", 'info')
    return redirect(url_for('wishlist'))


# create an association for the URL /about
@app.route('/about')
# create the about page
def about():
    return render_template('about.html', title='About Us')


# create an association for the URL /login (GET to show the form, POST to submit it)
@app.route('/login', methods=['GET', 'POST'])
# Feature 3: sign in with a username and password checked against the hashed password
def login():
    # a user who is already signed in does not need the login page
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    # create an instance of a LoginForm obj and store in a variable called form
    form = LoginForm()

    if form.validate_on_submit():
        user = get_user_by_username(form.username.data.strip())
        if user is None or not user.check_password(form.password.data):
            flash('Invalid username or password.', 'error')
            return redirect(url_for('login'))

        login_user(user, remember=form.remember_me.data)
        flash(f'Welcome back, {user.username}!', 'success')

        # go back to the page the user was trying to open (only if it is inside this site)
        next_page = request.args.get('next')
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('index')
        return redirect(next_page)

    return render_template('login.html', title='Sign In', form=form)


# create an association for the URL /logout
@app.route('/logout')
# sign the user out and return to the login page
def logout():
    logout_user()
    flash('You have been signed out.', 'info')
    return redirect(url_for('login'))


# create an association for the URL /register
@app.route('/register', methods=['GET', 'POST'])
# Feature 3: create a new account (the password is hashed before it is saved)
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = RegistrationForm()

    if form.validate_on_submit():
        create_user(form.username.data.strip(), form.email.data.strip(), form.password.data)
        flash('Your account has been created - please sign in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html', title='Register', form=form)
