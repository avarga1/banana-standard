"""
🍌 BAN - THE UNIFIED INTERFACE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This is the main entry point for BAN.

One class. Does everything.
- Mine BAN
- Send BAN
- Receive BAN
- That's it.

"Simple is beautiful."
"""

import os
from typing import Optional, Callable
from pathlib import Path

from .miner import BananaMiner, MiningResult
from .wallet import BananaWallet, TransferRecord
from .qr import create_qr_string, parse_qr_string, generate_qr_ascii, BanQR


class BAN:
    """
    🍌 BAN - Banana Standard Interface
    
    The only class you need.
    
    Usage:
        ban = BAN()
        
        # Mine some bananas
        ban.start_mining()
        
        # Send bananas
        qr = ban.send(5.0, "Here you go!")
        print(qr)  # Show to recipient
        
        # Receive bananas
        ban.receive(scanned_qr_string)
        
        # Check balance
        print(ban.balance)
    """
    
    def __init__(self, wallet_path: Optional[str] = None):
        """
        Initialize BAN.
        
        wallet_path: Optional custom wallet location.
                     Default: ~/.ban/wallet.db
        """
        self.wallet = BananaWallet(wallet_path)
        self.miner = BananaMiner(device_id=self.wallet.address)
        
        # Wire up miner to wallet
        self.miner.on_mine = self._on_mine
        
        # Callbacks for UI
        self.on_mine: Optional[Callable[[MiningResult], None]] = None
        self.on_balance_change: Optional[Callable[[float], None]] = None
    
    def _on_mine(self, result: MiningResult):
        """Handle successful mining."""
        # Record in wallet
        self.wallet.record_mining(
            amount=result.ban_earned,
            hash=result.hash,
            nonce=result.nonce,
            difficulty=result.difficulty,
        )
        
        # Callback
        if self.on_mine:
            self.on_mine(result)
        if self.on_balance_change:
            self.on_balance_change(self.balance)
    
    # ═══════════════════════════════════════════════════════════════════════════
    # PROPERTIES
    # ═══════════════════════════════════════════════════════════════════════════
    
    @property
    def address(self) -> str:
        """Your BAN address (short form)."""
        return self.wallet.address
    
    @property
    def balance(self) -> float:
        """Current BAN balance."""
        return self.wallet.get_balance()
    
    @property
    def is_mining(self) -> bool:
        """Is mining currently running?"""
        return self.miner.is_mining
    
    # ═══════════════════════════════════════════════════════════════════════════
    # MINING
    # ═══════════════════════════════════════════════════════════════════════════
    
    def start_mining(self, difficulty: int = 2):
        """
        Start mining BAN in the background.
        
        Difficulty:
            2 = Easy (default, ~1-5 seconds per mine)
            3 = Medium (~10-30 seconds)
            4 = Hard (~1-5 minutes)
        """
        self.miner.start_mining(difficulty)
    
    def stop_mining(self):
        """Stop mining."""
        self.miner.stop_mining()
    
    def mine_once(self, difficulty: int = 2) -> MiningResult:
        """Mine a single BAN (blocking)."""
        result = self.miner.mine_once(difficulty)
        self._on_mine(result)
        return result
    
    # ═══════════════════════════════════════════════════════════════════════════
    # SEND
    # ═══════════════════════════════════════════════════════════════════════════
    
    def send(self, amount: float, memo: str = "") -> str:
        """
        Create a transfer to send BAN.
        
        Returns: QR code string to show to recipient.
        
        Raises: ValueError if insufficient balance.
        """
        transfer_data = self.wallet.create_transfer(amount, memo)
        qr_string = create_qr_string(transfer_data)
        
        if self.on_balance_change:
            self.on_balance_change(self.balance)
        
        return qr_string
    
    def send_qr_ascii(self, amount: float, memo: str = "") -> str:
        """
        Create a transfer and return ASCII QR code.
        
        For terminal display.
        """
        transfer_data = self.wallet.create_transfer(amount, memo)
        return generate_qr_ascii(transfer_data)
    
    # ═══════════════════════════════════════════════════════════════════════════
    # RECEIVE
    # ═══════════════════════════════════════════════════════════════════════════
    
    def receive(self, qr_string: str) -> TransferRecord:
        """
        Receive BAN from a scanned QR code.
        
        Returns: The transfer record.
        
        Raises: ValueError if invalid or already received.
        """
        parsed = parse_qr_string(qr_string)
        record = self.wallet.receive_transfer(parsed.transfer_data)
        
        if self.on_balance_change:
            self.on_balance_change(self.balance)
        
        return record
    
    def preview_receive(self, qr_string: str) -> BanQR:
        """
        Preview a QR code without actually receiving.
        
        Use this to show "You're about to receive X BAN" before confirming.
        """
        return parse_qr_string(qr_string)
    
    # ═══════════════════════════════════════════════════════════════════════════
    # HISTORY
    # ═══════════════════════════════════════════════════════════════════════════
    
    def get_history(self, limit: int = 50) -> list:
        """Get combined mining and transfer history."""
        mining = self.wallet.get_mining_history(limit)
        transfers = self.wallet.get_transfer_history(limit)
        
        # Combine and sort by timestamp
        combined = []
        
        for m in mining:
            combined.append({
                "type": "mine",
                "amount": m.amount,
                "timestamp": m.timestamp,
                "details": m.to_dict(),
            })
        
        for t in transfers:
            combined.append({
                "type": "transfer",
                "direction": t.direction,
                "amount": t.amount if t.direction == "in" else -t.amount,
                "timestamp": t.timestamp,
                "details": t.to_dict(),
            })
        
        combined.sort(key=lambda x: x["timestamp"], reverse=True)
        return combined[:limit]
    
    # ═══════════════════════════════════════════════════════════════════════════
    # STATS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def get_stats(self) -> dict:
        """Get wallet and mining statistics."""
        wallet_stats = self.wallet.get_stats()
        mining_stats = self.miner.get_stats()
        
        return {
            **wallet_stats,
            "hash_rate": mining_stats["hash_rate"],
            "total_hashes": mining_stats["total_hashes"],
            "is_mining": mining_stats["is_mining"],
        }
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CLEANUP
    # ═══════════════════════════════════════════════════════════════════════════
    
    def close(self):
        """Clean up resources."""
        self.stop_mining()
        self.wallet.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()
    
    def __repr__(self):
        return f"BAN(address={self.address}, balance={self.balance:.2f})"


# ═══════════════════════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def quick_mine(count: int = 1) -> float:
    """Quick utility to mine some BAN."""
    with BAN() as ban:
        total = 0.0
        for _ in range(count):
            result = ban.mine_once()
            total += result.ban_earned
            print(f"🍌 +{result.ban_earned:.2f} BAN")
        print(f"\nTotal: {total:.2f} BAN | Balance: {ban.balance:.2f} BAN")
        return total


if __name__ == "__main__":
    print("🍌 BAN - The Banana Standard\n")
    
    with BAN() as ban:
        print(f"Address: {ban.address}")
        print(f"Balance: {ban.balance:.2f} BAN")
        
        # Mine a little
        print("\n⛏️ Mining...")
        for _ in range(3):
            result = ban.mine_once()
            print(f"   +{result.ban_earned:.2f} BAN ({result.time_taken:.2f}s)")
        
        print(f"\n📊 Balance: {ban.balance:.2f} BAN")
        print(f"📈 Stats: {ban.get_stats()}")



















