import random
import hashlib
from datetime import datetime
from typing import List, Dict, Tuple, Set
import logging

logger = logging.getLogger(__name__)


class MinesGame:
    """Mines game (5x5 grid with hidden mines)"""
    
    def __init__(self):
        self.grid_size = 5
        self.total_cells = 25
        self.min_mines = 3
        self.max_mines = 5
        
        # Multiplier progression based on safe cells revealed
        self.multiplier_progression = {
            1: 1.10,   # First safe cell
            2: 1.25,
            3: 1.45,
            4: 1.70,
            5: 2.00,
            6: 2.40,
            7: 2.90,
            8: 3.50,
            9: 4.30,
            10: 5.20,
            11: 6.50,
            12: 8.00,
            13: 10.0,
            14: 13.0,
            15: 17.0,
            16: 22.0,
            17: 30.0,
            18: 40.0,
            19: 55.0,
            20: 75.0,
            21: 100.0,
            22: 150.0  # Maximum (25 - 3 mines)
        }
    
    def generate_mines_positions(
        self,
        server_seed: str,
        client_seed: str,
        nonce: int,
        num_mines: int = 3
    ) -> Set[Tuple[int, int]]:
        """
        Generate positions of mines using provably fair algorithm
        Returns set of (row, col) tuples
        """
        # Validate mine count
        if not (self.min_mines <= num_mines <= self.max_mines):
            num_mines = self.min_mines
        
        # Create hash for randomness
        combined = f"{server_seed}:{client_seed}:{nonce}:{num_mines}"
        hash_result = hashlib.sha256(combined.encode()).hexdigest()
        
        # Use hash to seed random
        random.seed(int(hash_result[:16], 16))
        
        # Generate all possible positions
        all_positions = [
            (row, col)
            for row in range(self.grid_size)
            for col in range(self.grid_size)
        ]
        
        # Randomly select mine positions
        mine_positions = set(random.sample(all_positions, num_mines))
        
        # Reset random seed
        random.seed()
        
        return mine_positions
    
    def create_grid(self, mine_positions: Set[Tuple[int, int]]) -> List[List[str]]:
        """
        Create grid with mines and safe cells
        Returns 5x5 grid
        """
        grid = []
        for row in range(self.grid_size):
            row_data = []
            for col in range(self.grid_size):
                if (row, col) in mine_positions:
                    row_data.append("💣")  # Mine
                else:
                    row_data.append("💎")  # Safe (diamond)
            grid.append(row_data)
        return grid
    
    def get_current_multiplier(self, safe_cells_revealed: int) -> float:
        """Get current multiplier based on safe cells revealed"""
        return self.multiplier_progression.get(safe_cells_revealed, 1.0)
    
    def reveal_cell(
        self,
        mine_positions: Set[Tuple[int, int]],
        revealed_cells: Set[Tuple[int, int]],
        cell: Tuple[int, int]
    ) -> Dict:
        """
        Reveal a cell
        Returns result (safe or mine)
        """
        row, col = cell
        
        # Validate cell
        if not (0 <= row < self.grid_size and 0 <= col < self.grid_size):
            raise ValueError("Invalid cell position")
        
        # Check if already revealed
        if cell in revealed_cells:
            raise ValueError("Cell already revealed")
        
        # Check if it's a mine
        is_mine = cell in mine_positions
        
        # Update revealed cells
        revealed_cells.add(cell)
        safe_cells_count = len(revealed_cells) - (1 if is_mine else 0)
        
        result = {
            "cell": cell,
            "is_mine": is_mine,
            "symbol": "💣" if is_mine else "💎",
            "safe_cells_revealed": safe_cells_count,
            "current_multiplier": self.get_current_multiplier(safe_cells_count) if not is_mine else 0,
            "game_over": is_mine
        }
        
        return result
    
    def play_round(
        self,
        bet_amount: float,
        server_seed: str,
        client_seed: str,
        nonce: int,
        num_mines: int = 3,
        revealed_positions: List[Tuple[int, int]] = None
    ) -> Dict:
        """
        Play a complete round
        revealed_positions: List of cells revealed by player
        """
        # Generate mine positions
        mine_positions = self.generate_mines_positions(
            server_seed, client_seed, nonce, num_mines
        )
        
        # Create grid
        grid = self.create_grid(mine_positions)
        
        # Track revealed cells
        revealed_cells = set()
        game_over = False
        hit_mine = False
        safe_cells_revealed = 0
        
        # Process revealed positions
        if revealed_positions:
            for cell in revealed_positions:
                if cell in mine_positions:
                    hit_mine = True
                    game_over = True
                    break
                revealed_cells.add(cell)
                safe_cells_revealed += 1
        
        # Calculate final multiplier and win amount
        if hit_mine:
            final_multiplier = 0.0
            win_amount = 0.0
            is_win = False
        else:
            final_multiplier = self.get_current_multiplier(safe_cells_revealed)
            win_amount = bet_amount * final_multiplier
            is_win = safe_cells_revealed > 0
        
        profit = win_amount - bet_amount
        
        # Generate result hash
        result_hash = hashlib.sha256(
            f"{server_seed}:{client_seed}:{nonce}:{mine_positions}".encode()
        ).hexdigest()
        
        game_result = {
            "grid": grid,
            "mine_positions": list(mine_positions),
            "revealed_cells": list(revealed_cells),
            "safe_cells_revealed": safe_cells_revealed,
            "hit_mine": hit_mine,
            "is_win": is_win,
            "multiplier": final_multiplier,
            "bet_amount": bet_amount,
            "win_amount": win_amount,
            "profit": profit,
            "game_over": game_over,
            "server_seed": server_seed,
            "client_seed": client_seed,
            "nonce": nonce,
            "result_hash": result_hash,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(
            f"💣 Mines: {safe_cells_revealed} safe cells, "
            f"{final_multiplier}x = {win_amount} (Mine: {hit_mine})"
        )
        
        return game_result
    
    def apply_manipulation(
        self,
        mine_positions: Set[Tuple[int, int]],
        target_win_percentage: float,
        next_reveal: Tuple[int, int]
    ) -> Set[Tuple[int, int]]:
        """
        Apply admin manipulation to mine positions
        target_win_percentage: 0-100 (percentage chance player should win)
        next_reveal: Next cell player will reveal
        """
        random_chance = random.random() * 100
        
        # Make a copy
        new_positions = mine_positions.copy()
        
        if random_chance < target_win_percentage:
            # Player should win - remove mine from next reveal if present
            if next_reveal in new_positions:
                new_positions.remove(next_reveal)
                
                # Place mine elsewhere
                all_positions = [
                    (row, col)
                    for row in range(self.grid_size)
                    for col in range(self.grid_size)
                ]
                available = [p for p in all_positions if p not in new_positions and p != next_reveal]
                
                if available:
                    new_mine = random.choice(available)
                    new_positions.add(new_mine)
                    logger.info(f"🎯 Manipulation: WIN - moved mine from {next_reveal} to {new_mine}")
        else:
            # Player should lose - place mine at next reveal
            if next_reveal not in new_positions and len(new_positions) < self.total_cells:
                # Remove a random mine
                if new_positions:
                    removed_mine = random.choice(list(new_positions))
                    new_positions.remove(removed_mine)
                
                # Add mine at next reveal
                new_positions.add(next_reveal)
                logger.info(f"🎯 Manipulation: LOSS - placed mine at {next_reveal}")
        
        return new_positions
    
    def get_grid_display(self, grid: List[List[str]], revealed: Set[Tuple[int, int]]) -> str:
        """
        Get visual representation of grid
        Shows revealed cells, hides others
        """
        display = ""
        for row_idx, row in enumerate(grid):
            row_str = ""
            for col_idx, cell in enumerate(row):
                if (row_idx, col_idx) in revealed:
                    row_str += f" {cell} "
                else:
                    row_str += " ❓ "
            display += f"|{row_str}|\n"
        return display
    
    def verify_result(
        self,
        server_seed: str,
        client_seed: str,
        nonce: int,
        num_mines: int,
        claimed_positions: Set[Tuple[int, int]]
    ) -> bool:
        """Verify that mine positions match seeds"""
        calculated_positions = self.generate_mines_positions(
            server_seed, client_seed, nonce, num_mines
        )
        return calculated_positions == claimed_positions
    
    def get_max_profit(self, bet_amount: float, num_mines: int) -> float:
        """Calculate maximum possible profit"""
        max_safe_cells = self.total_cells - num_mines
        max_multiplier = self.multiplier_progression.get(max_safe_cells, 1.0)
        return bet_amount * max_multiplier - bet_amount


class MinesGameSession:
    """
    Manages an active Mines game session for a player
    Tracks state across multiple reveals
    """
    
    def __init__(
        self,
        bet_amount: float,
        server_seed: str,
        client_seed: str,
        nonce: int,
        num_mines: int = 3
    ):
        self.game = MinesGame()
        self.bet_amount = bet_amount
        self.server_seed = server_seed
        self.client_seed = client_seed
        self.nonce = nonce
        self.num_mines = num_mines
        
        # Generate mine positions
        self.mine_positions = self.game.generate_mines_positions(
            server_seed, client_seed, nonce, num_mines
        )
        
        # Track state
        self.revealed_cells: Set[Tuple[int, int]] = set()
        self.game_active = True
        self.hit_mine = False
    
    def reveal(self, cell: Tuple[int, int]) -> Dict:
        """Reveal a cell in the active game"""
        if not self.game_active:
            raise ValueError("Game is not active")
        
        result = self.game.reveal_cell(
            self.mine_positions,
            self.revealed_cells,
            cell
        )
        
        if result["is_mine"]:
            self.game_active = False
            self.hit_mine = True
        
        return result
    
    def cashout(self) -> Dict:
        """Cash out current game"""
        if not self.game_active:
            raise ValueError("Game is not active")
        
        safe_cells = len(self.revealed_cells)
        multiplier = self.game.get_current_multiplier(safe_cells)
        win_amount = self.bet_amount * multiplier
        
        self.game_active = False
        
        return {
            "cashed_out": True,
            "safe_cells_revealed": safe_cells,
            "multiplier": multiplier,
            "win_amount": win_amount,
            "profit": win_amount - self.bet_amount
        }


# Global game instance
mines_game = MinesGame()
