"""
📡 BAN GOSSIP
━━━━━━━━━━━━━

Peer-to-peer gossip protocol.

Each node:
  1. Receives new blocks and transactions from peers (via API endpoints)
  2. Validates them
  3. Forwards them to its own peers (minus the sender)

Message deduplication prevents infinite loops.
Fan-out is bounded to GOSSIP_FANOUT peers per broadcast.

Transport: simple HTTP POST to each peer's gossip endpoints.
No persistent connections. Stateless. Fire and forget with retries.
"""

import asyncio
import hashlib
import json
import logging
import time
from collections import deque
from typing import Optional

import aiohttp

from .chain import Block, Transaction, Blockchain
from .peers import PeerList

logger = logging.getLogger(__name__)


class GossipClient:
    """
    Handles outbound gossip — broadcasting blocks and transactions to peers,
    and syncing the chain from a better peer on startup.
    """

    SEEN_CAPACITY = 2048      # Max message hashes to remember
    BROADCAST_TIMEOUT = 5.0   # Seconds per peer request
    SYNC_TIMEOUT = 30.0       # Seconds for chain sync

    def __init__(
        self,
        chain: Blockchain,
        peers: PeerList,
        our_host: str = "127.0.0.1",
        our_port: int = 6969,
    ) -> None:
        self.chain = chain
        self.peers = peers
        self.our_host = our_host
        self.our_port = our_port
        self._seen: deque[str] = deque(maxlen=self.SEEN_CAPACITY)

    # ── Broadcast ────────────────────────────────────────────────────────────

    async def broadcast_block(
        self,
        block: Block,
        from_host: Optional[str] = None,
    ) -> int:
        """
        Broadcast a new block to all gossip targets.
        Returns number of peers that accepted it.
        """
        msg_id = _message_id("block", block.hash)
        if msg_id in self._seen:
            return 0
        self._seen.append(msg_id)

        payload = {"block": block.to_dict(), "from_host": self.our_host}
        return await self._fanout("/gossip/block", payload, from_host)

    async def broadcast_transaction(
        self,
        tx: Transaction,
        from_host: Optional[str] = None,
    ) -> int:
        """
        Broadcast a new transaction to all gossip targets.
        Returns number of peers that accepted it.
        """
        msg_id = _message_id("tx", tx.id)
        if msg_id in self._seen:
            return 0
        self._seen.append(msg_id)

        payload = {"transaction": tx.to_dict(), "from_host": self.our_host}
        return await self._fanout("/gossip/transaction", payload, from_host)

    async def announce(self) -> int:
        """Tell peers we exist. Called on startup."""
        payload = {
            "host": self.our_host,
            "port": self.our_port,
            "height": self.chain.height,
        }
        targets = self.peers.gossip_targets()
        if not targets:
            return 0

        async with aiohttp.ClientSession() as session:
            tasks = [
                self._post(session, peer.base_url + "/gossip/announce", payload)
                for peer in targets
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        accepted = sum(1 for r in results if r is True)
        logger.info(f"Announced to {accepted}/{len(targets)} peers")
        return accepted

    # ── Chain sync ───────────────────────────────────────────────────────────

    async def sync(self) -> bool:
        """
        Sync the chain from our best peer.
        Returns True if we updated our chain.
        """
        best = self.peers.best_peer()
        if not best or best.last_height <= self.chain.height:
            return False

        logger.info(
            f"Syncing from {best.address} "
            f"(their height: {best.last_height}, ours: {self.chain.height})"
        )

        try:
            async with aiohttp.ClientSession() as session:
                url = f"{best.base_url}/chain/blocks?from_height={self.chain.height + 1}"
                async with session.get(
                    url, timeout=aiohttp.ClientTimeout(total=self.SYNC_TIMEOUT)
                ) as resp:
                    if resp.status != 200:
                        return False
                    data = await resp.json()

            blocks = [Block.from_dict(b) for b in data.get("blocks", [])]
            if not blocks:
                return False

            added = 0
            for block in blocks:
                ok, reason = self.chain.add_block(block)
                if ok:
                    added += 1
                else:
                    logger.warning(f"Rejected block {block.index}: {reason}")
                    break

            if added:
                logger.info(f"Synced {added} blocks from {best.address}")
                self.peers.mark_seen(best.host, best.port, self.chain.height)
            return added > 0

        except Exception as e:
            logger.warning(f"Sync from {best.address} failed: {e}")
            self.peers.mark_failed(best.host, best.port)
            return False

    async def fetch_peers_from(self, peer_url: str) -> int:
        """Ask a peer for their peer list and absorb any new ones."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    peer_url + "/gossip/peers",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status != 200:
                        return 0
                    data = await resp.json()

            peer_list = data.get("peers", [])
            return self.peers.accept_peers(peer_list, self.our_host, self.our_port)

        except Exception:
            return 0

    # ── Inbound handlers (called by the API server) ───────────────────────────

    async def on_block_received(
        self, block_dict: dict, from_host: Optional[str] = None
    ) -> tuple[bool, str]:
        """
        Handle an inbound block from a peer.
        Validates, adds to chain, and re-broadcasts if accepted.
        """
        try:
            block = Block.from_dict(block_dict)
        except Exception as e:
            return False, f"malformed block: {e}"

        msg_id = _message_id("block", block.hash)
        if msg_id in self._seen:
            return True, "already seen"
        self._seen.append(msg_id)

        ok, reason = self.chain.add_block(block)
        if not ok:
            # Might be a fork or we're behind — trigger sync
            if block.index > self.chain.height + 1:
                asyncio.create_task(self.sync())
            return False, reason

        # Re-broadcast to our peers (minus sender)
        asyncio.create_task(self.broadcast_block(block, from_host=from_host))
        logger.info(f"Accepted block {block.index} ({block.hash[:12]}…)")
        return True, "ok"

    async def on_transaction_received(
        self, tx_dict: dict, from_host: Optional[str] = None
    ) -> tuple[bool, str]:
        """
        Handle an inbound transaction from a peer.
        Validates, adds to mempool, and re-broadcasts if accepted.
        """
        try:
            tx = Transaction.from_dict(tx_dict)
        except Exception as e:
            return False, f"malformed transaction: {e}"

        msg_id = _message_id("tx", tx.id)
        if msg_id in self._seen:
            return True, "already seen"
        self._seen.append(msg_id)

        ok, reason = self.chain.add_transaction(tx)
        if not ok:
            return False, reason

        asyncio.create_task(
            self.broadcast_transaction(tx, from_host=from_host)
        )
        return True, "ok"

    # ── Internal ─────────────────────────────────────────────────────────────

    async def _fanout(
        self,
        endpoint: str,
        payload: dict,
        exclude_host: Optional[str],
    ) -> int:
        targets = self.peers.gossip_targets(exclude_host=exclude_host)
        if not targets:
            return 0

        async with aiohttp.ClientSession() as session:
            tasks = [
                self._post(
                    session,
                    peer.base_url + endpoint,
                    payload,
                    peer_key=(peer.host, peer.port),
                )
                for peer in targets
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        return sum(1 for r in results if r is True)

    async def _post(
        self,
        session: aiohttp.ClientSession,
        url: str,
        payload: dict,
        peer_key: Optional[tuple[str, int]] = None,
    ) -> bool:
        try:
            async with session.post(
                url,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=self.BROADCAST_TIMEOUT),
            ) as resp:
                ok = resp.status == 200
                if peer_key and ok:
                    self.peers.mark_seen(*peer_key)
                elif peer_key and not ok:
                    self.peers.mark_failed(*peer_key)
                return ok
        except Exception:
            if peer_key:
                self.peers.mark_failed(*peer_key)
            return False


def _message_id(kind: str, key: str) -> str:
    """Stable deduplication key for a gossip message."""
    return hashlib.sha256(f"{kind}:{key}".encode()).hexdigest()[:16]
