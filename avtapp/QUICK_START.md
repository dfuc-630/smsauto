# 🚀 Quick Start - 5 Phút Để Chạy Local

## Step 1: Install Python (Nếu chưa có)
Download từ: https://www.python.org/downloads/
Chọn version 3.8 hoặc cao hơn

## Step 2: Navigate to Project
```bash
cd SMSAuto_DjangoBE\avtapp
```

## Step 3: Run Setup Script

### Windows:
```bash
setup.bat
```

### Linux/Mac:
```bash
chmod +x setup.sh
./setup.sh
```

Nó sẽ tự động:
- ✅ Tạo virtual environment
- ✅ Install dependencies
- ✅ Run migrations
- ✅ Create superuser account

## Step 4: Start Server
```bash
python manage.py runserver
```

## Step 5: Access Admin
Open browser: http://localhost:8000/admin/
Login với admin account bạn vừa tạo

---

## 🎯 Bây giờ bạn có thể:
- ✅ Test API endpoints (/api/v1/...)
- ✅ Manage data qua Admin interface
- ✅ Develop features locally
- ✅ No VPN needed!
- ✅ No MySQL server needed!

---

## 📝 Common Commands

```bash
# Run development server
python manage.py runserver

# Run on specific port
python manage.py runserver 0.0.0.0:8000

# Create new superuser
python manage.py createsuperuser

# Check database
python manage.py dbshell

# Create new app
python manage.py startapp myapp

# Run migrations
python manage.py migrate

# Create migrations
python manage.py makemigrations

# Reset database (delete db.sqlite3 first)
python manage.py migrate
```

---

## 🔍 Verify Setup
```bash
python check_setup.py
```
Should show:
```
DEBUG: True
DATABASE: sqlite3
CACHE: LocMemCache
Status: Connected ✓
```

---

**Need help?** See `DEVELOPMENT.md` for detailed guide
