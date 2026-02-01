# 🎰 LuckyBet Casino - Complete Full-Stack Platform

**Real-money casino platform with Telegram Bot, Web App, and Admin Panel**

## 📋 Project Overview

LuckyBet Casino is a complete casino platform featuring:
- ✅ Telegram Bot (Python/Aiogram 3.x)
- ✅ FastAPI Backend with WebSocket support
- ✅ React TypeScript Frontend (Web App)
- ✅ PostgreSQL Database
- ✅ Redis Cache
- ✅ 3 Casino Games (Aviator, Apple Fortune, Mines)
- ✅ Real Payment System (Mock for MVP)
- ✅ Admin Panel with Win Manipulation
- ✅ Promo Code System
- ✅ Blacklist Management
- ✅ VIP System

---

## 🏗️ Architecture

```
lucky-bet-casino/
├── backend/
│   ├── api/                    # FastAPI application
│   │   ├── main.py            # Main FastAPI app
│   │   └── routes/            # API routes
│   │       ├── games.py       # Game endpoints
│   │       ├── payments.py    # Payment endpoints
│   │       ├── admin.py       # Admin panel
│   │       └── promo.py       # Promo codes
│   ├── bot/                   # Telegram bot
│   │   └── main.py           # Bot application
│   ├── database/              # Database models
│   │   ├── models.py         # SQLAlchemy models
│   │   └── connection.py     # DB connection
│   ├── games/                 # Game engines
│   │   ├── aviator.py        # Aviator game logic
│   │   ├── apple_fortune.py  # Apple Fortune
│   │   └── mines.py          # Mines game
│   └── requirements.txt       # Python dependencies
├── frontend/
│   └── web-app/              # React application
│       ├── src/
│       │   ├── pages/        # React pages
│       │   └── App.tsx       # Main app
│       └── package.json
├── docker-compose.yml         # Docker setup
└── .env                      # Environment variables
```

---

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Telegram Bot Token (from @BotFather)
- Telegram Channel (for promo system)

### 1️⃣ Clone & Setup

```bash
# Navigate to project directory
cd lucky-bet-casino

# Copy environment file
cp .env.example .env

# Edit .env with your credentials
nano .env
```

### 2️⃣ Configure Environment

Edit `.env` file:

```env
# TELEGRAM
TELEGRAM_BOT_TOKEN=8542092129:AAEKY8rBCv1hbQZ__ETwxgDhFX8Iws0RP7Y
TELEGRAM_CHANNEL_ID=-1003676045511

# ADMIN
ADMIN_TELEGRAM_IDS=6365371142

# DATABASE
DATABASE_URL=postgresql://casino_user:StrongPassword123!@postgres:5432/casino_db

# URLS
FRONTEND_URL=https://your-domain.com
BACKEND_URL=https://api.your-domain.com
```

### 3️⃣ Start Services

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### 4️⃣ Access Services

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Telegram Bot**: @LuckyBet_Casino_Bot

---

## 🎮 Features

### 1. Telegram Bot

**Commands:**
```
/start       - Launch bot & get web app
/balance     - Check balance
/deposit     - Add funds
/withdraw    - Withdraw winnings
/promo       - Enter promo code
/stats       - Game statistics
/profile     - User profile
/support     - Customer support
/admin       - Admin panel (admins only)
```

**Features:**
- JWT token generation for Web App
- Real-time notifications
- Inline keyboard navigation
- Admin panel access control

### 2. Casino Games

#### ✈️ Aviator
- Real-time multiplier game
- Provably fair algorithm
- Auto cashout feature
- Live crash point display
- WebSocket updates

**How to Play:**
1. Place bet before plane takes off
2. Watch multiplier increase
3. Cash out before crash
4. Higher multiplier = higher risk!

#### 🍎 Apple Fortune
- 5x5 slot grid game
- Multipliers: x2, x5, x10
- Bombs (x0) for challenge
- Instant results
- Provably fair

#### 💣 Mines
- Strategic bomb game
- 5x5 grid with 3-5 mines
- Progressive multipliers
- Cash out anytime
- High risk/reward

### 3. Payment System

**Deposit Methods:**
- Click (Uzcard/Humo) - 0% fee
- Payme - 1.2% fee
- Apelsin - 1.5% fee
- USDT (TRC20) - 0% fee
- Bank Cards - 2% fee

**Withdrawal:**
- Minimum: 50,000 UZS
- Fee: 1.5%
- Daily limit: 3 requests
- Processing: 1-24 hours

**Mock Payment System:**
For testing/MVP, mock endpoints available:
```bash
# Complete deposit
POST /api/payments/deposit/mock/complete/{transaction_id}

# Approve withdrawal
POST /api/payments/withdraw/mock/approve/{transaction_id}
```

### 4. Admin Panel

Access via `/admin` command (requires admin Telegram ID)

**Features:**

#### 📊 Dashboard
- Active users (24h)
- Today's revenue
- Pending withdrawals
- Popular games
- Real-time metrics

#### 🎯 Win Manipulation
```json
{
  "user_id": 123,
  "game_type": "aviator",
  "win_percentage": 75,
  "duration_hours": 6
}
```
- Set win/loss percentage per user
- Game-specific targeting
- Time-based expiration
- Full audit trail

#### 🚫 Blacklist Management
- Block users by ID
- Reason tracking
- Freeze balance
- Cancel pending withdrawals
- Export to CSV

#### 🎁 Promo Code System
```json
{
  "code": "WELCOME100",
  "bonus_type": "percent",
  "bonus_amount": 100,
  "min_deposit": 10000,
  "requires_subscription": true
}
```
- Percentage or fixed bonuses
- Usage limits
- Mandatory channel subscription
- Expiration dates

#### 👥 User Management
- Search users
- View detailed stats
- Manual balance adjustment
- Transaction history
- Game history

### 5. VIP System

**Tiers:**

**Bronze (Default)**
- 1% cashback
- Basic support

**Silver (100,000 UZS wagered)**
- 2% cashback
- 2,000 UZS daily bonus
- Priority support

**Gold (1,000,000 UZS wagered)**
- 3% cashback
- 5,000 UZS daily bonus
- Personal manager
- Exclusive tournaments

**Diamond (10,000,000 UZS wagered)**
- 5% cashback
- 10,000 UZS daily bonus
- 24/7 personal support
- Custom bonuses
- Withdrawal priority

---

## 🔧 Development

### Local Development (Without Docker)

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python -c "from database.connection import init_db; init_db()"

# Start API
uvicorn api.main:app --reload --port 8000

# Start bot (in another terminal)
python -m bot.main
```

#### Frontend

```bash
cd frontend/web-app

# Install dependencies
npm install

# Start development server
npm start
```

### Database Management

```bash
# Access PostgreSQL
docker exec -it casino_postgres psql -U casino_user -d casino_db

# View tables
\dt

# Query users
SELECT * FROM users LIMIT 10;

# Reset database
docker-compose down -v
docker-compose up -d
```

### Testing

```bash
# Backend tests
cd backend
pytest

# API testing
curl http://localhost:8000/api/health

# Test deposit
curl -X POST http://localhost:8000/api/payments/deposit/initiate \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount": 10000, "payment_method": "click"}'
```

---

## 📱 Telegram Bot Setup

### 1. Create Bot

1. Open Telegram and search for `@BotFather`
2. Send `/newbot`
3. Follow instructions
4. Copy bot token

### 2. Configure Web App

1. Send `/setmenubutton` to @BotFather
2. Select your bot
3. Enter Web App URL: `https://your-domain.com`

### 3. Create Channel

1. Create new Telegram channel
2. Add bot as administrator
3. Get channel ID (use @userinfobot)
4. Add to `.env` as `TELEGRAM_CHANNEL_ID`

---

## 🌐 Production Deployment

### 1. Domain Setup

Point domains to your server:
- `app.yourdomain.com` → Frontend
- `api.yourdomain.com` → Backend

### 2. SSL Certificates

```bash
# Install certbot
sudo apt install certbot

# Get certificates
sudo certbot certonly --standalone -d app.yourdomain.com
sudo certbot certonly --standalone -d api.yourdomain.com
```

### 3. Nginx Configuration

```nginx
# /etc/nginx/sites-available/luckybet
server {
    listen 80;
    server_name app.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl;
    server_name app.yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/app.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/app.yourdomain.com/privkey.pem;
    
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 4. Production Environment

```env
DEBUG=False
ALLOWED_HOSTS=api.yourdomain.com
CORS_ORIGINS=https://app.yourdomain.com
FRONTEND_URL=https://app.yourdomain.com
BACKEND_URL=https://api.yourdomain.com
```

### 5. Database Backup

```bash
# Backup
docker exec casino_postgres pg_dump -U casino_user casino_db > backup.sql

# Restore
docker exec -i casino_postgres psql -U casino_user casino_db < backup.sql
```

---

## 🔐 Security

### Best Practices

1. **Environment Variables**
   - Never commit `.env` to git
   - Use strong passwords
   - Rotate JWT secrets regularly

2. **Database**
   - Use SSL connections
   - Regular backups
   - Encryption at rest

3. **API**
   - Rate limiting enabled
   - CORS properly configured
   - Input validation

4. **Admin Access**
   - Whitelist admin IDs
   - Audit all actions
   - 2FA recommended

---

## 📊 API Documentation

Full API docs available at: `http://localhost:8000/docs`

### Key Endpoints

```
Authentication:
POST   /api/auth/verify

Games:
POST   /api/games/aviator/bet
POST   /api/games/aviator/cashout
POST   /api/games/apple-fortune/play
POST   /api/games/mines/start
POST   /api/games/mines/reveal
POST   /api/games/mines/cashout

Payments:
POST   /api/payments/deposit/initiate
POST   /api/payments/withdraw/request
GET    /api/payments/transactions

Admin:
GET    /api/admin/dashboard
POST   /api/admin/manipulation/create
POST   /api/admin/blacklist/add
GET    /api/admin/statistics

Promo:
POST   /api/promo/activate
GET    /api/promo/check/{code}
```

---

## 🐛 Troubleshooting

### Bot Not Responding
```bash
# Check bot logs
docker-compose logs bot

# Restart bot
docker-compose restart bot
```

### Database Connection Error
```bash
# Check PostgreSQL
docker-compose logs postgres

# Verify credentials in .env
```

### Frontend Not Loading
```bash
# Check frontend logs
docker-compose logs frontend

# Rebuild
docker-compose build frontend
docker-compose up -d frontend
```

### Payment Issues
```bash
# For testing, use mock endpoints
POST /api/payments/deposit/mock/complete/{transaction_id}
```

---

## 📝 License

This project is for educational purposes. Please ensure compliance with local gambling laws and regulations before deployment.

---

## 🤝 Support

For issues or questions:
- Create an issue on GitHub
- Contact: support@luckybet.uz
- Telegram: @LuckyBet_Support

---

## 🎯 Roadmap

**Phase 1 (Current - MVP)**
- ✅ Core games (Aviator, Apple Fortune, Mines)
- ✅ Mock payment system
- ✅ Basic admin panel
- ✅ Telegram bot integration

**Phase 2 (Next)**
- Real payment gateway integration (Click, Payme)
- More casino games (Roulette, Blackjack)
- Mobile app (React Native)
- Advanced analytics

**Phase 3 (Future)**
- Live dealer games
- Sports betting
- Multi-language support
- Advanced fraud detection

---

## ⚠️ Important Notes

1. **Legal Compliance**: Ensure you have proper gambling licenses
2. **Age Verification**: Implement 18+ verification
3. **Responsible Gambling**: Add limits and self-exclusion
4. **KYC/AML**: Required for real money operations
5. **Terms of Service**: Add comprehensive T&C

---

**Built with ❤️ by LuckyBet Team**

🎰 Good luck and play responsibly!
