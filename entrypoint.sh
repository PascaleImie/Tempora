#!/bin/sh
set -e

python manage.py migrate --noinput
exec gunicorn tempora_project.wsgi:application \
     --bind 0.0.0.0:8000 \
     --workers 4 \
     --timeout 120
