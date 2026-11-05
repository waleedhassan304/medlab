#!/bin/sh
set -e

echo "==> Waiting for PostgreSQL at $POSTGRES_HOST:$POSTGRES_PORT..."
while ! nc -z $POSTGRES_HOST $POSTGRES_PORT; do
  sleep 0.5
done
echo "==> PostgreSQL is ready!"

echo "==> Waiting for Redis at $REDIS_HOST:$REDIS_PORT..."
while ! nc -z $REDIS_HOST $REDIS_PORT; do
  sleep 0.5
done
echo "==> Redis is ready!"

# Apply migrations and seed data on web container
if [ "$RUN_MIGRATIONS" = "true" ]; then
    echo "==> Checking and creating any missing migrations..."
    python manage.py makemigrations accounts branches catalog clinical finance shifts compliance --noinput || true
    
    echo "==> Applying database schema migrations..."
    python manage.py migrate --noinput
    
    if [ "$RUN_SEED_DATA" = "true" ]; then
        echo "==> Populating database with enterprise seed data..."
        python manage.py seed_data || true
    fi
fi

exec "$@"
