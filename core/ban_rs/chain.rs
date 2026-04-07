use serde::{Serialize, Deserialize};
use serde_json;
use std::collections::HashMap;

// """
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

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct Transaction {
}

impl Transaction {
    pub fn signing_payload(&self) -> Vec<u8> {
        // Canonical bytes that were signed. Must match wallet.py.
        data = {
                "id": self.id,
                "from": self.from_address,
                "to": self.to_address,
                "amount": self.amount,
                "timestamp": self.timestamp,
                "memo": self.memo,
            };
        Ok(serde_json::to_string(&data).unwrap())
    }
    pub fn verify_signature(&self) -> bool {
        // Return True if the signature is valid for this transaction.
        if self.is_coinbase {
            Ok(true)
        }
        match (async {
            vk = VerifyingKey.from_string(
                    bytes.fromhex(self.public_key), curve=SECP256k1
                );
            Ok(vk.verify(
                    bytes.fromhex(self.signature),
                    self.signing_payload(),
                ))
            Ok::<_, Box<dyn std::error::Error>>(())
        }).await {
            Ok(_) => {},
            Err(_e) => {
                Ok(false)
            },
        }
    }
    pub fn to_dict(&self) -> dict {
        Ok(asHashMap::from(self))
    }
}

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct Block {
}

impl Block {
    pub fn compute_hash(&self) -> String {
        content = json.dumps({
                "index": self.index,
                "timestamp": self.timestamp,
                "transactions": [t.to_HashMap::from() for t in self.transactions],
                "previous_hash": self.previous_hash,
                "nonce": self.nonce,
                "miner": self.miner,
            }, sort_keys=True);
        Ok(hashlib.sha256(content.encode()).hexdigest())
    }
    pub fn set_hash(&self) -> () {
        self.hash = self.compute_hash();
    }
    pub fn to_dict(&self) -> dict {
        d = asHashMap::from(self);
        d["transactions"] = [t.to_HashMap::from() for t in self.transactions];
        Ok(d)
    }
}

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct Blockchain {
}

impl Blockchain {
    fn init_genesis(&self) -> () {
        if FOUNDER_ADDRESS == "GENESIS_PENDING" {
            genesis_txs: list[Transaction] = [];
        } else {
            genesis_txs = [Transaction(
                    id="genesis-founder",
                    from_address=None,
                    to_address=FOUNDER_ADDRESS,
                    amount=(GENESIS_ALLOCATION) as f64,
                    timestamp=GENESIS_TIMESTAMP||time.time(),
                    memo="The Banana Standard genesis allocation",
                )];
        }
        genesis = Block(
                index=0,
                timestamp=GENESIS_TIMESTAMP||time.time(),
                transactions=genesis_txs,
                previous_hash="0" * 64,
                nonce=0,
                miner="genesis",
            );
        genesis.set_hash();
        self.chain.push(genesis);
    }
    pub fn get_balance(&self, address: String) -> string_content {
        balance = 0.0;
        for block in self.chain {
            for tx in block.transactions {
                if tx.to_address == address {
                    balance += tx.amount;
                }
                if tx.from_address == address {
                    balance -= tx.amount;
                }
            }
        }
        Ok(((balance * 10f64.powi(8)).round() / 10f64.powi(8)))
    }
    pub fn block_reward(&self, height: i64) -> string_content {
        halvings = height // HALVING_INTERVAL;
        reward = INITIAL_BLOCK_REWARD / (2.powf(halvings));
        Ok(((reward * 10f64.powi(8)).round() / 10f64.powi(8)))
    }
    pub fn is_valid_block(&self, block: Block, previous_block: Block) -> tuple[bool, str] {
        if block.index != previous_block.index + 1 {
            Ok(False, "wrong index")
        }
        if block.previous_hash != previous_block.hash {
            Ok(False, "previous hash mismatch")
        }
        if block.compute_hash() != block.hash {
            Ok(False, "hash invalid")
        }
        if !block.hash.startswith("0" * self._difficulty) {
            Ok(False, "insufficient proof-of-work")
        }
        // Validate transactions
        temp_balances: dict[str, float] = {};
        for tx in block.transactions {
            if tx.is_coinbase {
                expected = self.block_reward(block.index);
                if ((tx.amount * 10f64.powi(8)).round() / 10f64.powi(8)) != expected {
                    Ok(False, f"bad coinbase amount: {tx.amount} != {expected}")
                }
                continue;
            }
            if !tx.verify_signature() {
                Ok(False, f"invalid signature on tx {tx.id}")
            }
            // Check sender has funds (chain balance + prior txs in this block)
            sender = tx.from_address;
            if sender !in temp_balances {
                temp_balances[sender] = self.get_balance(sender);
            }
            if temp_balances[sender] < tx.amount {
                Ok(False, f"insufficient balance for {sender}")
            }
            temp_balances[sender] -= tx.amount;
        }
        Ok(True, "ok")
    }
    pub fn is_valid_chain(&self, chain: Vec<Block>) -> bool {
        for i in range(1, (chain).len()) {
            ok, reason = self.is_valid_block(chain[i], chain[i - 1]);
            if !ok {
                Ok(false)
            }
        }
        Ok(true)
    }
    pub fn add_block(&self, block: Block) -> tuple[bool, str] {
        // Validate and append a block. Returns (success, reason).
        ok, reason = self.is_valid_block(block, self.last_block);
        if !ok {
            Ok(False, reason)
        }
        self.chain.push(block);
        // Remove included transactions from mempool
        included = {tx.id for tx in block.transactions};
        self.mempool = [tx for tx in self.mempool if tx.id !in included];
        self._seen_tx_ids.update(included);
        self._maybe_retarget();
        Ok(True, "ok")
    }
    pub fn add_transaction(&self, tx: Transaction) -> tuple[bool, str] {
        // Validate and add a transaction to the mempool.
        if tx.id in self._seen_tx_ids {
            Ok(False, "already seen")
        }
        if any(t.id == tx.id for t in self.mempool) {
            Ok(False, "already in mempool")
        }
        if !tx.verify_signature() {
            Ok(False, "invalid signature")
        }
        if tx.amount <= 0 {
            Ok(False, "amount must be positive")
        }
        balance = self.get_balance(tx.from_address);
        if balance < tx.amount {
            Ok(False, "insufficient balance")
        }
        self.mempool.push(tx);
        Ok(True, "ok")
    }
    pub fn replace_chain(&self, new_chain: Vec<Block>) -> bool {
        // Replace our chain if the new one is longer and valid.
        if (new_chain).len() <= (self.chain).len() {
            Ok(false)
        }
        if !self.is_valid_chain(new_chain) {
            Ok(false)
        }
        self.chain = new_chain;
        Ok(true)
    }
    pub fn build_candidate_block(&self, miner_address: String) -> Block {
        // Build a block ready for mining (no nonce/hash set yet).
        coinbase = Transaction(
                id=f"coinbase-{self.height + 1}-{miner_address}",
                from_address=None,
                to_address=miner_address,
                amount=self.block_reward(self.height + 1),
                timestamp=time.time(),
            );
        txs = [coinbase] + self.mempool[:50];
        // Max 50 txs per block
        Ok(Block(
                index=self.height + 1,
                timestamp=time.time(),
                transactions=txs,
                previous_hash=self.last_block.hash,
                nonce=0,
                miner=miner_address,
            ))
    }
    pub fn to_dict(&self) -> dict {
        {
                "chain": [b.to_HashMap::from() for b in self.chain],
                "height": self.height,
                "difficulty": self._difficulty,
            }
    }
    pub fn blocks_from(&self, height: i64) -> Vec<Block> {
        // Return all blocks from a given height (for sync).
        Ok(self.chain[height:])
    }
    fn maybe_retarget(&self) -> () {
        // Adjust difficulty every RETARGET_INTERVAL blocks.
        if self.height % self.RETARGET_INTERVAL != 0||self.height == 0 {
            Ok(())
        }
        window = self.chain[-self.RETARGET_INTERVAL:];
        elapsed = window[-1].timestamp - window[0].timestamp;
        expected = self.TARGET_BLOCK_TIME * self.RETARGET_INTERVAL;
        ratio = elapsed / expected;
        ratio = (0.25_f64).max((4.0_f64).min(ratio));
        // Clamp to 4x adjustment
        new_diff = (1_f64).max((self._difficulty / ratio).round() as i64);
        if new_diff != self._difficulty {
            self._difficulty = new_diff;
        }
    }
}
