import pytest

from app import app as flask_app

# a user from data/users.csv (populate_db.py hashes this password)
TEST_USERNAME = 'leah_osullivan'
TEST_PASSWORD = 'PaletteVault1!'


@pytest.fixture
def client():
    flask_app.config['TESTING'] = True
    # turn off CSRF so the tests can submit forms
    flask_app.config['WTF_CSRF_ENABLED'] = False
    with flask_app.test_client() as client:
        yield client


@pytest.fixture
def auth_client(client):
    """A test client that is already signed in as user 1 (leah_osullivan)."""
    client.post('/login', data={'username': TEST_USERNAME, 'password': TEST_PASSWORD})
    yield client
