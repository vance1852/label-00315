#!/bin/bash
set -e

# Wait for database to be ready
echo "Waiting for database..."
while ! python -c "import MySQLdb; MySQLdb.connect(host='${DB_HOST:-db}', user='${DB_USER:-root}', passwd='${DB_PASSWORD:-root123}', db='${DB_NAME:-weather_service}')" 2>/dev/null; do
    sleep 1
done
echo "Database is ready!"

# Run migrations
echo "Running migrations..."
python manage.py migrate --noinput

# Create superuser if not exists
echo "Creating superuser..."
python manage.py shell << EOF
from apps.users.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin123', email='admin@example.com')
    print('Superuser created: admin / admin123')
else:
    print('Superuser already exists')
EOF

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

# Start server
echo "Starting server..."
exec "$@"
