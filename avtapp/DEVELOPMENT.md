# SMSAuto Backend - Local Development Setup

## Quick Start

Phiên bản này đã được cấu hình để chạy cục bộ với SQLite, không cần MySQL/Redis/VPN.

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run Migrations

```bash
python manage.py migrate
```

### 3. Create Superuser (Admin)

```bash
python manage.py createsuperuser
```

### 4. Run Development Server

```bash
python manage.py runserver
```

Server sẽ chạy tại: `http://localhost:8000`

### 5. Access Admin Dashboard

- URL: `http://localhost:8000/admin/`
- Username/Password: (tài khoản superuser bạn vừa tạo)

---

## Thay Đổi So Với Production

✅ **Database**: MySQL → SQLite (db.sqlite3)  
✅ **Cache**: Redis → Local Memory  
✅ **Security**: CSRF/Permissions bị tắt  
✅ **Debug**: ON (để thấy lỗi chi tiết)  
✅ **CORS**: Cho phép tất cả origins  
✅ **Authentication**: Tắt JWT/OAuth decorators  

---

## Available Endpoints

- `GET /` → Redirect to admin
- `GET /admin/` → Django admin panel
- `GET /api/v1/...` → API endpoints (tất cả có thể truy cập)

---

## Notes

- File `.env` đã được cập nhật cho local dev
- Không cần VPN hay các kết nối ngoài
- Dữ liệu được lưu trong `db.sqlite3`
- Xóa `db.sqlite3` để reset database

---

## Troubleshooting

**Lỗi "No such table"**:
```bash
python manage.py migrate
```

**Quên password admin**:
```bash
python manage.py changepassword <username>
```

**Clear cache**:
```bash
python manage.py clear_cache
```

Chúc bạn phát triển tốt! 🚀
