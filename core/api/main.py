"""
🍌 BAN API
━━━━━━━━━━

FastAPI node server. Two jobs:

  1. LOCAL interface — Flutter app talks to this for wallet/mining/send/receive
  2. GOSSIP server   — Peers talk to this to broadcast blocks and transactions

Run:
    python -m api.main
    uvicorn api.main:app --host 0.0.0.0 --port 6969
"""

import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ban.node import BanNode

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────

node = BanNode()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await node.start()
    yield


app = FastAPI(title="BAN Node", version="0.2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ─────────────────────────────────────────────────────────────────────────────
# Models
# ─────────────────────────────────────────────────────────────────────────────

class MineRequest(BaseModel):
    difficulty: int = 2

class SendRequest(BaseModel):
    amount: float
    memo: str = ""

class ReceiveRequest(BaseModel):
    qr_data: str

class GossipBlockRequest(BaseModel):
    block: dict
    from_host: Optional[str] = None

class GossipTxRequest(BaseModel):
    transaction: dict
    from_host: Optional[str] = None

class AnnounceRequest(BaseModel):
    host: str
    port: int
    height: int = 0

class AddPeerRequest(BaseModel):
    host: str
    port: int


# ─────────────────────────────────────────────────────────────────────────────
# Health
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "name": "BAN",
        "tagline": "The Banana Standard",
        "philosophy": "1 BAN = 1 🍌 (forever)",
        "address": node.address,
        "height": node.chain.height,
        "peers": len(node.peers.reliable()),
    }


@app.get("/health")
def health():
    return {"ok": True, "height": node.chain.height, "address": node.address}


# ─────────────────────────────────────────────────────────────────────────────
# Wallet
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/wallet")
def wallet():
    return {
        "address": node.address,
        "balance": node.balance,
        "stats": node.wallet.get_stats(),
    }

@app.get("/balance")
def balance():
    return {"balance": node.balance, "address": node.address}

@app.get("/history")
def history(limit: int = 20):
    return {"history": node.wallet.get_history(limit=limit)}


# ─────────────────────────────────────────────────────────────────────────────
# Mining
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/mining/start")
def mining_start(req: MineRequest):
    node.start_mining(difficulty=req.difficulty)
    return {"ok": True, "is_mining": True, "difficulty": req.difficulty}

@app.post("/mining/stop")
def mining_stop():
    node.stop_mining()
    return {"ok": True, "is_mining": False, "balance": node.balance}

@app.post("/mining/once")
async def mining_once(req: MineRequest):
    result = await node.mine_once(difficulty=req.difficulty)
    if not result:
        raise HTTPException(500, "Mining failed")
    return {
        "ok": True,
        "ban_earned": result.ban_earned,
        "hash": result.hash,
        "nonce": result.nonce,
        "time_taken": result.time_taken,
        "balance": node.balance,
    }

@app.get("/mining/status")
def mining_status():
    return {
        "is_mining": node.is_mining,
        "hash_rate": node.hash_rate,
        "difficulty": node.chain.difficulty,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Send / Receive
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/send")
def send(req: SendRequest):
    if req.amount <= 0:
        raise HTTPException(400, "Amount must be positive")
    if node.balance < req.amount:
        raise HTTPException(400, f"Insufficient balance: {node.balance:.4f} BAN")

    tx = node.create_transfer(amount=req.amount, memo=req.memo)
    if not tx:
        raise HTTPException(400, "Transfer creation failed")

    from ban.qr import create_qr_string
    qr_data = create_qr_string(
        tx_id=tx.id,
        from_address=tx.from_address,
        amount=tx.amount,
        timestamp=tx.timestamp,
        memo=tx.memo,
        signature=tx.signature,
        public_key=tx.public_key,
    )
    return {"success": True, "qr_data": qr_data, "new_balance": node.balance, "tx_id": tx.id}


@app.post("/preview")
def preview(req: ReceiveRequest):
    from ban.qr import parse_qr_string
    try:
        data = parse_qr_string(req.qr_data)
        return {"valid": True, "amount": data["amount"], "from_address": data["from"], "memo": data.get("memo", "")}
    except Exception as e:
        return {"valid": False, "error": str(e)}


@app.post("/receive")
async def receive(req: ReceiveRequest):
    from ban.qr import parse_qr_string
    from ban.chain import Transaction

    try:
        data = parse_qr_string(req.qr_data)
    except Exception as e:
        raise HTTPException(400, f"Invalid QR: {e}")

    tx = Transaction(
        id=data["id"],
        from_address=data["from"],
        to_address=node.address,
        amount=data["amount"],
        timestamp=data["timestamp"],
        memo=data.get("memo", ""),
        signature=data["signature"],
        public_key=data["public_key"],
    )

    ok, reason = node.chain.add_transaction(tx)
    if not ok and reason not in ("already seen", "already in mempool"):
        raise HTTPException(400, reason)

    node.wallet.receive_transfer(
        tx_id=tx.id, amount=tx.amount,
        from_address=tx.from_address, signature=tx.signature, memo=tx.memo,
    )
    asyncio.create_task(node.gossip.broadcast_transaction(tx))

    return {"success": True, "amount": tx.amount, "new_balance": node.balance, "tx_id": tx.id}


# ─────────────────────────────────────────────────────────────────────────────
# Chain
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/chain")
def chain_info():
    return {
        "height": node.chain.height,
        "difficulty": node.chain.difficulty,
        "last_hash": node.chain.last_block.hash,
        "mempool_size": len(node.chain.mempool),
    }

@app.get("/chain/blocks")
def chain_blocks(from_height: int = 0, limit: int = 500):
    blocks = node.chain.blocks_from(from_height)[:limit]
    return {"blocks": [b.to_dict() for b in blocks], "count": len(blocks)}


# ─────────────────────────────────────────────────────────────────────────────
# Gossip server (peer-to-peer inbound)
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/gossip/block")
async def gossip_block(req: GossipBlockRequest, request: Request):
    from_host = req.from_host or request.client.host
    ok, reason = await node.gossip.on_block_received(req.block, from_host)
    if not ok and reason != "already seen":
        raise HTTPException(400, reason)
    return {"ok": True, "reason": reason}

@app.post("/gossip/transaction")
async def gossip_transaction(req: GossipTxRequest, request: Request):
    from_host = req.from_host or request.client.host
    ok, reason = await node.gossip.on_transaction_received(req.transaction, from_host)
    if not ok and reason != "already seen":
        raise HTTPException(400, reason)
    return {"ok": True, "reason": reason}

@app.post("/gossip/announce")
def gossip_announce(req: AnnounceRequest):
    peer = node.peers.add(req.host, req.port)
    peer.mark_seen(req.height)
    node.peers._save()
    return {"ok": True, "height": node.chain.height, "peers": node.peers.to_list()}

@app.get("/gossip/peers")
def gossip_peers():
    return {"peers": node.peers.to_list(), "height": node.chain.height}


# ─────────────────────────────────────────────────────────────────────────────
# Peer management
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/peers/add")
def add_peer(req: AddPeerRequest):
    peer = node.peers.add(req.host, req.port)
    return {"ok": True, "peer": peer.address}

@app.get("/peers")
def list_peers():
    return {
        "peers": [
            {"address": p.address, "last_seen": p.last_seen,
             "last_height": p.last_height, "failures": p.failures}
            for p in node.peers.all()
        ]
    }

@app.post("/sync")
async def trigger_sync():
    updated = await node.gossip.sync()
    return {"ok": True, "updated": updated, "height": node.chain.height}


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=6969)
