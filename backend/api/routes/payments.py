from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid
import logging

from database.connection import get_db
from database.models import User, Transaction, TransactionType, TransactionStatus
from api.main import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()

# ==================== PYDANTIC MODELS ====================

class DepositRequest(BaseModel):
    amount: float = Field(gt=0, description="Deposit amount in UZS")
    payment_method: str = Field(description="Payment method: click, payme, usdt, etc.")


class WithdrawalRequest(BaseModel):
    amount: float = Field(gt=0, description="Withdrawal amount in UZS")
    payment_details: str = Field(description="Payment details (card number, wallet, etc.)")


class MockPaymentCallback(BaseModel):
    """Mock callback for payment processing"""
    transaction_id: str
    status: str  # success, failed
    external_id: Optional[str] = None


# ==================== HELPER FUNCTIONS ====================

def get_payment_fee(payment_method: str, amount: float) -> float:
    """Calculate payment fee based on method"""
    fee_rates = {
        "click": 0.00,      # 0%
        "payme": 0.012,     # 1.2%
        "apelsin": 0.015,   # 1.5%
        "usdt": 0.00,       # 0%
        "card": 0.02        # 2%
    }
    
    rate = fee_rates.get(payment_method.lower(), 0.02)
    return round(amount * rate, 2)


def get_withdrawal_fee(amount: float) -> float:
    """Calculate withdrawal fee (1.5%)"""
    return round(amount * 0.015, 2)


# ==================== DEPOSIT ENDPOINTS ====================

@router.post("/deposit/initiate")
async def initiate_deposit(
    deposit_request: DepositRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Initiate deposit transaction"""
    # Check blacklist
    if current_user.is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is blacklisted"
        )
    
    # Validate amount (minimum 10,000 UZS)
    if deposit_request.amount < 10000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Minimum deposit amount is 10,000 UZS"
        )
    
    # Calculate fee
    fee = get_payment_fee(deposit_request.payment_method, deposit_request.amount)
    
    # Generate unique transaction ID
    transaction_id = f"DEP-{uuid.uuid4().hex[:12].upper()}"
    
    # Create transaction record
    transaction = Transaction(
        user_id=current_user.id,
        type=TransactionType.DEPOSIT,
        amount=deposit_request.amount,
        status=TransactionStatus.PENDING,
        payment_method=deposit_request.payment_method,
        payment_id=transaction_id,
        fee=fee,
        description=f"Deposit via {deposit_request.payment_method}",
        created_at=datetime.utcnow()
    )
    
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    
    # Generate mock payment URL
    payment_url = f"https://payment-mock.luckybet.uz/pay/{transaction_id}"
    
    logger.info(f"💳 Deposit initiated: User {current_user.id}, Amount {deposit_request.amount}, Method {deposit_request.payment_method}")
    
    return {
        "success": True,
        "transaction_id": transaction_id,
        "amount": deposit_request.amount,
        "fee": fee,
        "total": deposit_request.amount + fee,
        "payment_method": deposit_request.payment_method,
        "payment_url": payment_url,
        "status": "pending"
    }


@router.post("/deposit/mock/callback")
async def mock_deposit_callback(
    callback: MockPaymentCallback,
    db: Session = Depends(get_db)
):
    """
    Mock callback endpoint for deposit processing
    In production, this would be called by actual payment gateway
    """
    # Find transaction
    transaction = db.query(Transaction).filter(
        Transaction.payment_id == callback.transaction_id
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    # Update transaction status
    if callback.status == "success":
        transaction.status = TransactionStatus.COMPLETED
        transaction.processed_at = datetime.utcnow()
        
        # Add amount to user balance
        user = db.query(User).filter(User.id == transaction.user_id).first()
        user.balance += transaction.amount
        user.total_deposited += transaction.amount
        
        logger.info(f"✅ Deposit successful: Transaction {callback.transaction_id}, Amount {transaction.amount}")
    else:
        transaction.status = TransactionStatus.FAILED
        logger.warning(f"❌ Deposit failed: Transaction {callback.transaction_id}")
    
    db.commit()
    
    return {
        "success": True,
        "transaction_id": callback.transaction_id,
        "status": transaction.status.value
    }


@router.post("/deposit/mock/complete/{transaction_id}")
async def complete_mock_deposit(
    transaction_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mock endpoint to manually complete deposit (for testing)
    This simulates successful payment
    """
    # Find transaction
    transaction = db.query(Transaction).filter(
        Transaction.payment_id == transaction_id,
        Transaction.user_id == current_user.id
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    if transaction.status != TransactionStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaction already processed"
        )
    
    # Complete transaction
    transaction.status = TransactionStatus.COMPLETED
    transaction.processed_at = datetime.utcnow()
    
    # Add to balance
    current_user.balance += transaction.amount
    current_user.total_deposited += transaction.amount
    
    db.commit()
    
    logger.info(f"✅ Mock deposit completed: User {current_user.id}, Amount {transaction.amount}")
    
    return {
        "success": True,
        "message": "Deposit completed successfully",
        "amount": transaction.amount,
        "new_balance": current_user.balance + current_user.bonus_balance
    }


# ==================== WITHDRAWAL ENDPOINTS ====================

@router.post("/withdraw/request")
async def request_withdrawal(
    withdrawal_request: WithdrawalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Request withdrawal"""
    # Check blacklist
    if current_user.is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is blacklisted"
        )
    
    # Validate minimum amount
    if withdrawal_request.amount < 50000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Minimum withdrawal amount is 50,000 UZS"
        )
    
    # Calculate fee
    fee = get_withdrawal_fee(withdrawal_request.amount)
    total_needed = withdrawal_request.amount + fee
    
    # Check balance
    if current_user.balance < total_needed:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Insufficient balance. Need {total_needed:,.0f} UZS (including {fee:,.0f} UZS fee)"
        )
    
    # Check daily limit (3 withdrawals per day)
    today_withdrawals = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == TransactionType.WITHDRAWAL,
        Transaction.created_at >= datetime.utcnow().date()
    ).count()
    
    if today_withdrawals >= 3:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily withdrawal limit reached (3 per day)"
        )
    
    # Generate transaction ID
    transaction_id = f"WTH-{uuid.uuid4().hex[:12].upper()}"
    
    # Create transaction
    transaction = Transaction(
        user_id=current_user.id,
        type=TransactionType.WITHDRAWAL,
        amount=withdrawal_request.amount,
        status=TransactionStatus.PENDING,
        payment_id=transaction_id,
        fee=fee,
        description=f"Withdrawal to {withdrawal_request.payment_details[:20]}...",
        created_at=datetime.utcnow()
    )
    
    db.add(transaction)
    
    # Deduct from balance (including fee)
    current_user.balance -= total_needed
    
    db.commit()
    db.refresh(transaction)
    
    logger.info(f"💸 Withdrawal requested: User {current_user.id}, Amount {withdrawal_request.amount}")
    
    return {
        "success": True,
        "transaction_id": transaction_id,
        "amount": withdrawal_request.amount,
        "fee": fee,
        "total": total_needed,
        "status": "pending",
        "message": "Withdrawal request submitted. Processing time: 1-24 hours"
    }


@router.post("/withdraw/mock/approve/{transaction_id}")
async def approve_mock_withdrawal(
    transaction_id: str,
    db: Session = Depends(get_db)
):
    """
    Mock endpoint to approve withdrawal (admin only in production)
    For testing purposes
    """
    transaction = db.query(Transaction).filter(
        Transaction.payment_id == transaction_id,
        Transaction.type == TransactionType.WITHDRAWAL
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    if transaction.status != TransactionStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaction already processed"
        )
    
    # Approve withdrawal
    transaction.status = TransactionStatus.COMPLETED
    transaction.processed_at = datetime.utcnow()
    
    # Update user stats
    user = db.query(User).filter(User.id == transaction.user_id).first()
    user.total_withdrawn += transaction.amount
    
    db.commit()
    
    logger.info(f"✅ Withdrawal approved: Transaction {transaction_id}, Amount {transaction.amount}")
    
    return {
        "success": True,
        "transaction_id": transaction_id,
        "status": "completed",
        "message": "Withdrawal approved and processed"
    }


@router.post("/withdraw/mock/reject/{transaction_id}")
async def reject_mock_withdrawal(
    transaction_id: str,
    reason: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Mock endpoint to reject withdrawal
    Refunds amount to user balance
    """
    transaction = db.query(Transaction).filter(
        Transaction.payment_id == transaction_id,
        Transaction.type == TransactionType.WITHDRAWAL
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    if transaction.status != TransactionStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaction already processed"
        )
    
    # Reject withdrawal
    transaction.status = TransactionStatus.CANCELLED
    transaction.admin_note = reason or "Rejected by admin"
    
    # Refund to user balance (amount + fee)
    user = db.query(User).filter(User.id == transaction.user_id).first()
    user.balance += (transaction.amount + transaction.fee)
    
    db.commit()
    
    logger.warning(f"❌ Withdrawal rejected: Transaction {transaction_id}")
    
    return {
        "success": True,
        "transaction_id": transaction_id,
        "status": "cancelled",
        "refunded": transaction.amount + transaction.fee
    }


# ==================== TRANSACTION HISTORY ====================

@router.get("/transactions")
async def get_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 50,
    transaction_type: Optional[str] = None
):
    """Get user transaction history"""
    query = db.query(Transaction).filter(Transaction.user_id == current_user.id)
    
    # Filter by type if specified
    if transaction_type:
        try:
            type_enum = TransactionType[transaction_type.upper()]
            query = query.filter(Transaction.type == type_enum)
        except KeyError:
            pass
    
    transactions = query.order_by(Transaction.created_at.desc()).limit(limit).all()
    
    return {
        "success": True,
        "transactions": [
            {
                "id": t.id,
                "transaction_id": t.payment_id,
                "type": t.type.value,
                "amount": t.amount,
                "fee": t.fee,
                "status": t.status.value,
                "payment_method": t.payment_method,
                "description": t.description,
                "created_at": t.created_at.isoformat(),
                "processed_at": t.processed_at.isoformat() if t.processed_at else None
            }
            for t in transactions
        ]
    }


@router.get("/transactions/{transaction_id}")
async def get_transaction_details(
    transaction_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific transaction details"""
    transaction = db.query(Transaction).filter(
        Transaction.payment_id == transaction_id,
        Transaction.user_id == current_user.id
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    return {
        "success": True,
        "transaction": {
            "id": transaction.id,
            "transaction_id": transaction.payment_id,
            "type": transaction.type.value,
            "amount": transaction.amount,
            "fee": transaction.fee,
            "status": transaction.status.value,
            "payment_method": transaction.payment_method,
            "description": transaction.description,
            "created_at": transaction.created_at.isoformat(),
            "processed_at": transaction.processed_at.isoformat() if transaction.processed_at else None,
            "admin_note": transaction.admin_note
        }
    }


# ==================== PAYMENT METHODS INFO ====================

@router.get("/payment-methods")
async def get_payment_methods():
    """Get available payment methods with fees"""
    return {
        "success": True,
        "deposit_methods": [
            {
                "id": "click",
                "name": "Click",
                "description": "Uzcard/Humo cards",
                "fee_percent": 0,
                "min_amount": 10000,
                "max_amount": None,
                "icon": "💳"
            },
            {
                "id": "payme",
                "name": "Payme",
                "description": "Payme wallet",
                "fee_percent": 1.2,
                "min_amount": 10000,
                "max_amount": None,
                "icon": "💰"
            },
            {
                "id": "apelsin",
                "name": "Apelsin",
                "description": "Apelsin wallet",
                "fee_percent": 1.5,
                "min_amount": 10000,
                "max_amount": None,
                "icon": "🍊"
            },
            {
                "id": "usdt",
                "name": "USDT (TRC20)",
                "description": "Tether TRC20",
                "fee_percent": 0,
                "min_amount": 10000,
                "max_amount": None,
                "icon": "₮"
            },
            {
                "id": "card",
                "name": "Bank Card",
                "description": "Visa/MasterCard",
                "fee_percent": 2.0,
                "min_amount": 10000,
                "max_amount": None,
                "icon": "💳"
            }
        ],
        "withdrawal_info": {
            "min_amount": 50000,
            "max_daily_requests": 3,
            "fee_percent": 1.5,
            "processing_time": "1-24 hours"
        }
    }
