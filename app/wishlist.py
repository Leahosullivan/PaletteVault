"""Wishlist: products a user wants to buy (Feature 4)."""
from app.db import get_db, query_all, query_one


def get_wishlist(user_id):
    """The user's wishlist, newest first. already_owned is True when the same
    brand and product name is already in their vault (helps avoid duplicate buys)."""
    return query_all("""
        SELECT w.wishlist_id, w.brand, w.product_name, w.shade, w.category, w.added_date,
               EXISTS (
                   SELECT 1 FROM products p
                   WHERE p.user_id = w.user_id
                     AND LOWER(p.brand) = LOWER(w.brand)
                     AND LOWER(p.product_name) = LOWER(w.product_name)
               ) AS already_owned
        FROM wishlist_items w
        WHERE w.user_id = %s
        ORDER BY w.added_date DESC, w.wishlist_id DESC
    """, (user_id,))


def get_wishlist_item(wishlist_id, user_id):
    """Return one wishlist item, only if it belongs to this user."""
    return query_one("""
        SELECT wishlist_id, brand, product_name, shade, category, added_date
        FROM wishlist_items
        WHERE wishlist_id = %s AND user_id = %s
    """, (wishlist_id, user_id))


def add_wishlist_item(user_id, data):
    """Save a new wishlist item. Returns the new ID."""
    conn = get_db()
    with conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO wishlist_items (user_id, brand, product_name, shade, category)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING wishlist_id
            """, (user_id, data['brand'], data['product_name'], data['shade'] or None,
                  data['category']))
            return cur.fetchone()[0]


def delete_wishlist_item(wishlist_id, user_id):
    """Remove a wishlist item. Returns True if a row was deleted."""
    conn = get_db()
    with conn:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM wishlist_items
                WHERE wishlist_id = %s AND user_id = %s
            """, (wishlist_id, user_id))
            return cur.rowcount == 1
