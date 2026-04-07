# BAN: A Peer-to-Peer Electronic Fruit System

**Abstract.** A purely peer-to-peer version of electronic fruit would allow banana payments to be sent directly from one phone to another without going through a financial institution. Digital signatures prevent forgery, but the main benefit is lost if a trusted third party is still required to prevent double-spending. We propose a solution using a proof-of-work chain and gossip propagation between mobile nodes, allowing any phone to mine, hold, and transfer BAN without accounts, servers, or KYC. The system is pegged to the only commodity that has never, in the entire history of human civilization, lost its fundamental value: the banana.

---

## 1. Introduction

Commerce on the internet has become almost exclusively reliant on financial institutions serving as trusted third parties. While this works reasonably well for most transactions, it suffers from the inherent weaknesses of the trust-based model:

- Accounts required. Identity verified. Data harvested.
- Transactions reversible. Disputes costly. Privacy impossible.
- Nixon took us off gold in 1971. Inflation since: ~85%.

What is needed is an electronic payment system where two people can exchange value in-person, without any institutional intermediary, without accounts, and without the possibility of KYC.

We propose BAN — a proof-of-work cryptocurrency that runs natively on mobile devices, propagates via gossip between peers, and is permanently pegged to one (1) banana.

Inflation? Never heard of her.

---

## 2. The Banana Standard

The gold standard pegged currency to a scarce physical commodity. Nixon ended it in 1971. Since then, the purchasing power of the US dollar has declined approximately 85%.

We propose a return to commodity-backed currency — but instead of gold, we use bananas.

**Why bananas?**

- Universally understood unit of value
- Reproducible, verifiable, and delicious
- Nobody can print more bananas
- The peel provides immediate proof-of-work (you had to eat one to know)

**The Peg**

```
1 BAN = 1 🍌 (forever)
```

This is enforced not by a central bank, but by market dynamics and the fundamental human understanding that a banana is worth roughly what a banana has always been worth.

---

## 3. Transactions

Each BAN transfer is a cryptographically signed message containing:

- Sender public key (SECP256k1)
- Recipient public key
- Amount
- Timestamp
- Memo (optional)
- ECDSA signature

Transfers are encoded as compressed QR codes and exchanged in person. The recipient's device verifies the signature before accepting. No network required at the moment of exchange — just two phones and a camera.

This is how cash works. You hand it to someone. They check it's real. Done.

---

## 4. Proof-of-Work Mining

New BAN enters circulation through mining. Any phone can mine. The process:

1. Device generates a challenge from its address + current time + entropy
2. Device increments a nonce, hashing until the result satisfies the difficulty target
3. On success, the local wallet records the reward

**Difficulty Levels**

| Level  | Leading Zeros | Reward    |
|--------|---------------|-----------|
| Easy   | 2             | 0.10 BAN  |
| Medium | 3             | 0.15 BAN  |
| Hard   | 4             | 0.225 BAN |

Difficulty is intentionally low. We are not trying to waste your battery. We are trying to distribute bananas fairly. A phone should be able to mine meaningfully.

---

## 5. The Network (v0.2+)

In the current version (v0.1), wallets are purely local. Mining rewards are self-reported and there is no shared ledger — BAN is essentially signed bearer tokens exchanged in person.

**v0.2 introduces a shared ledger via gossip propagation:**

Each node maintains a list of ~8 peers. When a new block is mined or a transfer is broadcast:

1. Node sends the event to all known peers
2. Each peer validates and forwards to their peers
3. Network converges in O(log n) hops

Bootstrap nodes (always-on VPS instances) provide initial peer introduction. Once a node has peers, it no longer needs the bootstrap nodes.

**v0.3 introduces Kademlia DHT:**

Nodes self-organize by address proximity. Peer discovery becomes fully decentralized. Bootstrap nodes become optional hints, not requirements.

---

## 6. Privacy (v0.4+)

Privacy is not a feature. It is the design.

BAN targets Monero-level privacy via:

**Stealth Addresses**
Each transaction uses a one-time address derived from the recipient's public key. Observers cannot link transactions to a persistent identity.

**Ring Signatures**
Each transaction input is signed with a ring of decoy inputs. Observers cannot determine which input is the real one.

**Dandelion++**
Transaction broadcast begins with a "stem" phase — forwarded to a single random peer — before "fluffing" to the full network. This prevents transaction origin tracing.

No accounts. No KYC. Not because we are trying to evade regulation — but because a payment between two consenting humans carrying phones should be as private as handing someone a banana.

---

## 7. Phone-Native Architecture (v0.5+)

The BAN node is written in Rust and compiled to native mobile libraries via `flutter_rust_bridge`. This means:

- The full node runs on the device — no companion server
- Mining runs as a background task
- The gossip layer maintains peer connections natively
- iOS and Android are first-class citizens

The Flutter app is a thin UI layer over the Rust core. All cryptography, consensus, and networking happens on-device.

---

## 8. Supply Schedule

Total supply is capped at **21,000,000 BAN**. Because of course.

| Allocation        | Amount      | Notes                              |
|-------------------|-------------|------------------------------------|
| Founder reserve   | 2,100,000   | Locked at genesis, held cold       |
| Community mining  | 18,900,000  | Distributed via proof-of-work      |
| **Total**         | **21,000,000** |                                 |

Block reward halves every 210,000 blocks. Initial reward: 50 BAN/block.

The founder allocation is documented in `core/ban/genesis.py`. The address is public. The private key is held offline. This is disclosed here because transparency is the whole point — unlike certain other cryptocurrency founders who shall remain unnamed and possibly CIA-affiliated.

---

## 9. Conclusion

We have proposed BAN — a system for peer-to-peer electronic fruit that requires no accounts, no servers, no identity verification, and no financial institutions. Transfers are cryptographically signed and exchanged via QR code. The supply is fixed at 21 million. The peg is eternal.

One BAN today equals one banana.
One BAN in a million years equals one banana.
Inflation? Never heard of her.

---

*The Banana Standard, est. 2025*
*"Nixon took us off gold. We're on bananas now."*
