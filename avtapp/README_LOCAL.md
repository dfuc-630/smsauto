# SMSAuto Backend - Django REST API

A Django-based SMS automation platform with local development support.

## 🌟 Status
✅ **LOCAL DEVELOPMENT MODE** - Ready to run on any machine!

## 🚀 Quick Start (5 minutes)

### Windows
```bash
setup.bat
```

### Linux/Mac
```bash
chmod +x setup.sh
./setup.sh
```

Then:
```bash
python manage.py runserver
```

Visit: http://localhost:8000/admin/

**See [QUICK_START.md](QUICK_START.md) for detailed guide**

## 📋 What You Get

- ✅ SQLite database (no MySQL needed)
- ✅ Local memory cache (no Redis needed)
- ✅ No VPN required
- ✅ All APIs accessible
- ✅ Admin dashboard ready
- ✅ Development-friendly

## 📚 Documentation

- [QUICK_START.md](QUICK_START.md) - Get started in 5 minutes
- [DEVELOPMENT.md](DEVELOPMENT.md) - Detailed development guide
- [LOCAL_DEV_CONVERSION.md](LOCAL_DEV_CONVERSION.md) - What changed from production

## 🛠️ Tech Stack

- **Framework**: Django 4.2.7
- **API**: Django REST Framework 3.14.0
- **Database**: SQLite (development)
- **Cache**: Local Memory
- **Auth**: JWT (djangorestframework-simplejwt)
- **CORS**: django-cors-headers

## 📁 Project Structure

```
avtapp/
├── avtapp/          # Main project settings
├── avtutils/        # Shared utilities
├── users/           # User management
├── campaign/        # Campaign management
├── sms/             # SMS handling
├── inbox/           # Inbox management
├── contact/         # Contact management
└── ...              # Other apps
```

## 🔑 Key Features

1. **User Management** - Create, update user profiles
2. **Campaign Management** - Create and manage SMS campaigns
3. **SMS Sending** - Send SMS via different carriers
4. **Inbox** - Manage incoming/outgoing messages
5. **Contact Management** - Manage contact lists
6. **Admin Dashboard** - Django admin interface

## 📊 Database

Uses SQLite for local development:
- File: `db.sqlite3`
- Automatic backup on each run
- Reset by deleting the file and running migrations

## 🔐 Security (Development Mode)

- CSRF protection: OFF
- Authentication decorators: OFF
- Permission checks: OFF
- All endpoints accessible

⚠️ **NOT for production use!**

## 🧪 Testing

```bash
# Run Django shell
python manage.py shell

# Create test data
python manage.py shell < test_data.py

# Run tests
python manage.py test
```

## 🐛 Troubleshooting

**"No module named django"**
```bash
pip install -r requirements.txt
```

**"No such table"**
```bash
python manage.py migrate
```

**Port already in use**
```bash
python manage.py runserver 8001
```

## 📖 API Examples

### List Users
```bash
curl http://localhost:8000/api/v1/users/
```

### List Campaigns
```bash
curl http://localhost:8000/api/v1/campaign/
```

### Create Campaign
```bash
curl -X POST http://localhost:8000/api/v1/campaign/ \
  -H "Content-Type: application/json" \
  -d '{"name":"Test","description":"Test campaign"}'
```

## 🎯 Next Steps

1. **Setup**: Run `setup.bat` or `setup.sh`
2. **Verify**: Run `python check_setup.py`
3. **Explore**: Visit http://localhost:8000/admin/
4. **Develop**: Start coding!

## 📝 Configuration

Main settings in `avtapp/settings.py`:
- `DEBUG = True`
- `ALLOWED_HOSTS = ['*']`
- `DATABASES['default']['ENGINE'] = 'django.db.backends.sqlite3'`
- `CACHES['default']['BACKEND'] = 'django.core.cache.backends.locmem.LocMemCache'`

See `.env` for environment variables.

## 🤝 Contributing

1. Create a new branch for features
2. Follow Django best practices
3. Test your changes
4. Submit pull request

## 📄 License

[Your License Here]

## 👥 Support

For issues or questions:
- Check documentation files
- Review settings.py for configuration
- See troubleshooting section

---

**Last Updated**: December 17, 2025  
**Version**: 1.0 (Local Development)  
**Status**: ✅ Ready for Development
