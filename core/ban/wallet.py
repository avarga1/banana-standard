"""
💰 BAN WALLET
━━━━━━━━━━━━━

Local wallet for BAN storage.

No accounts. No identity. No server.
Just a local SQLite database on YOUR device.

Your device, your bananas.

Philosophy:
- Wallet is local only
- No sync to any server
- No identity attached
- Private keys stay on device
- You lose your device, you lose your BAN (like cash)
"""

import os
import sqlite3
import hashlib
import secrets
import time
import json
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from pathlib import Path

# For signing transfers
from ecdsa import SigningKey, VerifyingKey, SECP256k1, BadSignatureError


@dataclass
class WalletKeys:
    """Wallet keypair for signing transfers."""
    private_key: str  # Hex encoded
    public_key: str   # Hex encoded (this is your "address")
    
    @classmethod
    def generate(cls) -> "WalletKeys":
        """Generate a new keypair."""
        sk = SigningKey.generate(curve=SECP256k1)
        vk = sk.get_verifying_key()
        return cls(
            private_key=sk.to_string().hex(),
            public_key=vk.to_string().hex(),
        )
    
    @property
    def address(self) -> str:
        """Short address (first 16 chars of public key hash)."""
        return hashlib.sha256(self.public_key.encode()).hexdigest()[:16]
    
    def sign(self, data: bytes) -> str:
        """Sign data with private key."""
        sk = SigningKey.from_string(bytes.fromhex(self.private_key), curve=SECP256k1)
        signature = sk.sign(data)
        return signature.hex()
    
    def verify(self, data: bytes, signature: str) -> bool:
        """Verify a signature."""
        try:
            vk = VerifyingKey.from_string(bytes.fromhex(self.public_key), curve=SECP256k1)
            vk.verify(bytes.fromhex(signature), data)
            return True
        except BadSignatureError:
            return False


@dataclass
class TransferRecord:
    """A record of a BAN transfer (incoming or outgoing)."""
    id: str
    direction: str  # "in" or "out"
    amount: float
    counterparty: str  # Their public key/address
    timestamp: float
    signature: str
    memo: str = ""
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "direction": self.direction,
            "amount": self.amount,
            "counterparty": self.counterparty,
            "timestamp": self.timestamp,
            "signature": self.signature,
            "memo": self.memo,
            "human_time": datetime.fromtimestamp(self.timestamp).isoformat(),
        }


@dataclass  
class MiningRecord:
    """A record of mined BAN."""
    id: str
    amount: float
    hash: str
    nonce: int
    difficulty: int
    timestamp: float
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "amount": self.amount,
            "hash": self.hash,
            "nonce": self.nonce,
            "difficulty": self.difficulty,
            "timestamp": self.timestamp,
            "human_time": datetime.fromtimestamp(self.timestamp).isoformat(),
        }


class BananaWallet:
    """
    🍌 The Banana Wallet
    
    A local-only wallet for storing and transferring BAN.
    
    Features:
    - Local SQLite storage
    - ECDSA keypair for signing
    - No server sync
    - No identity
    - Pure P2P transfers
    """
    
    def __init__(self, wallet_path: Optional[str] = None):
        """
        Initialize or load a wallet.
        
        wallet_path: Path to the wallet database file.
                     Default: ~/.ban/wallet.db
        """
        if wallet_path is None:
            wallet_dir = Path.home() / ".ban"
            wallet_dir.mkdir(exist_ok=True)
            wallet_path = str(wallet_dir / "wallet.db")
        
        self.wallet_path = wallet_path
        self.conn = sqlite3.connect(wallet_path, check_same_thread=False)
        self._init_db()
        self.keys = self._load_or_create_keys()
    
    def _init_db(self):
        """Initialize database tables."""
        cursor = self.conn.cursor()
        
        # Keys table (only one row)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS keys (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                private_key TEXT NOT NULL,
                public_key TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        
        # Balance (cached, computed from transactions)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS balance (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                amount REAL NOT NULL DEFAULT 0,
                last_updated REAL NOT NULL
            )
        """)
        
        # Mining records
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mining (
                id TEXT PRIMARY KEY,
                amount REAL NOT NULL,
                hash TEXT NOT NULL,
                nonce INTEGER NOT NULL,
                difficulty INTEGER NOT NULL,
                timestamp REAL NOT NULL
            )
        """)
        
        # Transfer records
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transfers (
                id TEXT PRIMARY KEY,
                direction TEXT NOT NULL,
                amount REAL NOT NULL,
                counterparty TEXT NOT NULL,
                timestamp REAL NOT NULL,
                signature TEXT NOT NULL,
                memo TEXT DEFAULT ''
            )
        """)
        
        self.conn.commit()
    
    def _load_or_create_keys(self) -> WalletKeys:
        """Load existing keys or create new ones."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT private_key, public_key FROM keys WHERE id = 1")
        row = cursor.fetchone()
        
        if row:
            return WalletKeys(private_key=row[0], public_key=row[1])
        
        # Generate new keys
        keys = WalletKeys.generate()
        cursor.execute(
            "INSERT INTO keys (id, private_key, public_key, created_at) VALUES (1, ?, ?, ?)",
            (keys.private_key, keys.public_key, time.time())
        )
        
        # Initialize balance
        cursor.execute(
            "INSERT OR REPLACE INTO balance (id, amount, last_updated) VALUES (1, 0, ?)",
            (time.time(),)
        )
        
        self.conn.commit()
        return keys
    
    @property
    def address(self) -> str:
        """Get wallet address."""
        return self.keys.address
    
    @property
    def public_key(self) -> str:
        """Get full public key."""
        return self.keys.public_key
    
    def get_balance(self) -> float:
        """Get current BAN balance."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT amount FROM balance WHERE id = 1")
        row = cursor.fetchone()
        return row[0] if row else 0.0
    
    def _update_balance(self, delta: float):
        """Update balance by delta amount."""
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE balance SET amount = amount + ?, last_updated = ? WHERE id = 1",
            (delta, time.time())
        )
        self.conn.commit()
    
    # ═══════════════════════════════════════════════════════════════════════════
    # MINING
    # ═══════════════════════════════════════════════════════════════════════════
    
    def record_mining(self, amount: float, hash: str, nonce: int, difficulty: int) -> MiningRecord:
        """Record mined BAN."""
        record = MiningRecord(
            id=secrets.token_hex(16),
            amount=amount,
            hash=hash,
            nonce=nonce,
            difficulty=difficulty,
            timestamp=time.time(),
        )
        
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO mining (id, amount, hash, nonce, difficulty, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
            (record.id, record.amount, record.hash, record.nonce, record.difficulty, record.timestamp)
        )
        self._update_balance(amount)
        
        return record
    
    def get_mining_history(self, limit: int = 50) -> List[MiningRecord]:
        """Get mining history."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, amount, hash, nonce, difficulty, timestamp FROM mining ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        return [
            MiningRecord(id=r[0], amount=r[1], hash=r[2], nonce=r[3], difficulty=r[4], timestamp=r[5])
            for r in cursor.fetchall()
        ]
    
    # ═══════════════════════════════════════════════════════════════════════════
    # TRANSFERS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def create_transfer(self, amount: float, memo: str = "") -> dict:
        """
        Create a signed transfer to give BAN to someone.
        
        Returns a transfer payload that can be converted to QR code.
        The recipient scans this and adds it to their wallet.
        """
        if amount <= 0:
            raise ValueError("Amount must be positive")
        
        if amount > self.get_balance():
            raise ValueError(f"Insufficient balance. Have {self.get_balance():.2f}, need {amount:.2f}")
        
        # Create transfer data
        transfer_id = secrets.token_hex(16)
        timestamp = time.time()
        
        # Data to sign
        transfer_data = {
            "id": transfer_id,
            "from": self.public_key,
            "amount": amount,
            "timestamp": timestamp,
            "memo": memo,
        }
        
        # Sign it
        data_bytes = json.dumps(transfer_data, sort_keys=True).encode()
        signature = self.keys.sign(data_bytes)
        
        # Record outgoing transfer
        record = TransferRecord(
            id=transfer_id,
            direction="out",
            amount=amount,
            counterparty="pending",  # Will be updated when claimed
            timestamp=timestamp,
            signature=signature,
            memo=memo,
        )
        
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO transfers (id, direction, amount, counterparty, timestamp, signature, memo) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (record.id, record.direction, record.amount, record.counterparty, record.timestamp, record.signature, record.memo)
        )
        self._update_balance(-amount)
        
        # Return the full payload for QR code
        return {
            **transfer_data,
            "signature": signature,
            "type": "ban_transfer",
            "version": 1,
        }
    
    def receive_transfer(self, transfer_payload: dict) -> TransferRecord:
        """
        Receive BAN from a scanned transfer.
        
        Verifies the signature and adds to wallet.
        """
        # Validate payload
        required = ["id", "from", "amount", "timestamp", "signature"]
        for field in required:
            if field not in transfer_payload:
                raise ValueError(f"Invalid transfer: missing {field}")
        
        # Check if already received
        cursor = self.conn.cursor()
        cursor.execute("SELECT id FROM transfers WHERE id = ?", (transfer_payload["id"],))
        if cursor.fetchone():
            raise ValueError("Transfer already received")
        
        # Verify signature
        sender_pubkey = transfer_payload["from"]
        signature = transfer_payload["signature"]
        
        # Reconstruct signed data
        transfer_data = {
            "id": transfer_payload["id"],
            "from": sender_pubkey,
            "amount": transfer_payload["amount"],
            "timestamp": transfer_payload["timestamp"],
            "memo": transfer_payload.get("memo", ""),
        }
        data_bytes = json.dumps(transfer_data, sort_keys=True).encode()
        
        # Verify
        try:
            vk = VerifyingKey.from_string(bytes.fromhex(sender_pubkey), curve=SECP256k1)
            vk.verify(bytes.fromhex(signature), data_bytes)
        except Exception as e:
            raise ValueError(f"Invalid signature: {e}")
        
        # Record incoming transfer
        record = TransferRecord(
            id=transfer_payload["id"],
            direction="in",
            amount=transfer_payload["amount"],
            counterparty=sender_pubkey[:32] + "...",  # Truncate for display
            timestamp=transfer_payload["timestamp"],
            signature=signature,
            memo=transfer_payload.get("memo", ""),
        )
        
        cursor.execute(
            "INSERT INTO transfers (id, direction, amount, counterparty, timestamp, signature, memo) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (record.id, record.direction, record.amount, record.counterparty, record.timestamp, record.signature, record.memo)
        )
        self._update_balance(record.amount)
        
        return record
    
    def get_transfer_history(self, limit: int = 50) -> List[TransferRecord]:
        """Get transfer history."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, direction, amount, counterparty, timestamp, signature, memo FROM transfers ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        return [
            TransferRecord(id=r[0], direction=r[1], amount=r[2], counterparty=r[3], timestamp=r[4], signature=r[5], memo=r[6])
            for r in cursor.fetchall()
        ]
    
    # ═══════════════════════════════════════════════════════════════════════════
    # STATS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def get_stats(self) -> dict:
        """Get wallet statistics."""
        cursor = self.conn.cursor()
        
        # Total mined
        cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM mining")
        total_mined = cursor.fetchone()[0]
        
        # Total received
        cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transfers WHERE direction = 'in'")
        total_received = cursor.fetchone()[0]
        
        # Total sent
        cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transfers WHERE direction = 'out'")
        total_sent = cursor.fetchone()[0]
        
        # Transaction counts
        cursor.execute("SELECT COUNT(*) FROM mining")
        mining_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM transfers")
        transfer_count = cursor.fetchone()[0]
        
        return {
            "address": self.address,
            "balance": self.get_balance(),
            "total_mined": total_mined,
            "total_received": total_received,
            "total_sent": total_sent,
            "mining_count": mining_count,
            "transfer_count": transfer_count,
        }
    
    def export_wallet(self) -> dict:
        """Export wallet data (for backup)."""
        return {
            "version": 1,
            "type": "ban_wallet_export",
            "address": self.address,
            "public_key": self.public_key,
            # NOTE: Private key NOT included for security
            # User must export separately if they want full backup
            "stats": self.get_stats(),
            "exported_at": datetime.now().isoformat(),
        }
    
    def close(self):
        """Close the wallet database connection."""
        self.conn.close()


if __name__ == "__main__":
    # Demo
    print("🍌 BAN Wallet Demo")
    
    # Create wallet
    wallet = BananaWallet("/tmp/ban_demo_wallet.db")
    print(f"Address: {wallet.address}")
    print(f"Balance: {wallet.get_balance():.2f} BAN")
    
    # Simulate mining
    wallet.record_mining(0.5, "abc123", 12345, 2)
    wallet.record_mining(0.5, "def456", 67890, 2)
    print(f"After mining: {wallet.get_balance():.2f} BAN")
    
    # Create transfer
    transfer = wallet.create_transfer(0.3, "Here's some bananas!")
    print(f"Transfer created: {transfer['id'][:16]}...")
    print(f"After sending: {wallet.get_balance():.2f} BAN")
    
    # Stats
    print(f"\nStats: {wallet.get_stats()}")
    
    wallet.close()



















