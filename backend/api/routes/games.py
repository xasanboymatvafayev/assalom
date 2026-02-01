from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Tuple
from datetime import datetime

from database.connection import get_db
from database.models import User, Game, GameType, GameManipulation
from api.main import get_current_user
from games.aviator import AviatorGame, aviator_manager
from games.apple_fortune import apple_fortune_game
from games.mines import mines_game, MinesGameSession

import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Active game sessions
active_mines_sessions = {}  # {user_id: MinesGameSession}


# ==================== PYDANTIC MODELS ====================

class AviatorBetRequest(BaseModel):
    bet_amount: float = Field(gt=0, description="Bet amount in UZS")
    auto_cashout: Optional[float] = Field(None, gt=1.0, description="Auto cashout multiplier")


class AviatorCashoutRequest(BaseModel):
    multiplier: float = Field(gt=1.0, description="Cashout multiplier")


class AppleFortuneBetRequest(BaseModel):
    bet_amount: float = Field(gt=0)
    selected_cell: Tuple[int, int] = Field(description="Selected cell (row, col)")


class MinesBetRequest(BaseModel):
    bet_amount: float = Field(gt=0)
    num_mines: int = Field(ge=3, le=5, default=3)


class MinesRevealRequest(BaseModel):
    cell: Tuple[int, int] = Field(description="Cell to reveal (row, col)")


# ==================== HELPER FUNCTIONS ====================

def check_user_balance(user: User, bet_amount: float) -> bool:
    """Check if user has sufficient balance"""
    total_balance = user.balance + user.bonus_balance
    return total_balance >= bet_amount


def deduct_balance(user: User, amount: float, db: Session):
    """Deduct amount from user balance (bonus first, then main)"""
    if user.bonus_balance >= amount:
        user.bonus_balance -= amount
    elif user.bonus_balance > 0:
        remaining = amount - user.bonus_balance
        user.bonus_balance = 0
        user.balance -= remaining
    else:
        user.balance -= amount
    
    db.commit()


def add_balance(user: User, amount: float, db: Session):
    """Add amount to user balance"""
    user.balance += amount
    db.commit()


def get_active_manipulation(user_id: int, game_type: GameType, db: Session) -> Optional[GameManipulation]:
    """Get active manipulation for user and game type"""
    manipulation = db.query(GameManipulation).filter(
        GameManipulation.user_id == user_id,
        GameManipulation.game_type == game_type,
        GameManipulation.is_active == True,
        GameManipulation.expires_at > datetime.utcnow()
    ).first()
    
    return manipulation


def save_game_record(
    user: User,
    game_type: GameType,
    bet_amount: float,
    win_amount: float,
    multiplier: float,
    game_data: dict,
    server_seed: str,
    client_seed: str,
    nonce: int,
    result_hash: str,
    db: Session
) -> Game:
    """Save game record to database"""
    is_win = win_amount > bet_amount
    profit = win_amount - bet_amount
    
    game = Game(
        user_id=user.id,
        game_type=game_type,
        bet_amount=bet_amount,
        win_amount=win_amount,
        multiplier=multiplier,
        game_data=game_data,
        is_win=is_win,
        profit=profit,
        server_seed=server_seed,
        client_seed=client_seed,
        nonce=nonce,
        result_hash=result_hash,
        created_at=datetime.utcnow(),
        finished_at=datetime.utcnow()
    )
    
    db.add(game)
    
    # Update user stats
    user.total_wagered += bet_amount
    
    # Update VIP points (1 point per 1000 UZS wagered)
    user.vip_points += int(bet_amount / 1000)
    
    db.commit()
    db.refresh(game)
    
    return game


# ==================== AVIATOR ENDPOINTS ====================

@router.post("/aviator/bet")
async def aviator_place_bet(
    bet_request: AviatorBetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Place bet for Aviator game"""
    # Check blacklist
    if current_user.is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is blacklisted"
        )
    
    # Check balance
    if not check_user_balance(current_user, bet_request.bet_amount):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Insufficient balance"
        )
    
    # Deduct balance
    deduct_balance(current_user, bet_request.bet_amount, db)
    
    # Place bet in aviator manager
    aviator_manager.place_bet(
        current_user.id,
        bet_request.bet_amount,
        bet_request.auto_cashout
    )
    
    logger.info(f"✈️ Aviator bet placed: User {current_user.id}, Amount {bet_request.bet_amount}")
    
    return {
        "success": True,
        "message": "Bet placed successfully",
        "bet_amount": bet_request.bet_amount,
        "auto_cashout": bet_request.auto_cashout,
        "balance": current_user.balance + current_user.bonus_balance
    }


@router.post("/aviator/cashout")
async def aviator_cashout(
    cashout_request: AviatorCashoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Manual cashout in Aviator"""
    win_amount = aviator_manager.cashout(current_user.id, cashout_request.multiplier)
    
    if win_amount is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cashout (no active bet or already cashed out)"
        )
    
    # Add winnings to balance
    add_balance(current_user, win_amount, db)
    
    logger.info(f"✈️ Aviator cashout: User {current_user.id}, Won {win_amount}")
    
    return {
        "success": True,
        "message": "Cashed out successfully",
        "multiplier": cashout_request.multiplier,
        "win_amount": win_amount,
        "balance": current_user.balance + current_user.bonus_balance
    }


@router.get("/aviator/current")
async def get_current_aviator_round():
    """Get current Aviator round info"""
    if aviator_manager.current_round is None:
        # Start new round if none active
        round_data = await aviator_manager.start_new_round()
    else:
        round_data = aviator_manager.current_round
    
    return {
        "success": True,
        "round": {
            "round_number": aviator_manager.round_number,
            "crash_point": round_data["crash_point"],
            "result_hash": round_data["result_hash"],
            "timestamp": round_data["timestamp"]
        }
    }


# ==================== APPLE FORTUNE ENDPOINTS ====================

@router.post("/apple-fortune/play")
async def play_apple_fortune(
    bet_request: AppleFortuneBetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Play Apple Fortune game"""
    # Check blacklist
    if current_user.is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is blacklisted"
        )
    
    # Check balance
    if not check_user_balance(current_user, bet_request.bet_amount):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Insufficient balance"
        )
    
    # Deduct balance
    deduct_balance(current_user, bet_request.bet_amount, db)
    
    # Generate seeds
    game_engine = AviatorGame()  # Using same seed generation
    server_seed = game_engine.generate_server_seed()
    client_seed = game_engine.generate_client_seed()
    nonce = db.query(Game).filter(
        Game.user_id == current_user.id,
        Game.game_type == GameType.APPLE_FORTUNE
    ).count() + 1
    
    # Check for manipulation
    manipulation = get_active_manipulation(current_user.id, GameType.APPLE_FORTUNE, db)
    
    # Play round
    result = apple_fortune_game.play_round(
        bet_request.bet_amount,
        server_seed,
        client_seed,
        nonce,
        bet_request.selected_cell
    )
    
    # Apply manipulation if active
    if manipulation:
        result["grid"] = apple_fortune_game.apply_manipulation(
            result["grid"],
            manipulation.win_percentage,
            bet_request.selected_cell
        )
        # Recalculate result with manipulated grid
        cell_result = apple_fortune_game.calculate_result(result["grid"], bet_request.selected_cell)
        result["multiplier"] = cell_result["multiplier"]
        result["is_win"] = cell_result["is_win"]
        result["win_amount"] = bet_request.bet_amount * cell_result["multiplier"]
        result["profit"] = result["win_amount"] - bet_request.bet_amount
    
    # Add winnings if won
    if result["is_win"]:
        add_balance(current_user, result["win_amount"], db)
    
    # Save game record
    save_game_record(
        current_user,
        GameType.APPLE_FORTUNE,
        bet_request.bet_amount,
        result["win_amount"],
        result["multiplier"],
        {"grid": result["grid"], "selected_cell": result["selected_cell"]},
        server_seed,
        client_seed,
        nonce,
        result["result_hash"],
        db
    )
    
    logger.info(f"🍎 Apple Fortune: User {current_user.id}, {result['symbol']} {result['multiplier']}x")
    
    return {
        "success": True,
        "result": {
            "multiplier": result["multiplier"],
            "is_win": result["is_win"],
            "symbol": result["symbol"],
            "win_amount": result["win_amount"],
            "profit": result["profit"],
            "balance": current_user.balance + current_user.bonus_balance
        },
        "verification": {
            "server_seed": server_seed,
            "client_seed": client_seed,
            "nonce": nonce,
            "result_hash": result["result_hash"]
        }
    }


# ==================== MINES ENDPOINTS ====================

@router.post("/mines/start")
async def start_mines_game(
    bet_request: MinesBetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start new Mines game"""
    # Check blacklist
    if current_user.is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is blacklisted"
        )
    
    # Check balance
    if not check_user_balance(current_user, bet_request.bet_amount):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Insufficient balance"
        )
    
    # Check if user has active game
    if current_user.id in active_mines_sessions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have an active game. Please finish or cashout first."
        )
    
    # Deduct balance
    deduct_balance(current_user, bet_request.bet_amount, db)
    
    # Generate seeds
    game_engine = AviatorGame()
    server_seed = game_engine.generate_server_seed()
    client_seed = game_engine.generate_client_seed()
    nonce = db.query(Game).filter(
        Game.user_id == current_user.id,
        Game.game_type == GameType.MINES
    ).count() + 1
    
    # Create game session
    session = MinesGameSession(
        bet_request.bet_amount,
        server_seed,
        client_seed,
        nonce,
        bet_request.num_mines
    )
    
    active_mines_sessions[current_user.id] = session
    
    logger.info(f"💣 Mines game started: User {current_user.id}, {bet_request.num_mines} mines")
    
    return {
        "success": True,
        "message": "Game started",
        "game_info": {
            "bet_amount": bet_request.bet_amount,
            "num_mines": bet_request.num_mines,
            "max_profit": mines_game.get_max_profit(bet_request.bet_amount, bet_request.num_mines)
        }
    }


@router.post("/mines/reveal")
async def reveal_mines_cell(
    reveal_request: MinesRevealRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Reveal a cell in active Mines game"""
    # Check if user has active game
    if current_user.id not in active_mines_sessions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active game. Start a new game first."
        )
    
    session = active_mines_sessions[current_user.id]
    
    # Check for manipulation
    manipulation = get_active_manipulation(current_user.id, GameType.MINES, db)
    if manipulation:
        session.mine_positions = mines_game.apply_manipulation(
            session.mine_positions,
            manipulation.win_percentage,
            reveal_request.cell
        )
    
    # Reveal cell
    try:
        result = session.reveal(reveal_request.cell)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    # If hit mine, end game and save record
    if result["is_mine"]:
        del active_mines_sessions[current_user.id]
        
        save_game_record(
            current_user,
            GameType.MINES,
            session.bet_amount,
            0.0,
            0.0,
            {
                "num_mines": session.num_mines,
                "revealed_cells": list(session.revealed_cells),
                "mine_positions": list(session.mine_positions)
            },
            session.server_seed,
            session.client_seed,
            session.nonce,
            "",
            db
        )
        
        logger.info(f"💣 Mines: User {current_user.id} hit mine!")
    
    return {
        "success": True,
        "result": {
            "cell": result["cell"],
            "is_mine": result["is_mine"],
            "symbol": result["symbol"],
            "safe_cells_revealed": result["safe_cells_revealed"],
            "current_multiplier": result["current_multiplier"],
            "game_over": result["game_over"]
        },
        "balance": current_user.balance + current_user.bonus_balance
    }


@router.post("/mines/cashout")
async def cashout_mines_game(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cashout from active Mines game"""
    # Check if user has active game
    if current_user.id not in active_mines_sessions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active game to cashout"
        )
    
    session = active_mines_sessions[current_user.id]
    
    try:
        result = session.cashout()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    # Add winnings
    add_balance(current_user, result["win_amount"], db)
    
    # Save game record
    save_game_record(
        current_user,
        GameType.MINES,
        session.bet_amount,
        result["win_amount"],
        result["multiplier"],
        {
            "num_mines": session.num_mines,
            "revealed_cells": list(session.revealed_cells),
            "cashed_out": True
        },
        session.server_seed,
        session.client_seed,
        session.nonce,
        "",
        db
    )
    
    # Remove session
    del active_mines_sessions[current_user.id]
    
    logger.info(f"💣 Mines cashout: User {current_user.id}, Won {result['win_amount']}")
    
    return {
        "success": True,
        "result": {
            "cashed_out": True,
            "safe_cells_revealed": result["safe_cells_revealed"],
            "multiplier": result["multiplier"],
            "win_amount": result["win_amount"],
            "profit": result["profit"]
        },
        "balance": current_user.balance + current_user.bonus_balance
    }


@router.get("/mines/current")
async def get_current_mines_game(current_user: User = Depends(get_current_user)):
    """Get current active Mines game info"""
    if current_user.id not in active_mines_sessions:
        return {
            "success": True,
            "has_active_game": False
        }
    
    session = active_mines_sessions[current_user.id]
    safe_cells = len(session.revealed_cells)
    
    return {
        "success": True,
        "has_active_game": True,
        "game_info": {
            "bet_amount": session.bet_amount,
            "num_mines": session.num_mines,
            "safe_cells_revealed": safe_cells,
            "current_multiplier": mines_game.get_current_multiplier(safe_cells),
            "revealed_cells": list(session.revealed_cells)
        }
    }
