from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timedelta
import os
import logging

from database.connection import get_db
from database.models import (
    User, Game, Transaction, GameManipulation, Blacklist, 
    Advertisement, AdminAction, GameType, VIPLevel, TransactionStatus
)
from api.main import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()

# Admin IDs from environment
ADMIN_IDS = [int(id.strip()) for id in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",") if id.strip()]


# ==================== ADMIN VERIFICATION ====================

def verify_admin(current_user: User):
    """Verify if user is admin"""
    if int(current_user.telegram_id) not in ADMIN_IDS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )


# ==================== PYDANTIC MODELS ====================

class ManipulationRequest(BaseModel):
    user_id: int = Field(description="Target user ID")
    game_type: str = Field(description="Game type: aviator, apple_fortune, mines")
    win_percentage: float = Field(ge=0, le=100, description="Win percentage 0-100")
    duration_hours: int = Field(ge=1, le=24, description="Duration in hours")


class BlacklistRequest(BaseModel):
    user_id: int
    reason: str = Field(description="Reason: payment_issues, multiple_accounts, bot_usage, suspicious_activity, other")
    description: Optional[str] = None


class RemoveBlacklistRequest(BaseModel):
    user_id: int


class BroadcastRequest(BaseModel):
    title: str
    content: str
    media_url: Optional[str] = None
    button_text: Optional[str] = None
    button_url: Optional[str] = None
    target_type: str = Field(default="all", description="all, new, vip, balance_range")
    target_criteria: Optional[dict] = None


class UserBalanceUpdate(BaseModel):
    user_id: int
    amount: float
    reason: str


# ==================== DASHBOARD ====================

@router.get("/dashboard")
async def get_admin_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get admin dashboard with real-time metrics"""
    verify_admin(current_user)
    
    # Active users (last 24 hours)
    active_users_24h = db.query(User).filter(
        User.last_active >= datetime.utcnow() - timedelta(hours=24)
    ).count()
    
    # Today's revenue
    today_start = datetime.utcnow().date()
    today_deposits = db.query(func.sum(Transaction.amount)).filter(
        Transaction.type == "deposit",
        Transaction.status == TransactionStatus.COMPLETED,
        Transaction.created_at >= today_start
    ).scalar() or 0
    
    today_withdrawals = db.query(func.sum(Transaction.amount)).filter(
        Transaction.type == "withdrawal",
        Transaction.status == TransactionStatus.COMPLETED,
        Transaction.created_at >= today_start
    ).scalar() or 0
    
    # Games today
    today_games = db.query(Game).filter(
        Game.created_at >= today_start
    ).count()
    
    # Most popular game
    popular_game = db.query(
        Game.game_type,
        func.count(Game.id).label("count")
    ).filter(
        Game.created_at >= today_start
    ).group_by(Game.game_type).order_by(desc("count")).first()
    
    # Pending withdrawals
    pending_withdrawals = db.query(Transaction).filter(
        Transaction.type == "withdrawal",
        Transaction.status == TransactionStatus.PENDING
    ).count()
    
    # Total users
    total_users = db.query(User).count()
    
    # Blacklisted users
    blacklisted_count = db.query(User).filter(User.is_blacklisted == True).count()
    
    return {
        "success": True,
        "dashboard": {
            "real_time": {
                "active_users_24h": active_users_24h,
                "games_today": today_games,
                "pending_withdrawals": pending_withdrawals
            },
            "revenue": {
                "today_deposits": today_deposits,
                "today_withdrawals": today_withdrawals,
                "today_profit": today_deposits - today_withdrawals
            },
            "users": {
                "total": total_users,
                "blacklisted": blacklisted_count
            },
            "popular_game": popular_game[0].value if popular_game else "N/A",
            "timestamp": datetime.utcnow().isoformat()
        }
    }


# ==================== USER MANAGEMENT ====================

@router.get("/users")
async def get_users(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    search: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    """Get all users with search"""
    verify_admin(current_user)
    
    query = db.query(User)
    
    # Search filter
    if search:
        query = query.filter(
            (User.telegram_id.contains(search)) |
            (User.username.contains(search)) |
            (User.first_name.contains(search))
        )
    
    total = query.count()
    users = query.order_by(desc(User.created_at)).offset(offset).limit(limit).all()
    
    return {
        "success": True,
        "total": total,
        "users": [
            {
                "id": u.id,
                "telegram_id": u.telegram_id,
                "username": u.username,
                "first_name": u.first_name,
                "balance": u.balance,
                "bonus_balance": u.bonus_balance,
                "total_deposited": u.total_deposited,
                "total_withdrawn": u.total_withdrawn,
                "total_wagered": u.total_wagered,
                "vip_level": u.vip_level.value,
                "is_blacklisted": u.is_blacklisted,
                "created_at": u.created_at.isoformat(),
                "last_active": u.last_active.isoformat()
            }
            for u in users
        ]
    }


@router.get("/users/{user_id}")
async def get_user_details(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed user information"""
    verify_admin(current_user)
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get user statistics
    total_games = db.query(Game).filter(Game.user_id == user_id).count()
    total_wins = db.query(Game).filter(Game.user_id == user_id, Game.is_win == True).count()
    
    # Recent games
    recent_games = db.query(Game).filter(
        Game.user_id == user_id
    ).order_by(desc(Game.created_at)).limit(10).all()
    
    # Recent transactions
    recent_transactions = db.query(Transaction).filter(
        Transaction.user_id == user_id
    ).order_by(desc(Transaction.created_at)).limit(10).all()
    
    return {
        "success": True,
        "user": {
            "id": user.id,
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "balance": user.balance,
            "bonus_balance": user.bonus_balance,
            "total_deposited": user.total_deposited,
            "total_withdrawn": user.total_withdrawn,
            "total_wagered": user.total_wagered,
            "vip_level": user.vip_level.value,
            "vip_points": user.vip_points,
            "is_blacklisted": user.is_blacklisted,
            "blacklist_reason": user.blacklist_reason,
            "created_at": user.created_at.isoformat(),
            "last_active": user.last_active.isoformat()
        },
        "statistics": {
            "total_games": total_games,
            "total_wins": total_wins,
            "win_rate": (total_wins / total_games * 100) if total_games > 0 else 0
        },
        "recent_games": [
            {
                "game_type": g.game_type.value,
                "bet_amount": g.bet_amount,
                "win_amount": g.win_amount,
                "is_win": g.is_win,
                "created_at": g.created_at.isoformat()
            }
            for g in recent_games
        ],
        "recent_transactions": [
            {
                "type": t.type.value,
                "amount": t.amount,
                "status": t.status.value,
                "created_at": t.created_at.isoformat()
            }
            for t in recent_transactions
        ]
    }


@router.post("/users/{user_id}/balance")
async def update_user_balance(
    user_id: int,
    balance_update: UserBalanceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Manually update user balance (add or deduct)"""
    verify_admin(current_user)
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update balance
    old_balance = user.balance
    user.balance += balance_update.amount
    
    # Log admin action
    admin_action = AdminAction(
        admin_telegram_id=current_user.telegram_id,
        action_type="balance_update",
        target_user_id=user_id,
        details={
            "old_balance": old_balance,
            "new_balance": user.balance,
            "amount": balance_update.amount,
            "reason": balance_update.reason
        },
        created_at=datetime.utcnow()
    )
    
    db.add(admin_action)
    db.commit()
    
    logger.info(f"💰 Balance updated: User {user_id}, Amount {balance_update.amount}, Reason: {balance_update.reason}")
    
    return {
        "success": True,
        "old_balance": old_balance,
        "new_balance": user.balance,
        "amount_changed": balance_update.amount
    }


# ==================== WIN MANIPULATION ====================

@router.post("/manipulation/create")
async def create_manipulation(
    manipulation: ManipulationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create win/loss manipulation for specific user and game"""
    verify_admin(current_user)
    
    # Verify user exists
    user = db.query(User).filter(User.id == manipulation.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Parse game type
    try:
        game_type_enum = GameType[manipulation.game_type.upper()]
    except KeyError:
        raise HTTPException(status_code=400, detail="Invalid game type")
    
    # Calculate expiration
    expires_at = datetime.utcnow() + timedelta(hours=manipulation.duration_hours)
    
    # Create manipulation record
    manip = GameManipulation(
        user_id=manipulation.user_id,
        game_type=game_type_enum,
        win_percentage=manipulation.win_percentage,
        is_active=True,
        expires_at=expires_at,
        created_by=current_user.telegram_id,
        created_at=datetime.utcnow()
    )
    
    db.add(manip)
    
    # Log admin action
    admin_action = AdminAction(
        admin_telegram_id=current_user.telegram_id,
        action_type="manipulation_created",
        target_user_id=manipulation.user_id,
        details={
            "game_type": manipulation.game_type,
            "win_percentage": manipulation.win_percentage,
            "duration_hours": manipulation.duration_hours
        },
        created_at=datetime.utcnow()
    )
    
    db.add(admin_action)
    db.commit()
    db.refresh(manip)
    
    logger.warning(f"🎯 Manipulation created: User {manipulation.user_id}, Game {manipulation.game_type}, Win% {manipulation.win_percentage}")
    
    return {
        "success": True,
        "manipulation_id": manip.id,
        "user_id": manipulation.user_id,
        "game_type": manipulation.game_type,
        "win_percentage": manipulation.win_percentage,
        "expires_at": expires_at.isoformat()
    }


@router.get("/manipulation/active")
async def get_active_manipulations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all active manipulations"""
    verify_admin(current_user)
    
    manipulations = db.query(GameManipulation).filter(
        GameManipulation.is_active == True,
        GameManipulation.expires_at > datetime.utcnow()
    ).all()
    
    return {
        "success": True,
        "manipulations": [
            {
                "id": m.id,
                "user_id": m.user_id,
                "game_type": m.game_type.value,
                "win_percentage": m.win_percentage,
                "created_by": m.created_by,
                "created_at": m.created_at.isoformat(),
                "expires_at": m.expires_at.isoformat()
            }
            for m in manipulations
        ]
    }


@router.delete("/manipulation/{manipulation_id}")
async def deactivate_manipulation(
    manipulation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deactivate manipulation"""
    verify_admin(current_user)
    
    manipulation = db.query(GameManipulation).filter(
        GameManipulation.id == manipulation_id
    ).first()
    
    if not manipulation:
        raise HTTPException(status_code=404, detail="Manipulation not found")
    
    manipulation.is_active = False
    manipulation.deactivated_at = datetime.utcnow()
    
    db.commit()
    
    logger.info(f"🎯 Manipulation deactivated: ID {manipulation_id}")
    
    return {
        "success": True,
        "message": "Manipulation deactivated"
    }


# ==================== BLACKLIST MANAGEMENT ====================

@router.post("/blacklist/add")
async def add_to_blacklist(
    blacklist_req: BlacklistRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add user to blacklist"""
    verify_admin(current_user)
    
    user = db.query(User).filter(User.id == blacklist_req.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.is_blacklisted:
        raise HTTPException(status_code=400, detail="User already blacklisted")
    
    # Update user
    user.is_blacklisted = True
    user.blacklist_reason = blacklist_req.reason
    
    # Create blacklist record
    blacklist = Blacklist(
        user_id=blacklist_req.user_id,
        reason=blacklist_req.reason,
        description=blacklist_req.description,
        banned_by=current_user.telegram_id,
        banned_at=datetime.utcnow(),
        is_active=True
    )
    
    db.add(blacklist)
    
    # Log action
    admin_action = AdminAction(
        admin_telegram_id=current_user.telegram_id,
        action_type="user_blacklisted",
        target_user_id=blacklist_req.user_id,
        details={
            "reason": blacklist_req.reason,
            "description": blacklist_req.description
        },
        created_at=datetime.utcnow()
    )
    
    db.add(admin_action)
    db.commit()
    
    logger.warning(f"🚫 User blacklisted: {blacklist_req.user_id}, Reason: {blacklist_req.reason}")
    
    return {
        "success": True,
        "message": f"User {blacklist_req.user_id} added to blacklist",
        "reason": blacklist_req.reason
    }


@router.post("/blacklist/remove")
async def remove_from_blacklist(
    remove_req: RemoveBlacklistRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove user from blacklist"""
    verify_admin(current_user)
    
    user = db.query(User).filter(User.id == remove_req.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not user.is_blacklisted:
        raise HTTPException(status_code=400, detail="User not blacklisted")
    
    # Update user
    user.is_blacklisted = False
    user.blacklist_reason = None
    
    # Update blacklist record
    blacklist = db.query(Blacklist).filter(
        Blacklist.user_id == remove_req.user_id,
        Blacklist.is_active == True
    ).first()
    
    if blacklist:
        blacklist.is_active = False
        blacklist.unbanned_at = datetime.utcnow()
    
    db.commit()
    
    logger.info(f"✅ User removed from blacklist: {remove_req.user_id}")
    
    return {
        "success": True,
        "message": f"User {remove_req.user_id} removed from blacklist"
    }


@router.get("/blacklist")
async def get_blacklist(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all blacklisted users"""
    verify_admin(current_user)
    
    blacklisted = db.query(User).filter(User.is_blacklisted == True).all()
    
    return {
        "success": True,
        "blacklisted_users": [
            {
                "id": u.id,
                "telegram_id": u.telegram_id,
                "username": u.username,
                "reason": u.blacklist_reason,
                "balance": u.balance
            }
            for u in blacklisted
        ]
    }


# ==================== STATISTICS ====================

@router.get("/statistics")
async def get_admin_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    days: int = 7
):
    """Get detailed statistics for admin"""
    verify_admin(current_user)
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Financial stats
    total_deposits = db.query(func.sum(Transaction.amount)).filter(
        Transaction.type == "deposit",
        Transaction.status == TransactionStatus.COMPLETED,
        Transaction.created_at >= start_date
    ).scalar() or 0
    
    total_withdrawals = db.query(func.sum(Transaction.amount)).filter(
        Transaction.type == "withdrawal",
        Transaction.status == TransactionStatus.COMPLETED,
        Transaction.created_at >= start_date
    ).scalar() or 0
    
    # Game stats
    total_games = db.query(Game).filter(Game.created_at >= start_date).count()
    total_bets = db.query(func.sum(Game.bet_amount)).filter(
        Game.created_at >= start_date
    ).scalar() or 0
    
    total_wins = db.query(func.sum(Game.win_amount)).filter(
        Game.created_at >= start_date
    ).scalar() or 0
    
    # Games by type
    games_by_type = db.query(
        Game.game_type,
        func.count(Game.id).label("count"),
        func.sum(Game.bet_amount).label("total_bets"),
        func.sum(Game.win_amount).label("total_wins")
    ).filter(
        Game.created_at >= start_date
    ).group_by(Game.game_type).all()
    
    return {
        "success": True,
        "period": f"Last {days} days",
        "financial": {
            "total_deposits": total_deposits,
            "total_withdrawals": total_withdrawals,
            "net_profit": total_deposits - total_withdrawals
        },
        "games": {
            "total_games": total_games,
            "total_bets": total_bets,
            "total_wins": total_wins,
            "house_profit": total_bets - total_wins,
            "house_edge_percent": ((total_bets - total_wins) / total_bets * 100) if total_bets > 0 else 0
        },
        "games_by_type": [
            {
                "game_type": g[0].value,
                "games_count": g[1],
                "total_bets": g[2] or 0,
                "total_wins": g[3] or 0,
                "profit": (g[2] or 0) - (g[3] or 0)
            }
            for g in games_by_type
        ]
    }
