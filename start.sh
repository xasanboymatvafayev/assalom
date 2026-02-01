#!/bin/bash

echo "🎰 LuckyBet Casino - Quick Start"
echo "================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose not found. Please install Docker Compose first."
    exit 1
fi

echo "✅ Docker and Docker Compose found"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found!"
    echo "Creating .env from template..."
    cat > .env << 'ENVFILE'
# TELEGRAM BOT
TELEGRAM_BOT_TOKEN=8542092129:AAEKY8rBCv1hbQZ__ETwxgDhFX8Iws0RP7Y
TELEGRAM_CHANNEL_ID=-1003676045511
TELEGRAM_WEBHOOK_URL=https://yourdomain.com/webhook

# ADMIN ACCESS
ADMIN_TELEGRAM_IDS=6365371142

# DATABASE
DATABASE_URL=postgresql://casino_user:StrongPassword123!@postgres:5432/casino_db
REDIS_URL=redis://redis:6379/0

# SECURITY
SECRET_KEY=your-super-secret-django-key-change-this-in-production
JWT_SECRET=your-jwt-secret-key-change-this-too
JWT_EXPIRY_DAYS=7
ENCRYPTION_KEY=32-byte-encryption-key-change-this

# URLS
FRONTEND_URL=http://localhost:3000
BACKEND_URL=http://localhost:8000
ADMIN_URL=http://localhost:8000/api/admin

# PAYMENT GATEWAYS (MOCK)
CLICK_MERCHANT_ID=mock_merchant
CLICK_SERVICE_ID=mock_service
CLICK_SECRET_KEY=mock_secret
PAYME_MERCHANT_ID=mock_payme
PAYME_SECRET=mock_payme_secret

# APP SETTINGS
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ORIGINS=http://localhost:3000

# GAME SETTINGS
MIN_BET_AMOUNT=1000
MAX_BET_AMOUNT=1000000
MIN_WITHDRAWAL=50000
MAX_DAILY_WITHDRAWALS=3
WITHDRAWAL_FEE_PERCENT=1.5
ENVFILE
    echo "✅ .env file created!"
    echo "⚠️  Please edit .env with your actual credentials before starting"
    echo ""
fi

echo "🚀 Starting LuckyBet Casino..."
echo ""

# Build and start services
docker-compose up -d --build

echo ""
echo "⏳ Waiting for services to start..."
sleep 10

echo ""
echo "✅ LuckyBet Casino is running!"
echo ""
echo "📱 Services:"
echo "   Frontend:  http://localhost:3000"
echo "   Backend:   http://localhost:8000"
echo "   API Docs:  http://localhost:8000/docs"
echo ""
echo "🔧 Useful commands:"
echo "   View logs:     docker-compose logs -f"
echo "   Stop:          docker-compose down"
echo "   Restart:       docker-compose restart"
echo ""
echo "🎰 Happy gaming!"
