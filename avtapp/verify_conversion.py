#!/usr/bin/env python
"""
Verification script for local dev conversion
"""
import os
import sys
import re

workspace = os.path.dirname(os.path.abspath(__file__))

print("\n" + "="*60)
print("SMSAuto Backend - Local Dev Conversion Verification")
print("="*60)

passed = 0
failed = 0

# Check 1: Settings.py configuration
print("\n[1] Checking settings.py...")
try:
    with open(os.path.join(workspace, 'avtapp/settings.py'), 'r', encoding='utf-8') as f:
        settings = f.read()
        checks = {
            'DEBUG = True': 'DEBUG = True' in settings,
            'SQLite database': "'django.db.backends.sqlite3'" in settings,
            'LocMemCache': "'django.core.cache.backends.locmem.LocMemCache'" in settings,
            'CORS allowed': 'CORS_ALLOW_ALL_ORIGINS = True' in settings,
        }
        for check, result in checks.items():
            status = "[PASS]" if result else "[FAIL]"
            print(f"  {status} {check}")
            if result:
                passed += 1
            else:
                failed += 1
except Exception as e:
    print(f"  [ERROR] {str(e)}")
    failed += 1

# Check 2: URLs.py 
print("\n[2] Checking urls.py...")
try:
    with open(os.path.join(workspace, 'avtapp/urls.py'), 'r', encoding='utf-8') as f:
        urls = f.read()
        if 'login_required' not in urls:
            print(f"  [PASS] login_required removed")
            passed += 1
        else:
            print(f"  [FAIL] login_required still present")
            failed += 1
except Exception as e:
    print(f"  [ERROR] {str(e)}")
    failed += 1

# Check 3: Requirements.txt
print("\n[3] Checking requirements.txt...")
try:
    with open(os.path.join(workspace, 'requirements.txt'), 'r', encoding='utf-8') as f:
        reqs = f.read()
        removed_items = ['mysql', 'gunicorn', 'redis', 'django-redis', 'mysqlclient']
        for item in removed_items:
            present = item.lower() in reqs.lower()
            status = "[FAIL]" if present else "[PASS]"
            print(f"  {status} {item} removed")
            if present:
                failed += 1
            else:
                passed += 1
except Exception as e:
    print(f"  [ERROR] {str(e)}")
    failed += 1

# Check 4: New documentation files
print("\n[4] Checking documentation...")
doc_files = [
    'QUICK_START.md',
    'DEVELOPMENT.md',
    'LOCAL_DEV_CONVERSION.md',
    'check_setup.py',
    'setup.bat',
    'setup.sh',
]
for df in doc_files:
    exists = os.path.exists(os.path.join(workspace, df))
    status = "[PASS]" if exists else "[FAIL]"
    print(f"  {status} {df}")
    if exists:
        passed += 1
    else:
        failed += 1

# Summary
print("\n" + "="*60)
print(f"PASSED: {passed} checks")
print(f"FAILED: {failed} checks")
print("="*60)

if failed == 0:
    print("\nStatus: ALL CHECKS PASSED!")
    print("\nNext steps:")
    print("  1. Run: setup.bat (Windows) or setup.sh (Linux/Mac)")
    print("  2. Visit: http://localhost:8000/admin/")
    print("  3. Start developing!")
    sys.exit(0)
else:
    print(f"\nStatus: {failed} check(s) failed. Please review.")
    sys.exit(1)
