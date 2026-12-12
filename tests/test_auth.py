"""Tests for Feature 3: register, sign in, sign out and protected pages.
These need the database: run initialise_db.py and populate_db.py first."""
import psycopg2

from config import Config
from tests.conftest import TEST_USERNAME, TEST_PASSWORD

NEW_USERNAME = 'pytest_user'


def delete_test_user():
    conn = psycopg2.connect(Config.DATABASE_URL)
    with conn, conn.cursor() as cur:
        cur.execute('DELETE FROM users WHERE username = %s', (NEW_USERNAME,))
    conn.close()


def get_saved_hash():
    conn = psycopg2.connect(Config.DATABASE_URL)
    with conn, conn.cursor() as cur:
        cur.execute('SELECT password_hash FROM users WHERE username = %s', (NEW_USERNAME,))
        row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------- GET /login ----------
def test_login_page_loads(client):
    response = client.get('/login')
    assert response.status_code == 200
    assert b'Sign In' in response.data


# ---------- POST /login ----------
def test_login_with_correct_details_redirects_home(client):
    response = client.post('/login', data={'username': TEST_USERNAME,
                                           'password': TEST_PASSWORD})
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/index')


def test_login_shows_username_in_navbar(client):
    response = client.post('/login', data={'username': TEST_USERNAME,
                                           'password': TEST_PASSWORD}, follow_redirects=True)
    assert b'Hi, leah_osullivan' in response.data
    assert b'Logout' in response.data


def test_login_with_wrong_password_is_rejected(client):
    response = client.post('/login', data={'username': TEST_USERNAME,
                                           'password': 'wrong-password'}, follow_redirects=True)
    assert b'Invalid username or password.' in response.data


def test_login_empty_fields_show_errors(client):
    response = client.post('/login', data={'username': '', 'password': ''})
    assert response.status_code == 200
    assert b'This field is required.' in response.data


# ---------- GET /logout ----------
def test_logout_signs_user_out(auth_client):
    response = auth_client.get('/logout', follow_redirects=True)
    assert b'You have been signed out.' in response.data
    # the vault is protected again after signing out
    assert auth_client.get('/').status_code == 302


# ---------- protected pages ----------
def test_vault_redirects_to_login_when_signed_out(client):
    response = client.get('/')
    assert response.status_code == 302
    assert '/login' in response.headers['Location']


def test_add_product_redirects_to_login_when_signed_out(client):
    assert client.get('/products/add').status_code == 302


def test_usage_redirects_to_login_when_signed_out(client):
    assert client.get('/usage').status_code == 302


# ---------- GET /register ----------
def test_register_page_loads(client):
    response = client.get('/register')
    assert response.status_code == 200
    assert b'Register' in response.data


# ---------- POST /register ----------
def test_register_creates_user_with_hashed_password(client):
    delete_test_user()
    response = client.post('/register', data={
        'username': NEW_USERNAME, 'email': 'pytest@example.com',
        'password': 'Secret123!', 'password2': 'Secret123!'}, follow_redirects=True)
    assert b'Your account has been created' in response.data
    saved_hash = get_saved_hash()
    # the password must be stored as a hash, never as plain text
    assert saved_hash is not None
    assert saved_hash != 'Secret123!'
    assert saved_hash.startswith(('scrypt:', 'pbkdf2:'))
    # the new user can sign in
    response = client.post('/login', data={'username': NEW_USERNAME,
                                           'password': 'Secret123!'}, follow_redirects=True)
    assert b'Hi, pytest_user' in response.data
    delete_test_user()


def test_register_passwords_must_match(client):
    response = client.post('/register', data={
        'username': 'jane', 'email': 'jane@example.com',
        'password': 'Secret123!', 'password2': 'Different1!'})
    assert response.status_code == 200
    assert b'Field must be equal to password.' in response.data


def test_register_duplicate_username_is_rejected(client):
    response = client.post('/register', data={
        'username': TEST_USERNAME, 'email': 'new@example.com',
        'password': 'Secret123!', 'password2': 'Secret123!'})
    assert b'That username is already taken.' in response.data


def test_register_duplicate_email_is_rejected(client):
    response = client.post('/register', data={
        'username': 'brand_new', 'email': 'leah.osullivan@example.com',
        'password': 'Secret123!', 'password2': 'Secret123!'})
    assert b'An account with that email already exists.' in response.data


def test_register_short_password_is_rejected(client):
    response = client.post('/register', data={
        'username': 'brand_new', 'email': 'brand_new@example.com',
        'password': 'short', 'password2': 'short'})
    assert b'Password must be at least 8 characters.' in response.data
