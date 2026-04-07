"""
⛓️ BAN CHAIN
━━━━━━━━━━━━

The shared ledger. Every node holds a full copy.
Truth = longest valid chain.

Design:
- Account model (not UTXO) for simplicity in v0.2
- SHA-256 proof-of-work
- ECDSA signatures on all transfers (SECP256k1)
- Coinbase transactions for mining rewards (unsigned)
- Genesis block bootstraps the founder allocation
"""

import hashlib
import json
import time
from dataclasses import dataclass, field, asdict
from typing import Optional

from ecdsa import VerifyingKey, SECP256k1, BadSignatureError

from .genesis import (
    FOUNDER_ADDRESS,
    GENESIS_ALLOCATION,
    INITIAL_BLOCK_REWARD,
    HALVING_INTERVAL,
    GENESIS_TIMESTAMP,
)


# ─────────────────────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Transaction:
    """
    A signed transfer between two addresses, or a coinbase reward.

    Coinbase transactions (from_address=None) are created by miners.
    All other transactions require a valid ECDSA signature.
    """
    id: str
    from_address: Optional[str]   # None = coinbase (mining reward)
    to_address: str
    amount: float
    timestamp: float
    memo: str = ""
    signature: str = ""           # ECDSA hex — empty for coinbase
    public_key: str = ""          # Sender's full public key for verification

    @property
    def is_coinbase(self) -> bool:
        return self.from_address is None

    def signing_payload(self) -> bytes:
        """Canonical bytes that were signed. Must match wallet.py."""
        data = {
            "id": self.id,
            "from": self.from_address,
            "to": self.to_address,
            "amount": self.amount,
            "timestamp": self.timestamp,
            "memo": self.memo,
        }
        return json.dumps(data, sort_keys=True).encode()

    def verify_signature(self) -> bool:
        """Return True if the signature is valid for this transaction."""
        if self.is_coinbase:
            return True
        try:
            vk = VerifyingKey.from_string(
                bytes.fromhex(self.public_key), curve=SECP256k1
            )
            return vk.verify(
                bytes.fromhex(self.signature),
                self.signing_payload(),
            )
        except (BadSignatureError, Exception):
            return False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Transaction":
        return cls(**d)


@dataclass
class Block:
    """
    A block in the BAN chain.

    hash is computed from all other fields — do not set manually,
    call compute_hash() after construction.
    """
    index: int
    timestamp: float
    transactions: list[Transaction]
    previous_hash: str
    nonce: int
    miner: str       # Address that mined this block (receives reward)
    hash: str = ""

    def compute_hash(self) -> str:
        content = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": [t.to_dict() for t in self.transactions],
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "miner": self.miner,
        }, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()

    def set_hash(self) -> None:
        self.hash = self.compute_hash()

    def to_dict(self) -> dict:
        d = asdict(self)
        d["transactions"] = [t.to_dict() for t in self.transactions]
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Block":
        txs = [Transaction.from_dict(t) for t in d.pop("transactions")]
        return cls(transactions=txs, **d)


# ─────────────────────────────────────────────────────────────────────────────
# Blockchain
# ─────────────────────────────────────────────────────────────────────────────

class Blockchain:
    """
    The BAN shared ledger.

    Holds the full chain and a mempool of pending transactions.
    All mutations go through add_block() or add_transaction().
    """

    BASE_DIFFICULTY = 2       # Leading zeros required for PoW
    TARGET_BLOCK_TIME = 60.0  # Seconds between blocks (target)
    RETARGET_INTERVAL = 2016  # Blocks between difficulty adjustments

    def __init__(self) -> None:
        self.chain: list[Block] = []
        self.mempool: list[Transaction] = []
        self._seen_tx_ids: set[str] = set()
        self._difficulty = self.BASE_DIFFICULTY

        self._init_genesis()

    # ── Genesis ──────────────────────────────────────────────────────────────

    def _init_genesis(self) -> None:
        if FOUNDER_ADDRESS == "GENESIS_PENDING":
            # Dev/testnet: no pre-mine
            genesis_txs: list[Transaction] = []
        else:
            genesis_txs = [Transaction(
                id="genesis-founder",
                from_address=None,
                to_address=FOUNDER_ADDRESS,
                amount=float(GENESIS_ALLOCATION),
                timestamp=GENESIS_TIMESTAMP or time.time(),
                memo="The Banana Standard genesis allocation",
            )]

        genesis = Block(
            index=0,
            timestamp=GENESIS_TIMESTAMP or time.time(),
            transactions=genesis_txs,
            previous_hash="0" * 64,
            nonce=0,
            miner="genesis",
        )
        genesis.set_hash()
        self.chain.append(genesis)

    # ── Chain state ──────────────────────────────────────────────────────────

    @property
    def height(self) -> int:
        return len(self.chain) - 1

    @property
    def last_block(self) -> Block:
        return self.chain[-1]

    @property
    def difficulty(self) -> int:
        return self._difficulty

    def get_balance(self, address: str) -> float:
        balance = 0.0
        for block in self.chain:
            for tx in block.transactions:
                if tx.to_address == address:
                    balance += tx.amount
                if tx.from_address == address:
                    balance -= tx.amount
        return round(balance, 8)

    def block_reward(self, height: int) -> float:
        halvings = height // HALVING_INTERVAL
        reward = INITIAL_BLOCK_REWARD / (2 ** halvings)
        return round(reward, 8)

    # ── Validation ───────────────────────────────────────────────────────────

    def is_valid_block(self, block: Block, previous_block: Block) -> tuple[bool, str]:
        if block.index != previous_block.index + 1:
            return False, "wrong index"
        if block.previous_hash != previous_block.hash:
            return False, "previous hash mismatch"
        if block.compute_hash() != block.hash:
            return False, "hash invalid"
        if not block.hash.startswith("0" * self._difficulty):
            return False, "insufficient proof-of-work"

        # Validate transactions
        temp_balances: dict[str, float] = {}
        for tx in block.transactions:
            if tx.is_coinbase:
                expected = self.block_reward(block.index)
                if round(tx.amount, 8) != expected:
                    return False, f"bad coinbase amount: {tx.amount} != {expected}"
                continue
            if not tx.verify_signature():
                return False, f"invalid signature on tx {tx.id}"

            # Check sender has funds (chain balance + prior txs in this block)
            sender = tx.from_address
            if sender not in temp_balances:
                temp_balances[sender] = self.get_balance(sender)
            if temp_balances[sender] < tx.amount:
                return False, f"insufficient balance for {sender}"
            temp_balances[sender] -= tx.amount

        return True, "ok"

    def is_valid_chain(self, chain: list[Block]) -> bool:
        for i in range(1, len(chain)):
            ok, reason = self.is_valid_block(chain[i], chain[i - 1])
            if not ok:
                return False
        return True

    # ── Mutations ────────────────────────────────────────────────────────────

    def add_block(self, block: Block) -> tuple[bool, str]:
        """Validate and append a block. Returns (success, reason)."""
        ok, reason = self.is_valid_block(block, self.last_block)
        if not ok:
            return False, reason

        self.chain.append(block)
        # Remove included transactions from mempool
        included = {tx.id for tx in block.transactions}
        self.mempool = [tx for tx in self.mempool if tx.id not in included]
        self._seen_tx_ids.update(included)
        self._maybe_retarget()
        return True, "ok"

    def add_transaction(self, tx: Transaction) -> tuple[bool, str]:
        """Validate and add a transaction to the mempool."""
        if tx.id in self._seen_tx_ids:
            return False, "already seen"
        if any(t.id == tx.id for t in self.mempool):
            return False, "already in mempool"
        if not tx.verify_signature():
            return False, "invalid signature"
        if tx.amount <= 0:
            return False, "amount must be positive"

        balance = self.get_balance(tx.from_address)
        if balance < tx.amount:
            return False, "insufficient balance"

        self.mempool.append(tx)
        return True, "ok"

    def replace_chain(self, new_chain: list[Block]) -> bool:
        """Replace our chain if the new one is longer and valid."""
        if len(new_chain) <= len(self.chain):
            return False
        if not self.is_valid_chain(new_chain):
            return False
        self.chain = new_chain
        return True

    # ── Mining support ───────────────────────────────────────────────────────

    def build_candidate_block(self, miner_address: str) -> Block:
        """Build a block ready for mining (no nonce/hash set yet)."""
        coinbase = Transaction(
            id=f"coinbase-{self.height + 1}-{miner_address}",
            from_address=None,
            to_address=miner_address,
            amount=self.block_reward(self.height + 1),
            timestamp=time.time(),
        )
        txs = [coinbase] + self.mempool[:50]  # Max 50 txs per block
        return Block(
            index=self.height + 1,
            timestamp=time.time(),
            transactions=txs,
            previous_hash=self.last_block.hash,
            nonce=0,
            miner=miner_address,
        )

    # ── Serialization ────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "chain": [b.to_dict() for b in self.chain],
            "height": self.height,
            "difficulty": self._difficulty,
        }

    def blocks_from(self, height: int) -> list[Block]:
        """Return all blocks from a given height (for sync)."""
        return self.chain[height:]

    # ── Internal ─────────────────────────────────────────────────────────────

    def _maybe_retarget(self) -> None:
        """Adjust difficulty every RETARGET_INTERVAL blocks."""
        if self.height % self.RETARGET_INTERVAL != 0 or self.height == 0:
            return

        window = self.chain[-self.RETARGET_INTERVAL:]
        elapsed = window[-1].timestamp - window[0].timestamp
        expected = self.TARGET_BLOCK_TIME * self.RETARGET_INTERVAL

        ratio = elapsed / expected
        ratio = max(0.25, min(4.0, ratio))  # Clamp to 4x adjustment

        new_diff = max(1, round(self._difficulty / ratio))
        if new_diff != self._difficulty:
            self._difficulty = new_diff
