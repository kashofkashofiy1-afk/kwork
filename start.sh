#!/bin/bash
# FreelanceHub — ZIP 3 (To'liq Startup)
# Ishga tushirish: bash start.sh

echo ""
echo "🚀 FreelanceHub — To'liq startup ishga tushirilmoqda..."
echo ""

# Virtual env
python -m venv .venv 2>/dev/null || true
source .venv/bin/activate 2>/dev/null || source .venv/Scripts/activate 2>/dev/null

# Dependencies
echo "📦 Kutubxonalar o'rnatilmoqda..."
pip install -r requirements.txt -q

# Migrations
echo "🗄️  Ma'lumotlar bazasi tayyorlanmoqda..."
python manage.py makemigrations main --noinput 2>/dev/null
python manage.py migrate --noinput

# Seed
echo "🌱 Demo ma'lumotlar yuklanmoqda..."
python manage.py seed_data

echo ""
echo "✅ Hammasi tayyor! Server ishga tushmoqda..."
echo ""
echo "   🌐 Sayt:         http://127.0.0.1:8000/"
echo "   ⚙️  Admin:       http://127.0.0.1:8000/panel/"
echo "   💼 Freelancer:   http://127.0.0.1:8000/freelancer/"
echo "   👤 Client:       http://127.0.0.1:8000/client/"
echo "   💬 Chat:         http://127.0.0.1:8000/chat/"
echo ""
echo "   Demo loginlar:"
echo "   Admin:      admin / admin123"
echo "   Freelancer: john_dev / pass123"
echo "   Client:     ali_client / pass123"
echo ""

python manage.py runserver
