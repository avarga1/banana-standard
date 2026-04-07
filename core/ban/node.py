"""
🍌 BAN NODE
━━━━━━━━━━━

The full node. Wires everything together.

  chain    — the shared ledger
  wallet   — your local keys and balance view
  miner    — proof-of-work engine
  peers    — known peer list
  gossip   — broadcast and sync client

One Node instance per process. The API server holds a reference to it.
"""

import asyncio
import logging
import secrets
import time
from typing import Optional, Callable

from .chain import Blockchain, Block, Transaction
from .gossip import GossipClient
from .miner import BananaMiner, MiningResult
from .peers import PeerList
from .wallet import BananaWallet

logger = logging.getLogger(__name__)


class BanNode:
    """
    The BAN full node.

    On startup:
      1. Load wallet (generates keypair if first run)
      2. Load peer list
      3. Announce ourselves to peers
      4. Sync chain from best peer

    While running:
      - Mine blocks on request
      - Accept inbound gossip (blocks, transactions, peers)
      - Re-broadcast valid messages to our peers
    """

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 6969,
        wallet_path: Optional[str] = None,
        peers_path: Optional[str] = None,
    ) -> None:
        self.host = host
        self.port = port

        self.wallet = BananaWallet(wallet_path)
        self.chain = Blockchain()
        self.peers = PeerList(peers_path)
        self.gossip = GossipClient(
            chain=self.chain,
            peers=self.peers,
            our_host=host,
            our_port=port,
        )

        # Mining
        self._miner: Optional[BananaMiner] = None
        self._mining_task: Optional[asyncio.Task] = None
        self.on_block_mined: Optional[Callable[[Block], None]] = None

    # ── Startup ──────────────────────────────────────────────────────────────

    async def start(self) -> None:
        """Called by the API server on startup."""
        logger.info(f"BAN node starting — address: {self.wallet.address}")
        logger.info(f"Chain height: {self.chain.height}")
        logger.info(f"Known peers: {len(self.peers.all())}")

        # Announce ourselves and sync in background
        asyncio.create_task(self._bootstrap())

    async def _bootstrap(self) -> None:
        """Background startup: announce + sync."""
        await asyncio.sleep(1)  # Let the API server fully start first

        # Fetch peers from bootstraps if we have none
        if not self.peers.reliable():
            for peer in self.peers.all():
                added = await self.gossip.fetch_peers_from(peer.base_url)
                if added:
                    logger.info(f"Got {added} peers from {peer.address}")

        await self.gossip.announce()
        await self.gossip.sync()

    # ── Mining ───────────────────────────────────────────────────────────────

    def start_mining(self, difficulty: int = 2) -> None:
        if self._miner and self._miner.is_mining:
            return

        candidate = self.chain.build_candidate_block(self.wallet.address)
        self._miner = BananaMiner(device_id=self.wallet.address)
        self._miner.difficulty = difficulty

        async def _mine_loop() -> None:
            while self._miner and self._miner.is_mining:
                result = await asyncio.get_event_loop().run_in_executor(
                    None, self._miner.mine_candidate, candidate
                )
                if result:
                    await self._on_mined(candidate)
                    # Build next candidate immediately
                    candidate_ref = self.chain.build_candidate_block(
                        self.wallet.address
                    )
                    candidate.__dict__.update(candidate_ref.__dict__)
                await asyncio.sleep(0)

        self._miner.is_mining = True
        self._mining_task = asyncio.create_task(_mine_loop())
        logger.info(f"Mining started (difficulty={difficulty})")

    def stop_mining(self) -> None:
        if self._miner:
            self._miner.is_mining = False
        if self._mining_task:
            self._mining_task.cancel()
            self._mining_task = None
        logger.info("Mining stopped")

    async def mine_once(self, difficulty: int = 2) -> Optional[MiningResult]:
        """Mine a single block synchronously (for manual/testing use)."""
        candidate = self.chain.build_candidate_block(self.wallet.address)
        miner = BananaMiner(device_id=self.wallet.address)
        miner.difficulty = difficulty

        result = await asyncio.get_event_loop().run_in_executor(
            None, miner.mine_candidate, candidate
        )
        if result and candidate.hash:
            await self._on_mined(candidate)
        return result

    async def _on_mined(self, block: Block) -> None:
        """Called when we successfully mine a block."""
        ok, reason = self.chain.add_block(block)
        if not ok:
            logger.warning(f"Mined block rejected by own chain: {reason}")
            return

        # Record reward in local wallet
        coinbase = next((t for t in block.transactions if t.is_coinbase), None)
        if coinbase:
            self.wallet.record_mining(
                amount=coinbase.amount,
                hash=block.hash,
                nonce=block.nonce,
                difficulty=self._miner.difficulty if self._miner else 2,
            )

        logger.info(
            f"Mined block {block.index} — reward: {coinbase.amount if coinbase else 0} BAN"
        )

        # Broadcast to network
        asyncio.create_task(self.gossip.broadcast_block(block))

        if self.on_block_mined:
            self.on_block_mined(block)

    # ── Transfers ────────────────────────────────────────────────────────────

    def create_transfer(
        self, amount: float, memo: str = ""
    ) -> Optional[Transaction]:
        """
        Create a signed transaction and broadcast it to the network.
        Returns the Transaction, or None if balance is insufficient.
        """
        balance = self.chain.get_balance(self.wallet.address)
        if balance < amount:
            return None

        tx_id = secrets.token_hex(16)
        tx = Transaction(
            id=tx_id,
            from_address=self.wallet.address,
            to_address="",   # Filled in by QR recipient
            amount=amount,
            timestamp=time.time(),
            memo=memo,
            public_key=self.wallet.public_key,
        )
        tx.signature = self.wallet.sign(tx.signing_payload())

        # Also broadcast to mempool via gossip
        asyncio.create_task(self.gossip.broadcast_transaction(tx))
        return tx

    # ── Properties ───────────────────────────────────────────────────────────

    @property
    def balance(self) -> float:
        return self.chain.get_balance(self.wallet.address)

    @property
    def address(self) -> str:
        return self.wallet.address

    @property
    def is_mining(self) -> bool:
        return bool(self._miner and self._miner.is_mining)

    @property
    def hash_rate(self) -> int:
        return self._miner.hash_rate if self._miner else 0
