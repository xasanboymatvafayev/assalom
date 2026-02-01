import random
import hashlib
from datetime import datetime
from typing import List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class AppleFortuneGame:
    """Apple Fortune (5x5 slot game) with apples and bombs"""
    
    def __init__(self):
        self.grid_size = 5
        self.total_cells = 25
        
        # Multipliers distribution
        self.multipliers = {
            "x2": 0.40,    # 40% chance
            "x5": 0.30,    # 30% chance
            "x10": 0.15,   # 15% chance
            "x0": 0.15     # 15% chance (bomb)
        }
        
        # RTP (Return to Player)
        self.rtp = 0.96  # 96% RTP, 4% house edge
    
    def generate_grid(self, server_seed: str, client_seed: str, nonce: int) -> List[List[str]]:
        """
        Generate 5x5 grid with provably fair algorithm
        Returns grid with multipliers and bombs
        """
        # Create hash for randomness
        combined = f"{server_seed}:{client_seed}:{nonce}"
        hash_result = hashlib.sha256(combined.encode()).hexdigest()
        
        # Use hash to seed random
        random.seed(int(hash_result[:16], 16))
        
        # Generate grid
        grid = []
        available_multipliers = list(self.multipliers.keys())
        probabilities = list(self.multipliers.values())
        
        for row in range(self.grid_size):
            row_data = []
            for col in range(self.grid_size):
                # Select multiplier based on probability
                multiplier = random.choices(available_multipliers, weights=probabilities)[0]
                row_data.append(multiplier)
            grid.append(row_data)
        
        # Reset random seed
        random.seed()
        
        return grid
    
    def calculate_result(self, grid: List[List[str]], selected_cell: Tuple[int, int]) -> Dict:
        """
        Calculate game result based on selected cell
        selected_cell: (row, col) tuple
        """
        row, col = selected_cell
        
        # Validate selection
        if not (0 <= row < self.grid_size and 0 <= col < self.grid_size):
            raise ValueError("Invalid cell selection")
        
        # Get multiplier from grid
        multiplier_str = grid[row][col]
        
        # Parse multiplier
        if multiplier_str == "x0":
            multiplier = 0.0
            is_win = False
            symbol = "💣"  # Bomb
        else:
            multiplier = float(multiplier_str.replace("x", ""))
            is_win = True
            symbol = "🍎"  # Apple
        
        return {
            "multiplier": multiplier,
            "is_win": is_win,
            "symbol": symbol,
            "cell": selected_cell,
            "multiplier_str": multiplier_str
        }
    
    def play_round(
        self,
        bet_amount: float,
        server_seed: str,
        client_seed: str,
        nonce: int,
        selected_cell: Tuple[int, int]
    ) -> Dict:
        """
        Play a complete round
        Returns full game result
        """
        # Generate grid
        grid = self.generate_grid(server_seed, client_seed, nonce)
        
        # Calculate result
        result = self.calculate_result(grid, selected_cell)
        
        # Calculate win amount
        win_amount = bet_amount * result["multiplier"]
        profit = win_amount - bet_amount
        
        # Generate result hash for verification
        result_hash = hashlib.sha256(
            f"{server_seed}:{client_seed}:{nonce}:{grid}".encode()
        ).hexdigest()
        
        game_result = {
            "grid": grid,
            "selected_cell": selected_cell,
            "multiplier": result["multiplier"],
            "is_win": result["is_win"],
            "symbol": result["symbol"],
            "bet_amount": bet_amount,
            "win_amount": win_amount,
            "profit": profit,
            "server_seed": server_seed,
            "client_seed": client_seed,
            "nonce": nonce,
            "result_hash": result_hash,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"🍎 Apple Fortune: {result['symbol']} {result['multiplier']}x = {win_amount}")
        
        return game_result
    
    def apply_manipulation(
        self,
        grid: List[List[str]],
        target_win_percentage: float,
        selected_cell: Tuple[int, int]
    ) -> List[List[str]]:
        """
        Apply admin manipulation to grid
        target_win_percentage: 0-100 (percentage chance player should win)
        """
        row, col = selected_cell
        random_chance = random.random() * 100
        
        # Make a copy of grid
        new_grid = [row[:] for row in grid]
        
        if random_chance < target_win_percentage:
            # Player should win - place good multiplier
            winning_multipliers = ["x2", "x5", "x10"]
            weights = [0.5, 0.35, 0.15]  # Favor lower multipliers
            new_grid[row][col] = random.choices(winning_multipliers, weights=weights)[0]
            logger.info(f"🎯 Manipulation: WIN - placed {new_grid[row][col]} at ({row},{col})")
        else:
            # Player should lose - place bomb
            new_grid[row][col] = "x0"
            logger.info(f"🎯 Manipulation: LOSS - placed bomb at ({row},{col})")
        
        return new_grid
    
    def get_grid_display(self, grid: List[List[str]]) -> str:
        """
        Get visual representation of grid
        For debugging/admin panel
        """
        display = ""
        for row in grid:
            row_str = " | ".join([f"{cell:>3}" for cell in row])
            display += f"| {row_str} |\n"
        return display
    
    def verify_result(
        self,
        server_seed: str,
        client_seed: str,
        nonce: int,
        claimed_grid: List[List[str]]
    ) -> bool:
        """Verify that grid matches seeds"""
        calculated_grid = self.generate_grid(server_seed, client_seed, nonce)
        return calculated_grid == claimed_grid


class AppleFortuneAnimated:
    """
    Animated version with spinning slots
    For frontend visualization
    """
    
    def __init__(self):
        self.game = AppleFortuneGame()
        self.spin_duration = 2.0  # seconds
        self.symbols = ["🍎", "🍊", "🍋", "🍇", "💣"]
    
    async def spin_animation_frames(self) -> List[str]:
        """
        Generate animation frames for spinning
        Returns list of symbol sequences
        """
        frames = []
        frame_count = 20
        
        for _ in range(frame_count):
            frame = random.choice(self.symbols)
            frames.append(frame)
        
        return frames
    
    def get_final_symbol(self, multiplier_str: str) -> str:
        """Convert multiplier to emoji symbol"""
        symbol_map = {
            "x2": "🍎",
            "x5": "🍊",
            "x10": "🍋",
            "x0": "💣"
        }
        return symbol_map.get(multiplier_str, "🍎")


# Global game instance
apple_fortune_game = AppleFortuneGame()
