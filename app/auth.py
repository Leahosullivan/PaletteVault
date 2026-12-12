"""User accounts: register, sign in and load the signed-in user (Feature 3)."""
# import UserMixin to give the User class the properties Flask-Login needs
from flask_login import UserMixin
# import Werkzeug functions to hash and check passwords
from werkzeug.security import generate_password_hash, check_password_hash

from app import login
from app.db import get_db, query_one


# create a class to hold one row of the users table
class User(UserMixin):
    def __init__(self, row):
        self.id = row['user_id']
        self.username = row['username']
        self.email = row['email']
        self.password_hash = row['password_hash']

    # compare a typed password with the stored hash (the plain password is never stored)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


def get_user_by_id(user_id):
    """Return the User with this ID, or None."""
    row = query_one('SELECT * FROM users WHERE user_id = %s', (user_id,))
    return User(row) if row else None


def get_user_by_username(username):
    """Return the User with this username (case insensitive), or None."""
    row = query_one('SELECT * FROM users WHERE LOWER(username) = LOWER(%s)', (username,))
    return User(row) if row else None


def email_exists(email):
    """True if another account already uses this email address."""
    return query_one('SELECT 1 FROM users WHERE LOWER(email) = LOWER(%s)', (email,)) is not None


def create_user(username, email, password):
    """Save a new user with a hashed password. Returns the new user ID."""
    conn = get_db()
    with conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO users (username, email, password_hash)
                VALUES (%s, %s, %s)
                RETURNING user_id
            """, (username, email.lower(), generate_password_hash(password)))
            return cur.fetchone()[0]


# Flask-Login calls this on every request to load the signed-in user from the session
@login.user_loader
def load_user(user_id):
    return get_user_by_id(int(user_id))
