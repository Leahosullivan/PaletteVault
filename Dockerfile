# ---------------------------------------------------------------------
# PaletteVault - production image
# Runs the Flask app with gunicorn (not the Flask development server)
# as a non-root user. The database is a separate PostgreSQL server:
# pass its address in DATABASE_URL and a real SECRET_KEY at run time.
# ---------------------------------------------------------------------
FROM python:3.14-slim

# do not write .pyc files and send logs straight to the console
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# install the packages first so Docker can cache this layer between builds
COPY requirements.txt .
RUN pip install -r requirements.txt

# copy the application code (.dockerignore leaves out .venv, .git and tests)
COPY . .

# run as a normal user instead of root (safer in production)
RUN useradd --create-home --shell /usr/sbin/nologin palette \
    && chown -R palette:palette /app
USER palette

# Render sets $PORT; default to 5000 when running locally
ENV PORT=5000
EXPOSE 5000

# Docker marks the container unhealthy if the About page stops responding
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['PORT'] + '/about')"

# gunicorn: 3 worker processes, logs to the console
CMD gunicorn --bind 0.0.0.0:$PORT --workers 3 --access-logfile - palettevault:app
