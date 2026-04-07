# Changelog

All notable changes to BAN will be documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

- v0.2 gossip network (in progress)

---

## [0.1.0] — 2025

### Added
- ECDSA keypair wallet (SECP256k1)
- Local SQLite wallet storage (`~/.ban/wallet.db`)
- Proof-of-work mining (3 difficulty levels: easy/medium/hard)
- QR-code signed transfers (zlib compressed, ECDSA authenticated)
- Double-spend prevention via transfer ID deduplication
- Local FastAPI node (port 6969, localhost only)
- Flutter mobile app (iOS + Android)
- BananaField — floating ASCII banana background animation
- Genesis supply schedule (`core/ban/genesis.py`)
- Whitepaper: *"BAN: A Peer-to-Peer Electronic Fruit System"*
- Roadmap: v0.1 through v1.0

### Architecture
- `core/ban/` — Python wallet, miner, QR codec, unified BAN interface
- `core/api/` — FastAPI local node
- `app/lib/` — Flutter UI with typed models, split service layer, reusable widgets
