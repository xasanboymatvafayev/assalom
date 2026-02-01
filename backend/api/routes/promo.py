from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timedelta
import os
import logging
import httpx

from database.connection import get_db
from database.models import User, PromoCode, PromoUsage, Transaction, TransactionType
from api.main import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID")


# ==================== PYDANTIC MODELS ====================

class PromoCodeCreate(BaseModel):
    code: str = Field(min_length=6, max_length=12, description="Promo code")
    bonus_type: str = Field(description="percent or fixed")
    bonus_amount: float = Field(gt=0, description="Bonus amount or percentage")
    min_deposit: float = Field(default=0, description="Minimum deposit required")
    usage_limit: Optional[int] = Field(None, description="Total usage limit (None = unlimited)")
    usage_per_user: int = Field(default=1, description="Usage limit per user")
    requires_subscription: bool = Field(default=True)
    channel_link: Optional[str] = None
    expires_at: Optional[datetime] = None


class PromoCodeActivate(BaseModel):
    code: str = Field(description="Promo code to activate")


# ==================== HELPER FUNCTIONS ====================

async def check_channel_subscription(telegram_id: str, channel_id: str) -> bool:
    """
    Check if user is subscribed to Telegram channel
    Returns True if subscribed, False otherwise
    """
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/getChatMember"
        params = {
            "chat_id": channel_id,
            "user_id": telegram_id
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params)
            data = response.json()
        
        if data.get("ok"):
            status = data.get("result", {}).get("status")
            # Status can be: creator, administrator, member, restricted, left, kicked
            return status in ["creator", "administrator", "member"]
        
        return False
        
    except Exception as e:
        logger.error(f"Error checking subscription: {e}")
        # In case of error, return True to not block user (or False for strict mode)
        return True


def calculate_bonus(promo_code: PromoCode, deposit_amount: float = 0) -> float:
    """Calculate bonus amount based on promo code settings"""
    if promo_code.bonus_type == "percent":
        return deposit_amount * (promo_code.bonus_amount / 100)
    else:  # fixed
        return promo_code.bonus_amount


# ==================== USER ENDPOINTS ====================

@router.post("/activate")
async def activate_promo_code(
    promo_request: PromoCodeActivate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Activate promo code for user"""
    # Check if user is blacklisted
    if current_user.is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is blacklisted"
        )
    
    # Find promo code
    promo_code = db.query(PromoCode).filter(
        PromoCode.code == promo_request.code.upper(),
        PromoCode.is_active == True
    ).first()
    
    if not promo_code:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Promo code not found or inactive"
        )
    
    # Check if expired
    if promo_code.expires_at and promo_code.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promo code has expired"
        )
    
    # Check usage limit
    if promo_code.usage_limit and promo_code.current_usage >= promo_code.usage_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promo code usage limit reached"
        )
    
    # Check per-user limit
    user_usage = db.query(PromoUsage).filter(
        PromoUsage.user_id == current_user.id,
        PromoUsage.promo_code_id == promo_code.id
    ).count()
    
    if user_usage >= promo_code.usage_per_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You have already used this promo code (limit: {promo_code.usage_per_user})"
        )
    
    # Check channel subscription if required
    if promo_code.requires_subscription:
        is_subscribed = await check_channel_subscription(
            current_user.telegram_id,
            CHANNEL_ID
        )
        
        if not is_subscribed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You must subscribe to our channel first: {promo_code.channel_link or 'Check bot for link'}"
            )
        
        # Update subscription status
        current_user.is_subscribed = True
        current_user.subscription_checked_at = datetime.utcnow()
    
    # Check minimum deposit requirement
    if promo_code.min_deposit > 0:
        # Get user's total deposits
        if current_user.total_deposited < promo_code.min_deposit:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Minimum deposit of {promo_code.min_deposit:,.0f} UZS required"
            )
    
    # Calculate bonus
    # For percent-based, we'll apply it to last deposit or give fixed amount
    if promo_code.bonus_type == "percent":
        # Get last deposit amount
        last_deposit = db.query(Transaction).filter(
            Transaction.user_id == current_user.id,
            Transaction.type == TransactionType.DEPOSIT,
            Transaction.status == "completed"
        ).order_by(Transaction.created_at.desc()).first()
        
        if last_deposit:
            bonus_amount = calculate_bonus(promo_code, last_deposit.amount)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No deposit found to apply percentage bonus"
            )
    else:
        bonus_amount = promo_code.bonus_amount
    
    # Add bonus to user balance
    current_user.bonus_balance += bonus_amount
    
    # Create usage record
    usage = PromoUsage(
        user_id=current_user.id,
        promo_code_id=promo_code.id,
        bonus_received=bonus_amount,
        used_at=datetime.utcnow()
    )
    
    db.add(usage)
    
    # Update promo code usage count
    promo_code.current_usage += 1
    
    db.commit()
    db.refresh(current_user)
    
    logger.info(f"🎁 Promo code activated: User {current_user.id}, Code {promo_request.code}, Bonus {bonus_amount}")
    
    return {
        "success": True,
        "message": "Promo code activated successfully!",
        "bonus_received": bonus_amount,
        "new_bonus_balance": current_user.bonus_balance,
        "total_balance": current_user.balance + current_user.bonus_balance
    }


@router.get("/check/{code}")
async def check_promo_code(
    code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Check if promo code is valid and available"""
    promo_code = db.query(PromoCode).filter(
        PromoCode.code == code.upper(),
        PromoCode.is_active == True
    ).first()
    
    if not promo_code:
        return {
            "success": False,
            "valid": False,
            "message": "Promo code not found"
        }
    
    # Check expiration
    is_expired = promo_code.expires_at and promo_code.expires_at < datetime.utcnow()
    
    # Check usage limit
    limit_reached = promo_code.usage_limit and promo_code.current_usage >= promo_code.usage_limit
    
    # Check user usage
    user_usage = db.query(PromoUsage).filter(
        PromoUsage.user_id == current_user.id,
        PromoUsage.promo_code_id == promo_code.id
    ).count()
    
    user_limit_reached = user_usage >= promo_code.usage_per_user
    
    # Determine validity
    is_valid = not (is_expired or limit_reached or user_limit_reached)
    
    return {
        "success": True,
        "valid": is_valid,
        "code": promo_code.code,
        "bonus_type": promo_code.bonus_type,
        "bonus_amount": promo_code.bonus_amount,
        "min_deposit": promo_code.min_deposit,
        "requires_subscription": promo_code.requires_subscription,
        "channel_link": promo_code.channel_link,
        "expires_at": promo_code.expires_at.isoformat() if promo_code.expires_at else None,
        "is_expired": is_expired,
        "limit_reached": limit_reached,
        "user_limit_reached": user_limit_reached,
        "usage_remaining": (promo_code.usage_per_user - user_usage) if not user_limit_reached else 0
    }


@router.get("/my-usage")
async def get_my_promo_usage(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's promo code usage history"""
    usages = db.query(PromoUsage).filter(
        PromoUsage.user_id == current_user.id
    ).order_by(PromoUsage.used_at.desc()).all()
    
    usage_list = []
    for usage in usages:
        promo = db.query(PromoCode).filter(PromoCode.id == usage.promo_code_id).first()
        usage_list.append({
            "code": promo.code if promo else "Unknown",
            "bonus_received": usage.bonus_received,
            "used_at": usage.used_at.isoformat()
        })
    
    return {
        "success": True,
        "total_used": len(usages),
        "total_bonus_received": sum(u.bonus_received for u in usages),
        "usage_history": usage_list
    }


# ==================== ADMIN ENDPOINTS ====================

@router.post("/admin/create")
async def create_promo_code(
    promo: PromoCodeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create new promo code (Admin only)"""
    # Verify admin (simple check, in production use proper admin verification)
    admin_ids = [int(id.strip()) for id in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",") if id.strip()]
    if int(current_user.telegram_id) not in admin_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    # Check if code already exists
    existing = db.query(PromoCode).filter(PromoCode.code == promo.code.upper()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promo code already exists"
        )
    
    # Create promo code
    new_promo = PromoCode(
        code=promo.code.upper(),
        bonus_type=promo.bonus_type,
        bonus_amount=promo.bonus_amount,
        min_deposit=promo.min_deposit,
        usage_limit=promo.usage_limit,
        usage_per_user=promo.usage_per_user,
        current_usage=0,
        requires_subscription=promo.requires_subscription,
        channel_link=promo.channel_link,
        is_active=True,
        expires_at=promo.expires_at,
        created_by=current_user.telegram_id,
        created_at=datetime.utcnow()
    )
    
    db.add(new_promo)
    db.commit()
    db.refresh(new_promo)
    
    logger.info(f"🎁 Promo code created: {promo.code} by admin {current_user.telegram_id}")
    
    return {
        "success": True,
        "message": "Promo code created successfully",
        "promo_code": {
            "id": new_promo.id,
            "code": new_promo.code,
            "bonus_type": new_promo.bonus_type,
            "bonus_amount": new_promo.bonus_amount,
            "created_at": new_promo.created_at.isoformat()
        }
    }


@router.get("/admin/list")
async def list_promo_codes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all promo codes (Admin only)"""
    admin_ids = [int(id.strip()) for id in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",") if id.strip()]
    if int(current_user.telegram_id) not in admin_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    promos = db.query(PromoCode).order_by(PromoCode.created_at.desc()).all()
    
    return {
        "success": True,
        "promo_codes": [
            {
                "id": p.id,
                "code": p.code,
                "bonus_type": p.bonus_type,
                "bonus_amount": p.bonus_amount,
                "min_deposit": p.min_deposit,
                "usage_limit": p.usage_limit,
                "current_usage": p.current_usage,
                "usage_per_user": p.usage_per_user,
                "requires_subscription": p.requires_subscription,
                "is_active": p.is_active,
                "expires_at": p.expires_at.isoformat() if p.expires_at else None,
                "created_at": p.created_at.isoformat()
            }
            for p in promos
        ]
    }


@router.delete("/admin/{promo_id}")
async def delete_promo_code(
    promo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deactivate promo code (Admin only)"""
    admin_ids = [int(id.strip()) for id in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",") if id.strip()]
    if int(current_user.telegram_id) not in admin_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    promo = db.query(PromoCode).filter(PromoCode.id == promo_id).first()
    if not promo:
        raise HTTPException(status_code=404, detail="Promo code not found")
    
    promo.is_active = False
    db.commit()
    
    logger.info(f"🎁 Promo code deactivated: {promo.code}")
    
    return {
        "success": True,
        "message": f"Promo code {promo.code} deactivated"
    }


@router.get("/admin/{promo_id}/stats")
async def get_promo_stats(
    promo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get promo code usage statistics (Admin only)"""
    admin_ids = [int(id.strip()) for id in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",") if id.strip()]
    if int(current_user.telegram_id) not in admin_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    promo = db.query(PromoCode).filter(PromoCode.id == promo_id).first()
    if not promo:
        raise HTTPException(status_code=404, detail="Promo code not found")
    
    # Get all usages
    usages = db.query(PromoUsage).filter(PromoUsage.promo_code_id == promo_id).all()
    
    total_bonus_given = sum(u.bonus_received for u in usages)
    unique_users = len(set(u.user_id for u in usages))
    
    return {
        "success": True,
        "promo_code": promo.code,
        "statistics": {
            "total_usage": len(usages),
            "unique_users": unique_users,
            "total_bonus_given": total_bonus_given,
            "average_bonus": total_bonus_given / len(usages) if usages else 0,
            "remaining_uses": (promo.usage_limit - promo.current_usage) if promo.usage_limit else "Unlimited"
        }
    }
