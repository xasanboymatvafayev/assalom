from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
import jwt
import os
import logging
from datetime import datetime, timedelta
import json

from database.connection import get_db, init_db
from database.models import User, Game, Transaction, GameType, TransactionType, TransactionStatus

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# App configuration
app = FastAPI(title="LuckyBet Casino API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()
JWT_SECRET = os.getenv("JWT_SECRET", "your-jwt-secret")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        logger.info(f"✅ User {user_id} connected via WebSocket")
    
    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            logger.info(f"❌ User {user_id} disconnected")
    
    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.active_connections:
            await self.active_connections[user_id].send_json(message)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections.values():
            await connection.send_json(message)

manager = ConnectionManager()


# Dependency: Verify JWT token
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Verify JWT token and return current user"""
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        telegram_id = payload.get("telegram_id")
        
        if not telegram_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )
        
        user = db.query(User).filter(User.telegram_id == telegram_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update last active
        user.last_active = datetime.utcnow()
        db.commit()
        
        return user
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    logger.info("🚀 Starting LuckyBet Casino API...")
    init_db()
    logger.info("✅ Database initialized")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "LuckyBet Casino API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


# ==================== AUTH ENDPOINTS ====================

@app.post("/api/auth/verify")
async def verify_token(
    current_user: User = Depends(get_current_user)
):
    """Verify JWT token and return user info"""
    return {
        "success": True,
        "user": {
            "id": current_user.id,
            "telegram_id": current_user.telegram_id,
            "username": current_user.username,
            "first_name": current_user.first_name,
            "balance": current_user.balance,
            "bonus_balance": current_user.bonus_balance,
            "vip_level": current_user.vip_level.value,
            "is_blacklisted": current_user.is_blacklisted
        }
    }


# ==================== USER ENDPOINTS ====================

@app.get("/api/user/profile")
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user profile with statistics"""
    total_games = db.query(Game).filter(Game.user_id == current_user.id).count()
    total_wins = db.query(Game).filter(
        Game.user_id == current_user.id,
        Game.is_win == True
    ).count()
    
    return {
        "success": True,
        "profile": {
            "id": current_user.id,
            "telegram_id": current_user.telegram_id,
            "username": current_user.username,
            "first_name": current_user.first_name,
            "balance": current_user.balance,
            "bonus_balance": current_user.bonus_balance,
            "total_deposited": current_user.total_deposited,
            "total_withdrawn": current_user.total_withdrawn,
            "total_wagered": current_user.total_wagered,
            "vip_level": current_user.vip_level.value,
            "vip_points": current_user.vip_points,
            "created_at": current_user.created_at.isoformat(),
            "stats": {
                "total_games": total_games,
                "total_wins": total_wins,
                "win_rate": (total_wins / total_games * 100) if total_games > 0 else 0
            }
        }
    }


@app.get("/api/user/balance")
async def get_balance(current_user: User = Depends(get_current_user)):
    """Get user balance"""
    return {
        "success": True,
        "balance": {
            "main": current_user.balance,
            "bonus": current_user.bonus_balance,
            "total": current_user.balance + current_user.bonus_balance,
            "vip_level": current_user.vip_level.value
        }
    }


@app.get("/api/user/transactions")
async def get_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 50
):
    """Get user transaction history"""
    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.id
    ).order_by(Transaction.created_at.desc()).limit(limit).all()
    
    return {
        "success": True,
        "transactions": [
            {
                "id": t.id,
                "type": t.type.value,
                "amount": t.amount,
                "status": t.status.value,
                "payment_method": t.payment_method,
                "created_at": t.created_at.isoformat(),
                "description": t.description
            }
            for t in transactions
        ]
    }


@app.get("/api/user/games")
async def get_game_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 50
):
    """Get user game history"""
    games = db.query(Game).filter(
        Game.user_id == current_user.id
    ).order_by(Game.created_at.desc()).limit(limit).all()
    
    return {
        "success": True,
        "games": [
            {
                "id": g.id,
                "game_type": g.game_type.value,
                "bet_amount": g.bet_amount,
                "win_amount": g.win_amount,
                "multiplier": g.multiplier,
                "is_win": g.is_win,
                "profit": g.profit,
                "created_at": g.created_at.isoformat()
            }
            for g in games
        ]
    }


# ==================== WEBSOCKET ====================

@app.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    """WebSocket connection for real-time updates"""
    try:
        # Verify token
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        telegram_id = payload.get("telegram_id")
        
        if not telegram_id:
            await websocket.close(code=4001)
            return
        
        # Connect user
        await manager.connect(websocket, telegram_id)
        
        # Send welcome message
        await manager.send_personal_message({
            "type": "connected",
            "message": "Connected to LuckyBet Casino",
            "timestamp": datetime.utcnow().isoformat()
        }, telegram_id)
        
        # Listen for messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            if message.get("type") == "ping":
                await manager.send_personal_message({
                    "type": "pong",
                    "timestamp": datetime.utcnow().isoformat()
                }, telegram_id)
            
    except WebSocketDisconnect:
        manager.disconnect(telegram_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(telegram_id)


# Import and include routers
from api.routes import games, payments, admin, promo

app.include_router(games.router, prefix="/api/games", tags=["games"])
app.include_router(payments.router, prefix="/api/payments", tags=["payments"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(promo.router, prefix="/api/promo", tags=["promo"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
