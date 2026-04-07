"""
⛏️ BAN MINER
━━━━━━━━━━━━━

Proof-of-Work mining for BAN.

Not trying to be Bitcoin. Not trying to be XMR.
Just proving you did some work to earn bananas.

The difficulty is intentionally LOW.
We're not trying to waste electricity.
We're trying to distribute bananas fairly.

Philosophy:
- Mining = Contributing compute = Earning BAN
- No identity required
- Device does work, device gets BAN
- That's it.
"""

import hashlib
import time
import random
import threading
from dataclasses import dataclass, field
from typing import Optional, Callable
from datetime import datetime


@dataclass
class MiningResult:
    """Result of a successful mine."""
    nonce: int
    hash: str
    ban_earned: float
    difficulty: int
    time_taken: float
    timestamp: float = field(default_factory=time.time)
    
    def to_dict(self) -> dict:
        return {
            "nonce": self.nonce,
            "hash": self.hash,
            "ban_earned": self.ban_earned,
            "difficulty": self.difficulty,
            "time_taken": self.time_taken,
            "timestamp": self.timestamp,
            "human_time": datetime.fromtimestamp(self.timestamp).isoformat(),
        }


class BananaMiner:
    """
    🍌 The Banana Miner
    
    A simple proof-of-work miner that earns BAN.
    
    How it works:
    1. Take a random challenge
    2. Find a nonce that makes hash(challenge + nonce) start with N zeros
    3. Earn BAN based on difficulty
    
    The harder the work, the more BAN.
    But we keep it easy because we're not trying to boil the ocean.
    """
    
    # Base difficulty (number of leading zeros required)
    # 2 = easy, 3 = medium, 4 = harder
    BASE_DIFFICULTY = 2
    
    # BAN reward per successful mine
    # This is intentionally small - you earn by doing work, not hoarding
    BASE_REWARD = 0.1  # 0.1 BAN per mine
    
    # Difficulty multiplier for reward
    # Higher difficulty = more BAN
    DIFFICULTY_MULTIPLIER = 1.5
    
    def __init__(self, device_id: Optional[str] = None):
        """
        Initialize the miner.
        
        device_id: Optional device identifier (not for identity, just for tracking)
                   If not provided, generates a random one
        """
        self.device_id = device_id or self._generate_device_id()
        self.total_mined = 0.0
        self.total_hashes = 0
        self.is_mining = False
        self._mining_thread: Optional[threading.Thread] = None
        self._stop_flag = threading.Event()
        
        # Callbacks
        self.on_mine: Optional[Callable[[MiningResult], None]] = None
        self.on_hash: Optional[Callable[[int], None]] = None  # Called every N hashes
    
    def _generate_device_id(self) -> str:
        """Generate a random device ID."""
        return hashlib.sha256(
            f"{time.time()}{random.random()}".encode()
        ).hexdigest()[:16]
    
    def _generate_challenge(self) -> str:
        """Generate a mining challenge."""
        data = f"{self.device_id}{time.time()}{random.random()}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    def _check_hash(self, hash_result: str, difficulty: int) -> bool:
        """Check if hash meets difficulty requirement."""
        target = "0" * difficulty
        return hash_result.startswith(target)
    
    def _calculate_reward(self, difficulty: int) -> float:
        """Calculate BAN reward based on difficulty."""
        return self.BASE_REWARD * (self.DIFFICULTY_MULTIPLIER ** (difficulty - self.BASE_DIFFICULTY))
    
    def mine_once(self, difficulty: Optional[int] = None) -> MiningResult:
        """
        Mine a single block.
        
        This is synchronous and will block until a valid hash is found.
        """
        difficulty = difficulty or self.BASE_DIFFICULTY
        challenge = self._generate_challenge()
        
        start_time = time.time()
        nonce = 0
        
        while True:
            # Compute hash
            data = f"{challenge}{nonce}"
            hash_result = hashlib.sha256(data.encode()).hexdigest()
            self.total_hashes += 1
            
            # Check if valid
            if self._check_hash(hash_result, difficulty):
                time_taken = time.time() - start_time
                reward = self._calculate_reward(difficulty)
                self.total_mined += reward
                
                return MiningResult(
                    nonce=nonce,
                    hash=hash_result,
                    ban_earned=reward,
                    difficulty=difficulty,
                    time_taken=time_taken,
                )
            
            nonce += 1
            
            # Callback for progress (every 10000 hashes)
            if self.on_hash and nonce % 10000 == 0:
                self.on_hash(nonce)
    
    def start_mining(self, difficulty: Optional[int] = None):
        """Start continuous mining in a background thread."""
        if self.is_mining:
            return
        
        self.is_mining = True
        self._stop_flag.clear()
        
        def mine_loop():
            while not self._stop_flag.is_set():
                result = self.mine_once(difficulty)
                if self.on_mine:
                    self.on_mine(result)
                # Small sleep to prevent CPU hogging
                time.sleep(0.01)
            self.is_mining = False
        
        self._mining_thread = threading.Thread(target=mine_loop, daemon=True)
        self._mining_thread.start()
    
    def stop_mining(self):
        """Stop mining."""
        self._stop_flag.set()
        if self._mining_thread:
            self._mining_thread.join(timeout=2.0)
        self.is_mining = False
    
    def get_stats(self) -> dict:
        """Get mining statistics."""
        return {
            "device_id": self.device_id,
            "total_mined": self.total_mined,
            "total_hashes": self.total_hashes,
            "is_mining": self.is_mining,
            "hash_rate": self._estimate_hash_rate(),
        }
    
    def _estimate_hash_rate(self) -> float:
        """Estimate current hash rate (hashes per second)."""
        # Simple benchmark
        start = time.time()
        for i in range(1000):
            hashlib.sha256(f"test{i}".encode()).hexdigest()
        elapsed = time.time() - start
        return 1000 / elapsed if elapsed > 0 else 0


# Convenience function
def mine_bananas(count: int = 1, difficulty: int = 2) -> list[MiningResult]:
    """Mine some bananas!"""
    miner = BananaMiner()
    results = []
    for _ in range(count):
        result = miner.mine_once(difficulty)
        results.append(result)
        print(f"🍌 Mined {result.ban_earned:.2f} BAN in {result.time_taken:.2f}s")
    return results


if __name__ == "__main__":
    # Demo
    print("🍌 Starting BAN miner...")
    miner = BananaMiner()
    
    def on_mine(result: MiningResult):
        print(f"⛏️ Mined! {result.ban_earned:.2f} BAN | Hash: {result.hash[:16]}... | Time: {result.time_taken:.2f}s")
    
    miner.on_mine = on_mine
    
    # Mine 5 bananas
    for i in range(5):
        result = miner.mine_once()
    
    print(f"\n📊 Stats: {miner.get_stats()}")
    print(f"🍌 Total mined: {miner.total_mined:.2f} BAN")



















