#!/bin/bash
# SMSAuto Backend - Local Development Setup Script
# This script will prepare your environment for local development

echo "=========================================="
echo "SMSAuto Backend - Setup Script"
echo "=========================================="

# Check Python installation
echo ""
echo "Checking Python installation..."
python --version || (echo "ERROR: Python not found. Please install Python 3.8+" && exit 1)

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ -d "venv" ]; then
    echo "Virtual environment already exists"
else
    python -m venv venv
    echo "Virtual environment created"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
if [ -d "venv/Scripts" ]; then
    # Windows
    source venv/Scripts/activate
else
    # Linux/Mac
    source venv/bin/activate
fi

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Run migrations
echo ""
echo "Running migrations..."
python manage.py migrate

# Create superuser
echo ""
echo "Creating superuser..."
echo ""
echo "You will now be prompted to create an admin account."
python manage.py createsuperuser

# Run check
echo ""
echo "Verifying setup..."
python check_setup.py

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "To start the development server, run:"
echo "  python manage.py runserver"
echo ""
echo "Then visit: http://localhost:8000/admin/"
echo "==========================================="
