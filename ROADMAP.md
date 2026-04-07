# Roadmap

> *"The journey of a thousand bananas begins with a single PoW hash."*

This document tracks BAN's development from local toy to fully decentralized, privacy-preserving, phone-native cryptocurrency. Each phase ships as a real, usable release. No vaporware.

---

## v0.1 — The Prototype ✅ *Current*

**Theme: Proof of concept. Local wallets. In-person transfers.**

The foundation. Everything runs on one device. No network required.

- [x] ECDSA keypair wallet (SECP256k1 — Bitcoin-grade cryptography)
- [x] Local SQLite storage (`~/.ban/wallet.db`)
- [x] Proof-of-work mining (3 difficulty levels)
- [x] QR-code transfers (zlib compressed, ECDSA signed)
- [x] Double-spend prevention (transfer ID deduplication)
- [x] Local FastAPI node (port 6969, localhost only)
- [x] Flutter mobile app (iOS + Android)
- [x] Floating banana ASCII field (the most important feature)

**Limitations:** No shared ledger. Mining rewards are self-reported. BAN is bearer tokens only — like signed IOUs exchanged in person.

---

## v0.2 — The Gossip Network 🚧 *In Progress*

**Theme: Shared ledger. Real scarcity. First network.**

BAN becomes a real cryptocurrency. Phones talk to each other. The chain is shared.

- [ ] Shared UTXO ledger replacing local SQLite chain
- [ ] Transaction broadcast via gossip (each node → 8 peers → their peers)
- [ ] Block propagation and validation across peers
- [ ] Bootstrap nodes (2-3 always-on VPS instances for initial peer introduction)
- [ ] Peer list management (discovery, churn, reconnection)
- [ ] Global difficulty adjustment (retargets every 2016 blocks)
- [ ] Fork resolution (longest valid chain wins)
- [ ] Genesis block with founder pre-allocation (`core/ban/genesis.py`)
- [ ] Network-verified mining rewards (no more self-reporting)
- [ ] Mempool (pending transaction pool shared across nodes)

**Architecture:** Python node (full node) + Flutter app (thin client to local node). The Python node handles all networking; Flutter handles UI.

---

## v0.3 — DHT Peer Discovery 📋 *Planned*

**Theme: No fixed bootstrap. True decentralization.**

Remove the last centralized dependency.

- [ ] Kademlia DHT implementation
- [ ] Nodes self-organize by address proximity (XOR metric)
- [ ] Peer lookup: O(log n) hops
- [ ] Bootstrap nodes become optional hints, not requirements
- [ ] NAT traversal (STUN/TURN for peers behind firewalls)
- [ ] Peer reputation scoring (deprioritize unreliable nodes)
- [ ] Network health dashboard

**Result:** BAN has no single point of failure. You can run a node on any internet-connected device and join the network without asking anyone.

---

## v0.4 — Privacy Layer 📋 *Planned*

**Theme: Monero-level privacy. No KYC possible.**

Because a payment between two consenting humans should be as private as handing someone a banana.

- [ ] **Stealth addresses** — one-time addresses per transaction; no persistent identity on-chain
- [ ] **Ring signatures** — each input signed with decoy ring; sender identity unlinkable
- [ ] **Dandelion++** — stem→fluff broadcast; transaction origin unlinkable
- [ ] View keys — optional, allows selective disclosure (for audits you consent to)
- [ ] Address book (local only, never leaves device)
- [ ] Privacy audit tooling (verify your own transaction is unlinkable)

**Result:** BAN achieves Monero-equivalent privacy. No exchange can delist it for "privacy concerns" because there is no exchange.

---

## v0.5 — Phone Native (Rust Core) 📋 *Planned*

**Theme: Full node on your phone. No companion server. No Python.**

The Python node served us well. Now we compile to native.

- [ ] Rewrite `ban_core` in Rust
- [ ] `flutter_rust_bridge` bindings (iOS + Android native libraries)
- [ ] Background mining as a native service
- [ ] Gossip/DHT layer in Rust (async, `tokio`)
- [ ] Wallet storage via SQLite (via `rusqlite`)
- [ ] ECDSA via `k256` crate (audited, battle-tested)
- [ ] iOS: background fetch for peer sync
- [ ] Android: foreground service for persistent mining
- [ ] Cold storage export (BIP-39 mnemonic seed phrase)
- [ ] App Store + Play Store submissions

**Result:** BAN runs entirely on your phone. No desktop. No server. The full node, the wallet, the miner, and the P2P stack are all compiled native code behind a Flutter UI.

---

## v1.0 — The Banana Standard 📋 *The Goal*

**Theme: Stable, audited, actually useful.**

- [ ] Security audit (cryptography + consensus)
- [ ] Formal specification of the BAN protocol
- [ ] Protocol versioning and upgrade path
- [ ] Hardware wallet support (Ledger/Trezor via USB)
- [ ] Multi-device wallet sync (via encrypted P2P channel, no cloud)
- [ ] Payment request URLs (`ban://address?amount=5&memo=lunch`)
- [ ] Watch-only wallets
- [ ] 21,000,000 BAN supply confirmed

---

## Post-v1.0 Ideas (No Promises)

- Lightning-style payment channels (instant micropayments)
- NFC tap-to-pay (hold phones together instead of QR scan)
- Banana price oracle (on-chain peg maintenance)
- Physical BAN notes (paper wallets with QR, because why not)
- BAN/banana DEX (trade BAN for actual bananas)

---

*Want to help? See [CONTRIBUTING.md](CONTRIBUTING.md).*
*Have opinions? Open an issue.*
*Want to buy bananas? Grocery store.*
