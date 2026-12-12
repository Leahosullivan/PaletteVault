# PaletteVault

PaletteVault is a makeup collection manager. It helps you keep track of what is in your
makeup bag, warns you when products pass their **PAO (Period After Opening)** date and
records **pan progress** so you can see how much of each product you have used.

Built with Flask and PostgreSQL using a DevOps approach: GitHub Actions CI, Docker, and
deployment to Render.

**Author:** Leah O Sullivan (R00247730), INFO8021 DevOps Strategy and Automation, MTU

---

## Branches

Each feature was built on its own side branch, tested, then merged into `main` with
`git merge --no-ff` so the merge history is kept.

| Branch | What it contains | Merged into `main` |
|--------|------------------|--------------------|
| `main` | Basic website (Home and About Us pages), database scripts and seed data, plus every merged feature | - |
| `feature/add-product` | **Feature 1:** vault read from the database, barcode lookup, Add Product form, PAO expiry warnings (Fresh / Days Left / Expired) | Yes |
| `feature/usage-log` | **Feature 2:** Usage Log page, log new pan progress for a product and view its dated history | Yes |
| `feature/auth` | **Feature 3:** Register, Sign In and Logout with Flask-Login; passwords stored as hashes; vault pages need a signed-in user | Yes |
| `feature/wishlist` | **Feature 4:** Wishlist - add and remove items, "Already in vault" warning, "I Bought It" moves an item into the vault | Yes |

## Database

PostgreSQL 18 database called `palettevault` with four tables:

| Table | Purpose |
|-------|---------|
| `users` | Registered users (passwords stored as hashes) |
| `products` | Makeup in a user's vault, with opened date, PAO months, expiry date, pan progress and status |
| `usage_logs` | Dated pan-progress history for each product |
| `wishlist_items` | Products a user would like to buy |

Relationships: a user owns many products and many wishlist items; a product has many usage logs.
The full schema is in `database/create_tables.sql` and the seed data is in `data/`.

## Getting started (Windows)

1. Install [PostgreSQL 18](https://www.postgresql.org/download/) and make sure the server is running.
   The scripts use `postgres` / `postgres` on `localhost:5432` by default. If your password is
   different, set it first:

   ```cmd
   set DB_PASSWORD=your_password
   ```

2. Create a virtual environment and install the packages:

   ```cmd
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Create the database and tables, then load the data:

   ```cmd
   python initialise_db.py
   python populate_db.py
   ```

4. Run the app:

   ```cmd
   flask --app palettevault run
   ```

   Open http://127.0.0.1:5000 and sign in with the demo account
   **leah_osullivan / PaletteVault1!** (or register a new account).

## Pages

| URL | Page | Sign in needed | Feature |
|-----|------|----------------|---------|
| `/about` | About Us (basic page) | No | Basic website |
| `/`, `/index` | Home - vault dashboard and barcode scanner | Yes | 1 |
| `/products/add` | Add Product (`?barcode=` lookup, `?wishlist_id=` from the wishlist) | Yes | 1, 4 |
| `/usage` | Usage Log - choose a product | Yes | 2 |
| `/usage/<id>` | Log usage and view history | Yes | 2 |
| `/login`, `/logout`, `/register` | Sign In, Logout and Register | No | 3 |
| `/wishlist` | Wishlist - view and add items | Yes | 4 |
| `/wishlist/<id>/delete` | Remove a wishlist item (POST only) | Yes | 4 |

## Project structure

```
PaletteVault/
├── .github/workflows/main.yml   # CI: flake8, create + populate DB, pytest, Docker build
├── app/
│   ├── __init__.py              # creates the Flask app and loads config
│   ├── routes.py                # page routes
│   ├── forms.py                 # Flask-WTF forms
│   ├── pao.py                   # PAO expiry date and status calculations
│   ├── db.py                    # database connection helpers (one connection per request)
│   ├── products.py              # Feature 1: product queries
│   ├── usage.py                 # Feature 2: usage log queries
│   ├── auth.py                  # Feature 3: User class, register and login queries
│   ├── wishlist.py              # Feature 4: wishlist queries
│   ├── static/css/style.css
│   ├── static/js/main.js
│   └── templates/
├── data/                        # seed data CSV files
├── database/create_tables.sql   # tables, keys, relationships and constraints
├── tests/                       # pytest tests
├── initialise_db.py             # creates the database and tables
├── populate_db.py               # loads the CSV data into the tables
├── config.py                    # settings (read from environment variables)
├── palettevault.py              # entry point
├── Dockerfile                   # production image (gunicorn, non-root user, health check)
├── docker-compose.yml           # production image + PostgreSQL together
├── requirements.txt
└── tech_spec.yaml
```

## Tests and linting

Most tests use the database, so run `initialise_db.py` and `populate_db.py` first.
There are 49 tests: one or more for every route method of each feature, plus the PAO maths.

```cmd
pytest -v
flake8 .
```

GitHub Actions runs the same steps on every push, using a PostgreSQL service container.
If the tests pass, a second job builds the Docker image, starts it and checks it responds.

## Docker (production)

The image runs the app with gunicorn as a non-root user. Easiest way to run it with a database:

```cmd
docker compose up --build
```

Then open http://localhost:5000. To run only the image against your own PostgreSQL server:

```cmd
docker build -t palettevault .
docker run -p 5000:5000 -e SECRET_KEY=your-secret -e DATABASE_URL=postgresql://postgres:postgres@host.docker.internal:5432/palettevault palettevault
```

## Future improvements

- Camera barcode scanning and lookup from an external product database
- Email password reset
- Deployment to Render from the pipeline
