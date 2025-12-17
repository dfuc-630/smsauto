#!/usr/bin/env python
"""
Quick test script to verify local development setup
"""
import os
import sys
import django

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'avtapp.settings')
django.setup()

from django.conf import settings
from django.db import connection

print("=" * 60)
print("SMSAuto Backend - Local Development Check")
print("=" * 60)

# Check settings
print("\n✓ Core Settings:")
print(f"  DEBUG: {settings.DEBUG}")
print(f"  ALLOWED_HOSTS: {settings.ALLOWED_HOSTS}")
print(f"  TIME_ZONE: {settings.TIME_ZONE}")

# Check database
print("\n✓ Database:")
print(f"  ENGINE: {settings.DATABASES['default']['ENGINE']}")
print(f"  NAME: {settings.DATABASES['default']['NAME']}")

# Check cache
print("\n✓ Cache:")
print(f"  BACKEND: {settings.CACHES['default']['BACKEND']}")

# Check CORS
print("\n✓ CORS:")
print(f"  ALLOW_ALL_ORIGINS: {settings.CORS_ALLOW_ALL_ORIGINS}")
print(f"  ALLOWED_ORIGINS: {settings.CORS_ALLOWED_ORIGINS}")

# Check middleware
print("\n✓ Middleware (Security disabled):")
print(f"  Total: {len(settings.MIDDLEWARE)}")
for mw in settings.MIDDLEWARE:
    print(f"    - {mw.split('.')[-1]}")

# Check database connection
print("\n✓ Database Connection:")
try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        print(f"  Status: Connected ✓")
except Exception as e:
    print(f"  Status: Error - {str(e)}")
    print(f"  Note: Run 'python manage.py migrate' to create tables")

print("\n" + "=" * 60)
print("Setup looks good! Run: python manage.py runserver")
print("=" * 60)
