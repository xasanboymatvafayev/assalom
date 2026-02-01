from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Enum, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

Base = declarative_base()


class VIPLevel(enum.Enum):
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    DIAMOND = "diamond"


class TransactionType(enum.Enum):
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    BET = "bet"
    WIN = "win"
    BONUS = "bonus"
    REFUND = "refund"


class TransactionStatus(enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class GameType(enum.Enum):
    AVIATOR = "aviator"
    APPLE_FORTUNE = "apple_fortune"
    MINES = "mines"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    
    # Financial
    balance = Column(Float, default=0.0)
    bonus_balance = Column(Float, default=0.0)
    total_deposited = Column(Float, default=0.0)
    total_withdrawn = Column(Float, default=0.0)
    total_wagered = Column(Float, default=0.0)
    
    # VIP System
    vip_level = Column(Enum(VIPLevel), default=VIPLevel.BRONZE)
    vip_points = Column(Integer, default=0)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_blacklisted = Column(Boolean, default=False)
    blacklist_reason = Column(Text, nullable=True)
    
    # Subscription
    is_subscribed = Column(Boolean, default=False)
    subscription_checked_at = Column(DateTime, nullable=True)
    
    # Metadata
    language = Column(String, default="uz")
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    last_ip = Column(String, nullable=True)
    device_fingerprint = Column(String, nullable=True)
    
    # Relationships
    games = relationship("Game", back_populates="user")
    transactions = relationship("Transaction", back_populates="user")
    promo_usages = relationship("PromoUsage", back_populates="user")


class Game(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Game Info
    game_type = Column(Enum(GameType), nullable=False)
    bet_amount = Column(Float, nullable=False)
    win_amount = Column(Float, default=0.0)
    multiplier = Column(Float, nullable=True)
    
    # Game Details (JSON for flexibility)
    game_data = Column(JSON, nullable=True)  # Aviator: {coefficient, cashout_at}, Mines: {grid, mines_positions}
    
    # Result
    is_win = Column(Boolean, default=False)
    profit = Column(Float, default=0.0)
    
    # Provably Fair
    server_seed = Column(String, nullable=False)
    client_seed = Column(String, nullable=False)
    nonce = Column(Integer, nullable=False)
    result_hash = Column(String, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="games")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Transaction Info
    type = Column(Enum(TransactionType), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(Enum(TransactionStatus), default=TransactionStatus.PENDING)
    
    # Payment Details
    payment_method = Column(String, nullable=True)  # click, payme, usdt, etc.
    payment_id = Column(String, nullable=True)
    payment_url = Column(String, nullable=True)
    
    # Metadata
    fee = Column(Float, default=0.0)
    description = Column(Text, nullable=True)
    admin_note = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="transactions")


class PromoCode(Base):
    __tablename__ = "promo_codes"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True, nullable=False)
    
    # Bonus Details
    bonus_type = Column(String, nullable=False)  # percent or fixed
    bonus_amount = Column(Float, nullable=False)
    min_deposit = Column(Float, default=0.0)
    
    # Limits
    usage_limit = Column(Integer, nullable=True)  # None = unlimited
    usage_per_user = Column(Integer, default=1)
    current_usage = Column(Integer, default=0)
    
    # Mandatory Subscription
    requires_subscription = Column(Boolean, default=True)
    channel_link = Column(String, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    expires_at = Column(DateTime, nullable=True)
    
    # Metadata
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    usages = relationship("PromoUsage", back_populates="promo_code")


class PromoUsage(Base):
    __tablename__ = "promo_usages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    promo_code_id = Column(Integer, ForeignKey("promo_codes.id"), nullable=False)
    
    # Usage Details
    bonus_received = Column(Float, nullable=False)
    used_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="promo_usages")
    promo_code = relationship("PromoCode", back_populates="usages")


class AdminAction(Base):
    __tablename__ = "admin_actions"

    id = Column(Integer, primary_key=True, index=True)
    admin_telegram_id = Column(String, nullable=False)
    
    # Action Details
    action_type = Column(String, nullable=False)  # manipulation, blacklist, advertisement, etc.
    target_user_id = Column(Integer, nullable=True)
    
    # Action Data
    details = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)


class GameManipulation(Base):
    __tablename__ = "game_manipulations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Manipulation Settings
    game_type = Column(Enum(GameType), nullable=False)
    win_percentage = Column(Float, nullable=False)  # 0-100
    
    # Duration
    is_active = Column(Boolean, default=True)
    expires_at = Column(DateTime, nullable=False)
    
    # Metadata
    created_by = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    deactivated_at = Column(DateTime, nullable=True)


class Advertisement(Base):
    __tablename__ = "advertisements"

    id = Column(Integer, primary_key=True, index=True)
    
    # Campaign Details
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    media_url = Column(String, nullable=True)
    button_text = Column(String, nullable=True)
    button_url = Column(String, nullable=True)
    
    # Targeting
    target_type = Column(String, nullable=False)  # all, new, vip, balance_range, geo
    target_criteria = Column(JSON, nullable=True)
    
    # Scheduling
    is_active = Column(Boolean, default=True)
    scheduled_at = Column(DateTime, nullable=True)
    is_recurring = Column(Boolean, default=False)
    recurrence_pattern = Column(String, nullable=True)  # daily, weekly, etc.
    
    # Statistics
    sent_count = Column(Integer, default=0)
    click_count = Column(Integer, default=0)
    
    # Metadata
    created_by = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Blacklist(Base):
    __tablename__ = "blacklist"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Blacklist Details
    reason = Column(String, nullable=False)  # payment_issues, multiple_accounts, bot_usage, etc.
    description = Column(Text, nullable=True)
    
    # Metadata
    banned_by = Column(String, nullable=False)
    banned_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    unbanned_at = Column(DateTime, nullable=True)


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Ticket Details
    category = Column(String, nullable=False)  # payment, game, account, other
    priority = Column(String, default="medium")  # low, medium, high, urgent
    subject = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    
    # Status
    status = Column(String, default="open")  # open, pending, resolved, closed
    assigned_to = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
