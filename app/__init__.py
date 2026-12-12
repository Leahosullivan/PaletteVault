# import from package Flask
from flask import Flask
# import LoginManager to handle user sessions (Feature 3)
from flask_login import LoginManager
# import config from Config
from config import Config

# create an app variable to store the __name__ passed from the Flask class
app = Flask(__name__)

# request Flask to read and apply Config class
app.config.from_object(Config)

# create the login manager and tell it which route shows the login page
login = LoginManager(app)
login.login_view = 'login'
login.login_message = 'Please sign in to view your vault.'
login.login_message_category = 'info'

# import routes and auth modules from the app package (at the bottom to avoid circular imports)
from app import routes, auth  # noqa: E402,F401
