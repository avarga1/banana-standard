"""
🌐 BAN PEERS
━━━━━━━━━━━━

Peer list management. Each node knows ~8 peers.
Peers are persisted to disk between restarts.

Bootstrap nodes are always-on VPS instances used only for initial
peer introduction. Once you have peers, you don't need them.
Like asking a stranger on the street for directions — helpful once,
not a dependency.
"""

import json
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional


# ─────────────────────────────────────────────────────────────────────────────
# Bootstrap nodes
# Will be real IPs once we have VPS instances running.
# Anyone can run a bootstrap node — just add to this list via PR.
# ─────────────────────────────────────────────────────────────────────────────

BOOTSTRAP_NODES: list[dict] = [
    # {"host": "ban1.example.com", "port": 6969},
    # {"host": "ban2.example.com", "port": 6969},
]


@dataclass
class Peer:
    host: str
    port: int
    last_seen: float = 0.0
    last_height: int = 0       # Chain height last reported
    is_bootstrap: bool = False
    failures: int = 0          # Consecutive connection failures

    @property
    def address(self) -> str:
        return f"{self.host}:{self.port}"

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def is_stale(self) -> bool:
        """No contact in 10 minutes."""
        return time.time() - self.last_seen > 600

    @property
    def is_reliable(self) -> bool:
        return self.failures < 3

    def mark_seen(self, height: int = 0) -> None:
        self.last_seen = time.time()
        self.last_height = height
        self.failures = 0

    def mark_failed(self) -> None:
        self.failures += 1

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Peer":
        return cls(**d)


class PeerList:
    """
    Manages the node's known peers.

    Persists to ~/.ban/peers.json between restarts.
    Caps at MAX_PEERS to keep the gossip fan-out bounded.
    """

    MAX_PEERS = 25
    GOSSIP_FANOUT = 8   # How many peers to gossip to at once

    def __init__(self, peers_path: Optional[str] = None) -> None:
        self._path = Path(peers_path or Path.home() / ".ban" / "peers.json")
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._peers: dict[str, Peer] = {}
        self._load()
        self._seed_bootstraps()

    # ── Public interface ─────────────────────────────────────────────────────

    def add(self, host: str, port: int, is_bootstrap: bool = False) -> Peer:
        key = f"{host}:{port}"
        if key not in self._peers:
            self._peers[key] = Peer(host=host, port=port, is_bootstrap=is_bootstrap)
            self._save()
        return self._peers[key]

    def remove(self, host: str, port: int) -> None:
        key = f"{host}:{port}"
        self._peers.pop(key, None)
        self._save()

    def mark_seen(self, host: str, port: int, height: int = 0) -> None:
        key = f"{host}:{port}"
        if key in self._peers:
            self._peers[key].mark_seen(height)
            self._save()

    def mark_failed(self, host: str, port: int) -> None:
        key = f"{host}:{port}"
        if key in self._peers:
            self._peers[key].mark_failed()
            # Evict unreliable non-bootstrap peers to make room for better ones
            peer = self._peers[key]
            if not peer.is_bootstrap and peer.failures >= 5:
                del self._peers[key]
            self._save()

    def all(self) -> list[Peer]:
        return list(self._peers.values())

    def reliable(self) -> list[Peer]:
        return [p for p in self._peers.values() if p.is_reliable]

    def gossip_targets(self, exclude_host: Optional[str] = None) -> list[Peer]:
        """Return up to GOSSIP_FANOUT reliable peers, excluding the sender."""
        candidates = [
            p for p in self.reliable()
            if p.host != exclude_host
        ]
        # Prefer peers seen recently and with higher chain height
        candidates.sort(key=lambda p: (p.failures, -p.last_seen))
        return candidates[: self.GOSSIP_FANOUT]

    def best_peer(self) -> Optional[Peer]:
        """Peer with the highest reported chain height (for sync)."""
        reliable = self.reliable()
        if not reliable:
            return None
        return max(reliable, key=lambda p: p.last_height)

    def to_list(self) -> list[dict]:
        """Serializable list for sharing with other peers."""
        return [
            {"host": p.host, "port": p.port}
            for p in self.reliable()
            if not p.is_stale
        ]

    def accept_peers(self, peer_list: list[dict], our_host: str, our_port: int) -> int:
        """
        Accept a list of peers from a remote node.
        Returns number of new peers added.
        """
        added = 0
        for entry in peer_list:
            host = entry.get("host", "")
            port = entry.get("port", 0)
            key = f"{host}:{port}"
            # Don't add ourselves or peers we already know
            if not host or not port:
                continue
            if host == our_host and port == our_port:
                continue
            if key in self._peers:
                continue
            if len(self._peers) >= self.MAX_PEERS:
                break
            self.add(host, port)
            added += 1
        return added

    # ── Persistence ──────────────────────────────────────────────────────────

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            data = json.loads(self._path.read_text())
            for entry in data:
                peer = Peer.from_dict(entry)
                self._peers[peer.address] = peer
        except Exception:
            pass  # Corrupt peers file — start fresh

    def _save(self) -> None:
        try:
            data = [p.to_dict() for p in self._peers.values()]
            self._path.write_text(json.dumps(data, indent=2))
        except Exception:
            pass

    def _seed_bootstraps(self) -> None:
        for node in BOOTSTRAP_NODES:
            self.add(node["host"], node["port"], is_bootstrap=True)
