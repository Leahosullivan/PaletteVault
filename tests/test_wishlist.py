"""Tests for Feature 4: the Wishlist.
These need the database: run initialise_db.py and populate_db.py first."""
from datetime import date

import psycopg2

from config import Config

TEST_BRAND = 'Pytest Beauty'
# wishlist item 5 belongs to user 2 (aoife_murphy), not the signed-in test user
OTHER_USERS_ITEM = 5


def run_sql(sql, params=None, fetch=False):
    conn = psycopg2.connect(Config.DATABASE_URL)
    with conn, conn.cursor() as cur:
        cur.execute(sql, params)
        result = cur.fetchall() if fetch else None
    conn.close()
    return result


def delete_test_rows():
    run_sql('DELETE FROM wishlist_items WHERE brand = %s', (TEST_BRAND,))
    run_sql('DELETE FROM products WHERE brand = %s', (TEST_BRAND,))


def add_test_wishlist_item(product_name='Pytest Blush'):
    """Insert a wishlist item for user 1 and return its ID."""
    rows = run_sql("""INSERT INTO wishlist_items (user_id, brand, product_name, shade, category)
                      VALUES (1, %s, %s, 'Pink', 'Cheeks') RETURNING wishlist_id""",
                   (TEST_BRAND, product_name), fetch=True)
    return rows[0][0]


# ---------- GET /wishlist ----------
def test_wishlist_redirects_to_login_when_signed_out(client):
    response = client.get('/wishlist')
    assert response.status_code == 302
    assert '/login' in response.headers['Location']


def test_wishlist_page_lists_own_items(auth_client):
    response = auth_client.get('/wishlist')
    assert response.status_code == 200
    assert b'My Wishlist' in response.data
    assert b'Peptide Lip Tint' in response.data


def test_wishlist_does_not_show_other_users_items(auth_client):
    response = auth_client.get('/wishlist')
    # belongs to user 2
    assert b'Hollywood Flawless Filter' not in response.data


# ---------- POST /wishlist ----------
def test_add_wishlist_item_saves_to_database(auth_client):
    delete_test_rows()
    response = auth_client.post('/wishlist', data={
        'brand': TEST_BRAND, 'product_name': 'Pytest Lip Gloss',
        'shade': 'Clear', 'category': 'Lips'}, follow_redirects=True)
    assert b'was added to your wishlist' in response.data
    assert b'Pytest Lip Gloss' in response.data
    assert run_sql('SELECT 1 FROM wishlist_items WHERE brand = %s', (TEST_BRAND,), fetch=True)
    delete_test_rows()


def test_add_wishlist_item_empty_fields_show_errors(auth_client):
    response = auth_client.post('/wishlist', data={'brand': '', 'product_name': '',
                                                   'category': 'Lips'})
    assert response.status_code == 200
    assert b'This field is required.' in response.data


def test_add_wishlist_item_bad_category_is_rejected(auth_client):
    response = auth_client.post('/wishlist', data={'brand': TEST_BRAND,
                                                   'product_name': 'Bad', 'category': 'Nails'})
    assert b'Not a valid choice.' in response.data


def test_item_already_in_vault_is_flagged(auth_client):
    delete_test_rows()
    add_test_wishlist_item('Pytest Owned Blush')
    run_sql("""INSERT INTO products (user_id, brand, product_name, category, opened_date,
                   pao_months, expiry_date)
               VALUES (1, %s, 'Pytest Owned Blush', 'Cheeks', CURRENT_DATE, 12,
                   CURRENT_DATE + 365)""", (TEST_BRAND,))
    response = auth_client.get('/wishlist')
    assert b'Already in vault' in response.data
    delete_test_rows()


# ---------- POST /wishlist/<id>/delete ----------
def test_delete_wishlist_item(auth_client):
    delete_test_rows()
    wishlist_id = add_test_wishlist_item()
    response = auth_client.post(f'/wishlist/{wishlist_id}/delete', follow_redirects=True)
    assert b'was removed from your wishlist' in response.data
    assert not run_sql('SELECT 1 FROM wishlist_items WHERE wishlist_id = %s',
                       (wishlist_id,), fetch=True)


def test_delete_other_users_item_returns_404(auth_client):
    assert auth_client.post(f'/wishlist/{OTHER_USERS_ITEM}/delete').status_code == 404
    # and the item is still there
    assert run_sql('SELECT 1 FROM wishlist_items WHERE wishlist_id = %s',
                   (OTHER_USERS_ITEM,), fetch=True)


def test_delete_with_get_is_not_allowed(auth_client):
    assert auth_client.get('/wishlist/1/delete').status_code == 405


# ---------- I Bought It: GET and POST /products/add?wishlist_id=<id> ----------
def test_bought_it_fills_in_add_product_form(auth_client):
    delete_test_rows()
    wishlist_id = add_test_wishlist_item()
    response = auth_client.get(f'/products/add?wishlist_id={wishlist_id}')
    assert b'From your wishlist' in response.data
    assert b'Pytest Blush' in response.data
    delete_test_rows()


def test_bought_it_moves_item_into_vault(auth_client):
    delete_test_rows()
    wishlist_id = add_test_wishlist_item()
    response = auth_client.post(f'/products/add?wishlist_id={wishlist_id}', data={
        'brand': TEST_BRAND, 'product_name': 'Pytest Blush', 'shade': 'Pink',
        'category': 'Cheeks', 'opened_date': date.today().isoformat(),
        'pao_months': 12, 'pan_progress': 0}, follow_redirects=True)
    assert b'was added to your vault' in response.data
    # now in the products table and gone from the wishlist
    assert run_sql('SELECT 1 FROM products WHERE brand = %s', (TEST_BRAND,), fetch=True)
    assert not run_sql('SELECT 1 FROM wishlist_items WHERE wishlist_id = %s',
                       (wishlist_id,), fetch=True)
    delete_test_rows()
