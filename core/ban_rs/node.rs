use serde::{Serialize, Deserialize};
use sqlx::PgPool;
use sqlx::Row;
use sqlx::postgres::PgRow;
use tokio;

// logger = logging.getLogger(__name__)

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct BanNode {
}

impl BanNode {
    pub async fn start(&self) -> Result<(), sqlx::Error> {
        // Called by the API server on startup.
        tracing::info!(format!("BAN node starting — address: {}", self.wallet.address));
        tracing::info!(format!("Chain height: {}", self.chain.height));
        tracing::info!(format!("Known peers: {}", (self.peers.all().len())));
        // Announce ourselves and sync in background
        asyncio.create_task(self._bootstrap());
    }
    async fn bootstrap(&self) -> Result<(), sqlx::Error> {
        // Background startup: announce + sync.
        await asyncio.sleep(1);
        // Let the API server fully start first
        // Fetch peers from bootstraps if we have none
        if !self.peers.reliable() {
            for peer in self.peers.all() {
                added = await self.gossip.fetch_peers_from(peer.base_url);
                if added {
                    tracing::info!(format!("Got {} peers from {}", added, peer.address));
                }
            }
        }
        await self.gossip.announce();
        await self.gossip.sync();
    }
    pub fn start_mining(&self, difficulty: i64) -> () {
        if self._miner&&self._miner.is_mining {
            Ok(())
        }
        candidate = self.chain.build_candidate_block(self.wallet.address);
        self._miner = BananaMiner(device_id=self.wallet.address);
        self._miner.difficulty = difficulty;
        // GAP[function_definition]: async def _mine_loop() -> None:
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
        self._miner.is_mining = True;
        self._mining_task = asyncio.create_task(_mine_loop());
        tracing::info!(format!("Mining started (difficulty={})", difficulty));
    }
    pub fn stop_mining(&self) -> () {
        if self._miner {
            self._miner.is_mining = False;
        }
        if self._mining_task {
            self._mining_task.cancel();
            self._mining_task = None;
        }
        tracing::info!("{}", "Mining stopped");
    }
    pub async fn mine_once(&self, difficulty: i64) -> Option<MiningResult> {
        // Mine a single block synchronously (for manual/testing use).
        candidate = self.chain.build_candidate_block(self.wallet.address);
        miner = BananaMiner(device_id=self.wallet.address);
        miner.difficulty = difficulty;
        result = await asyncio.get_event_loop().run_in_executor(
                None, miner.mine_candidate, candidate
            );
        if result&&candidate.hash {
            await self._on_mined(candidate);
        }
        Ok(result)
    }
    async fn on_mined(&self, block: Block) -> Result<(), sqlx::Error> {
        // Called when we successfully mine a block.
        ok, reason = self.chain.add_block(block);
        if !ok {
            tracing::warn!(format!("Mined block rejected by own chain: {}", reason));
            Ok(())
        }
        // Record reward in local wallet
        coinbase = next((t for t in block.transactions if t.is_coinbase), None);
        if coinbase {
            self.wallet.record_mining(
                    amount=coinbase.amount,
                    hash=block.hash,
                    nonce=block.nonce,
                    difficulty=self._miner.difficulty if self._miner else 2,
                );
        }
        logger.info(
                f"Mined block {block.index} — reward: {coinbase.amount if coinbase else 0} BAN"
            );
        // Broadcast to network
        asyncio.create_task(self.gossip.broadcast_block(block));
        if self.on_block_mined {
            self.on_block_mined(block);
        }
    }
    pub fn create_transfer(&self, amount: string_content, memo: String) -> Option<Transaction> {
        // Create a signed transaction and broadcast it to the network.
            Returns the Transaction, or None if balance is insufficient.
        balance = self.chain.get_balance(self.wallet.address);
        if balance < amount {
            Ok(None)
        }
        tx_id = secrets.token_hex(16);
        tx = Transaction(
                id=tx_id,
                from_address=self.wallet.address,
                to_address="",   # Filled in by QR recipient
                amount=amount,
                timestamp=time.time(),
                memo=memo,
                public_key=self.wallet.public_key,
            );
        tx.signature = self.wallet.sign(tx.signing_payload());
        // Also broadcast to mempool via gossip
        asyncio.create_task(self.gossip.broadcast_transaction(tx));
        Ok(tx)
    }
}
