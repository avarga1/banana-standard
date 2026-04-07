"""
🍌 BAN API
━━━━━━━━━━

Minimal API for the BAN mobile app.

This runs LOCALLY on the device.
No server. No cloud. No tracking.

Just a bridge between the BAN core and the Flutter app.
"""

import os
import sys
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ban_core.ban import BAN
from ban_core.miner import MiningResult


# ═══════════════════════════════════════════════════════════════════════════════
# GLOBAL STATE (per-device)
# ═══════════════════════════════════════════════════════════════════════════════

_ban: Optional[BAN] = None


def get_ban() -> BAN:
    global _ban
    if _ban is None:
        _ban = BAN()
    return _ban


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown
    if _ban:
        _ban.close()


# ═══════════════════════════════════════════════════════════════════════════════
# APP
# ═══════════════════════════════════════════════════════════════════════════════

app = FastAPI(
    title="🍌 BAN",
    description="The Banana Standard - A Temporary Unit of Value for Barter",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════════════════════════════════
# MODELS
# ═══════════════════════════════════════════════════════════════════════════════

class SendRequest(BaseModel):
    amount: float
    memo: Optional[str] = ""


class ReceiveRequest(BaseModel):
    qr_data: str


class MiningConfig(BaseModel):
    difficulty: int = 2


# ═══════════════════════════════════════════════════════════════════════════════
# ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@app.get("/")
async def root():
    """🍌"""
    return {
        "name": "BAN",
        "tagline": "The Banana Standard",
        "philosophy": "1 BAN = 1 🍌 (forever)",
        "features": [
            "Zero fees",
            "Zero taxes",
            "Zero identity",
            "Pure P2P barter",
        ],
        "banana": "🍌",
    }


@app.get("/health")
async def health():
    """Health check."""
    ban = get_ban()
    return {
        "status": "healthy",
        "address": ban.address,
        "balance": ban.balance,
        "is_mining": ban.is_mining,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# WALLET
# ═══════════════════════════════════════════════════════════════════════════════

@app.get("/wallet")
async def get_wallet():
    """Get wallet info."""
    ban = get_ban()
    return {
        "address": ban.address,
        "balance": ban.balance,
        "stats": ban.get_stats(),
    }


@app.get("/balance")
async def get_balance():
    """Get current balance."""
    ban = get_ban()
    return {
        "balance": ban.balance,
        "address": ban.address,
    }


@app.get("/history")
async def get_history(limit: int = 50):
    """Get transaction history."""
    ban = get_ban()
    return {
        "history": ban.get_history(limit),
        "count": len(ban.get_history(limit)),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# MINING
# ═══════════════════════════════════════════════════════════════════════════════

@app.post("/mining/start")
async def start_mining(config: MiningConfig = MiningConfig()):
    """Start background mining."""
    ban = get_ban()
    
    if ban.is_mining:
        return {"status": "already_mining", "is_mining": True}
    
    ban.start_mining(config.difficulty)
    return {
        "status": "started",
        "is_mining": True,
        "difficulty": config.difficulty,
    }


@app.post("/mining/stop")
async def stop_mining():
    """Stop mining."""
    ban = get_ban()
    ban.stop_mining()
    return {
        "status": "stopped",
        "is_mining": False,
        "balance": ban.balance,
    }


@app.get("/mining/status")
async def mining_status():
    """Get mining status."""
    ban = get_ban()
    stats = ban.miner.get_stats()
    return {
        "is_mining": ban.is_mining,
        "total_mined": stats["total_mined"],
        "total_hashes": stats["total_hashes"],
        "hash_rate": stats["hash_rate"],
        "balance": ban.balance,
    }


@app.post("/mining/once")
async def mine_once(config: MiningConfig = MiningConfig()):
    """Mine a single BAN (blocking)."""
    ban = get_ban()
    result = ban.mine_once(config.difficulty)
    return {
        "success": True,
        "mined": result.ban_earned,
        "hash": result.hash[:32] + "...",
        "time_taken": result.time_taken,
        "balance": ban.balance,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# SEND / RECEIVE
# ═══════════════════════════════════════════════════════════════════════════════

@app.post("/send")
async def send_ban(request: SendRequest):
    """
    Create a transfer QR code.
    
    Returns a QR string that the recipient scans to receive the BAN.
    """
    ban = get_ban()
    
    if request.amount <= 0:
        raise HTTPException(400, "Amount must be positive")
    
    if request.amount > ban.balance:
        raise HTTPException(400, f"Insufficient balance. Have {ban.balance:.2f}, need {request.amount:.2f}")
    
    try:
        qr_data = ban.send(request.amount, request.memo or "")
        return {
            "success": True,
            "qr_data": qr_data,
            "amount": request.amount,
            "memo": request.memo,
            "new_balance": ban.balance,
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/receive")
async def receive_ban(request: ReceiveRequest):
    """
    Receive BAN from a scanned QR code.
    """
    ban = get_ban()
    
    try:
        record = ban.receive(request.qr_data)
        return {
            "success": True,
            "amount": record.amount,
            "from": record.counterparty,
            "memo": record.memo,
            "new_balance": ban.balance,
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/preview")
async def preview_receive(request: ReceiveRequest):
    """
    Preview a QR code without receiving.
    
    Use this to show "You're about to receive X BAN" before confirming.
    """
    ban = get_ban()
    
    try:
        preview = ban.preview_receive(request.qr_data)
        return {
            "amount": preview.amount,
            "from": preview.sender,
            "memo": preview.memo,
            "valid": True,
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


# ═══════════════════════════════════════════════════════════════════════════════
# STATS
# ═══════════════════════════════════════════════════════════════════════════════

@app.get("/stats")
async def get_stats():
    """Get comprehensive stats."""
    ban = get_ban()
    return ban.get_stats()


# ═══════════════════════════════════════════════════════════════════════════════
# RUN
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn
    # Port 6969 because why not
    uvicorn.run(app, host="127.0.0.1", port=6969)



















