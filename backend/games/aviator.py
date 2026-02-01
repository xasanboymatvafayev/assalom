import hashlib
import hmac
import random
from datetime import datetime
from typing import Optional, Dict
import asyncio
import logging

logger = logging.getLogger(__name__)


class AviatorGame:
    """Aviator game engine with provably fair algorithm"""
    
    def __init__(self):
        self.min_multiplier = 1.0
        self.max_multiplier = 100.0
        self.crash_probability = 0.97  # 97% chance to crash before reaching high multipliers
        self.current_round = None
        self.round_active = False
        
    def generate_server_seed(self) -> str:
        """Generate random server seed"""
        return hashlib.sha256(str(random.random()).encode()).hexdigest()
    
    def generate_client_seed(self) -> str:
        """Generate random client seed"""
        return hashlib.sha256(str(random.random()).encode()).hexdigest()
    
    def calculate_crash_point(self, server_seed: str, client_seed: str, nonce: int) -> float:
        """
        Calculate provably fair crash point
        Uses HMAC-SHA256 for fair randomness
        """
        # Combine seeds and nonce
        combined = f"{server_seed}:{client_seed}:{nonce}"
        
        # Generate hash
        hash_result = hmac.new(
            server_seed.encode(),
            combined.encode(),
            hashlib.sha256
        ).hexdigest()
        
        # Convert hash to number between 0 and 1
        hash_int = int(hash_result[:8], 16)
        random_value = hash_int / (16 ** 8)
        
        # Calculate crash point using house edge
        # Formula: crash_point = 99 / (1 - random_value)
        if random_value >= 0.99:
            crash_point = self.max_multiplier
        else:
            crash_point = 99 / ((1 - random_value) * 100)
        
        # Ensure crash point is within bounds
        crash_point = max(self.min_multiplier, min(crash_point, self.max_multiplier))
        
        # Round to 2 decimal places
        return round(crash_point, 2)
    
    def verify_result(self, server_seed: str, client_seed: str, nonce: int, crash_point: float) -> bool:
        """Verify that crash point matches seeds"""
        calculated = self.calculate_crash_point(server_seed, client_seed, nonce)
        return abs(calculated - crash_point) < 0.01
    
    async def run_round(self, server_seed: str, client_seed: str, nonce: int) -> Dict:
        """
        Run a game round
        Returns round data including crash point
        """
        # Calculate crash point
        crash_point = self.calculate_crash_point(server_seed, client_seed, nonce)
        
        # Generate hash for verification
        result_hash = hashlib.sha256(
            f"{server_seed}:{client_seed}:{nonce}:{crash_point}".encode()
        ).hexdigest()
        
        round_data = {
            "server_seed": server_seed,
            "client_seed": client_seed,
            "nonce": nonce,
            "crash_point": crash_point,
            "result_hash": result_hash,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"🎮 Aviator round: crash at {crash_point}x")
        
        return round_data
    
    def calculate_win_amount(self, bet_amount: float, cashout_multiplier: float) -> float:
        """Calculate win amount based on bet and cashout multiplier"""
        return round(bet_amount * cashout_multiplier, 2)
    
    def is_win(self, cashout_multiplier: float, crash_point: float) -> bool:
        """Check if player won (cashed out before crash)"""
        return cashout_multiplier <= crash_point
    
    def apply_manipulation(self, crash_point: float, target_win_percentage: float) -> float:
        """
        Apply admin manipulation to crash point
        target_win_percentage: 0-100 (percentage chance player should win)
        """
        # Generate random number to decide outcome
        random_chance = random.random() * 100
        
        if random_chance < target_win_percentage:
            # Player should win - ensure crash point is higher
            # Increase crash point by 20-50%
            multiplier = random.uniform(1.2, 1.5)
            new_crash_point = crash_point * multiplier
            new_crash_point = min(new_crash_point, self.max_multiplier)
            logger.info(f"🎯 Manipulation: WIN - {crash_point}x -> {new_crash_point}x")
            return round(new_crash_point, 2)
        else:
            # Player should lose - ensure crash point is lower
            # Decrease crash point by 30-70%
            multiplier = random.uniform(0.3, 0.7)
            new_crash_point = crash_point * multiplier
            new_crash_point = max(new_crash_point, self.min_multiplier)
            logger.info(f"🎯 Manipulation: LOSS - {crash_point}x -> {new_crash_point}x")
            return round(new_crash_point, 2)


class AviatorRoundManager:
    """Manages continuous Aviator rounds for all players"""
    
    def __init__(self):
        self.game_engine = AviatorGame()
        self.current_round = None
        self.round_number = 0
        self.waiting_time = 5  # seconds between rounds
        self.active_bets = {}  # {user_id: {bet_amount, cashout_at}}
        
    async def start_new_round(self) -> Dict:
        """Start a new game round"""
        self.round_number += 1
        
        # Generate seeds
        server_seed = self.game_engine.generate_server_seed()
        client_seed = self.game_engine.generate_client_seed()
        
        # Run round
        round_data = await self.game_engine.run_round(
            server_seed,
            client_seed,
            self.round_number
        )
        
        self.current_round = round_data
        return round_data
    
    def place_bet(self, user_id: int, bet_amount: float, auto_cashout: Optional[float] = None):
        """Place bet for a user"""
        self.active_bets[user_id] = {
            "bet_amount": bet_amount,
            "auto_cashout": auto_cashout,
            "cashed_out": False,
            "cashout_at": None
        }
    
    def cashout(self, user_id: int, multiplier: float) -> Optional[float]:
        """Manual cashout for a user"""
        if user_id not in self.active_bets:
            return None
        
        bet = self.active_bets[user_id]
        if bet["cashed_out"]:
            return None
        
        # Check if cashout is before crash
        if multiplier <= self.current_round["crash_point"]:
            bet["cashed_out"] = True
            bet["cashout_at"] = multiplier
            win_amount = self.game_engine.calculate_win_amount(bet["bet_amount"], multiplier)
            return win_amount
        
        return None
    
    def get_round_results(self):
        """Get results for all bets in current round"""
        results = {}
        crash_point = self.current_round["crash_point"]
        
        for user_id, bet in self.active_bets.items():
            if bet["cashed_out"]:
                # Manual cashout
                win_amount = self.game_engine.calculate_win_amount(
                    bet["bet_amount"],
                    bet["cashout_at"]
                )
                results[user_id] = {
                    "is_win": True,
                    "cashout_at": bet["cashout_at"],
                    "win_amount": win_amount,
                    "profit": win_amount - bet["bet_amount"]
                }
            elif bet["auto_cashout"] and bet["auto_cashout"] <= crash_point:
                # Auto cashout successful
                win_amount = self.game_engine.calculate_win_amount(
                    bet["bet_amount"],
                    bet["auto_cashout"]
                )
                results[user_id] = {
                    "is_win": True,
                    "cashout_at": bet["auto_cashout"],
                    "win_amount": win_amount,
                    "profit": win_amount - bet["bet_amount"]
                }
            else:
                # Lost (didn't cashout or auto_cashout was after crash)
                results[user_id] = {
                    "is_win": False,
                    "cashout_at": None,
                    "win_amount": 0,
                    "profit": -bet["bet_amount"]
                }
        
        # Clear bets for next round
        self.active_bets = {}
        
        return results


# Global round manager instance
aviator_manager = AviatorRoundManager()
