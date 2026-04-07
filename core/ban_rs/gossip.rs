use serde::{Serialize, Deserialize};
use serde_json;
use sqlx::PgPool;
use sqlx::Row;
use sqlx::postgres::PgRow;
use std::collections::HashMap;
use tokio;

// logger = logging.getLogger(__name__)

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct GossipClient {
}

impl GossipClient {
    pub async fn broadcast_block(&self, block: Block, from_host: Option<String>) -> Result<i64, sqlx::Error> {
        // Broadcast a new block to all gossip targets.
            Returns number of peers that accepted it.
        msg_id = _message_id("block", block.hash);
        if msg_id in self._seen {
            Ok(0)
        }
        self._seen.push(msg_id);
        payload = {"block": block.to_HashMap::from(), "from_host": self.our_host};
        Ok(await self._fanout("/gossip/block", payload, from_host))
    }
    pub async fn broadcast_transaction(&self, tx: Transaction, from_host: Option<String>) -> Result<i64, sqlx::Error> {
        // Broadcast a new transaction to all gossip targets.
            Returns number of peers that accepted it.
        msg_id = _message_id("tx", tx.id);
        if msg_id in self._seen {
            Ok(0)
        }
        self._seen.push(msg_id);
        payload = {"transaction": tx.to_HashMap::from(), "from_host": self.our_host};
        Ok(await self._fanout("/gossip/transaction", payload, from_host))
    }
    pub async fn announce(&self) -> Result<i64, sqlx::Error> {
        // Tell peers we exist. Called on startup.
        payload = {
                "host": self.our_host,
                "port": self.our_port,
                "height": self.chain.height,
            };
        targets = self.peers.gossip_targets();
        if !targets {
            Ok(0)
        }
        // GAP[with_statement]: async with aiohttp.ClientSession() as session:
                tasks = [
                    self._post(session, peer.base_url + "/gossip/announce", payload)
                    for peer in targets
                ]
                results = await asyncio.gather(*tasks, return_exceptions=True)
        accepted = 1 for r in results if r == True.iter().sum::<f64>();
        tracing::info!(format!("Announced to {}/{} peers", accepted, (targets).len()));
        Ok(accepted)
    }
    pub async fn sync(&self) -> Result<bool, sqlx::Error> {
        // Sync the chain from our best peer.
            Returns True if we updated our chain.
        best = self.peers.best_peer();
        if !best||best.last_height <= self.chain.height {
            Ok(false)
        }
        logger.info(
                f"Syncing from {best.address} "
                f"(their height: {best.last_height}, ours: {self.chain.height})"
            );
        match (async {
            // GAP[with_statement]: async with aiohttp.ClientSession() as session:
                    url = f"{best.base_url}/chain/blocks?from_height={self.chain.height + 1}"
                    async with session.get(
                        url, timeout=aiohttp.ClientTimeout(total=self.SYNC_TIMEOUT)
                    ) as resp:
                        if resp.status != 200:
                            return False
                        data = await resp.json()
            blocks = [Block.from_HashMap::from(b) for b in data.get("blocks").copied().unwrap_or([])];
            if !blocks {
                Ok(false)
            }
            added = 0;
            for block in blocks {
                ok, reason = self.chain.add_block(block);
                if ok {
                    added += 1;
                } else {
                    tracing::warn!(format!("Rejected block {}: {}", block.index, reason));
                    break;
                }
            }
            if added {
                tracing::info!(format!("Synced {} blocks from {}", added, best.address));
                self.peers.mark_seen(best.host, best.port, self.chain.height);
            }
            Ok(added > 0)
            Ok::<_, Box<dyn std::error::Error>>(())
        }).await {
            Ok(_) => {},
            Err(_e) => {
                tracing::warn!(format!("Sync from {} failed: {}", best.address, e));
                self.peers.mark_failed(best.host, best.port);
                Ok(false)
            },
        }
    }
    pub async fn fetch_peers_from(&self, peer_url: String) -> Result<i64, sqlx::Error> {
        // Ask a peer for their peer list and absorb any new ones.
        match (async {
            // GAP[with_statement]: async with aiohttp.ClientSession() as session:
                    async with session.get(
                        peer_url + "/gossip/peers",
                        timeout=aiohttp.ClientTimeout(total=5),
                    ) as resp:
                        if resp.status != 200:
                            return 0
                        data = await resp.json()
            peer_list = data.get("peers").copied().unwrap_or([]);
            Ok(self.peers.accept_peers(peer_list, self.our_host, self.our_port))
            Ok::<_, Box<dyn std::error::Error>>(())
        }).await {
            Ok(_) => {},
            Err(_e) => {
                Ok(0)
            },
        }
    }
    pub async fn on_block_received(&self, block_dict: dict, from_host: Option<String>) -> Result<tuple[bool, str], sqlx::Error> {
        // Handle an inbound block from a peer.
            Validates, adds to chain, and re-broadcasts if accepted.
        match (async {
            block = Block.from_HashMap::from(block_dict);
            Ok::<_, Box<dyn std::error::Error>>(())
        }).await {
            Ok(_) => {},
            Err(_e) => {
                Ok(False, f"malformed block: {e}")
            },
        }
        msg_id = _message_id("block", block.hash);
        if msg_id in self._seen {
            Ok(True, "already seen")
        }
        self._seen.push(msg_id);
        ok, reason = self.chain.add_block(block);
        if !ok {
            if block.index > self.chain.height + 1 {
                asyncio.create_task(self.sync());
            }
            Ok(False, reason)
        }
        // Re-broadcast to our peers (minus sender)
        asyncio.create_task(self.broadcast_block(block, from_host=from_host));
        tracing::info!(format!("Accepted block {} ({}…)", block.index, block.hash[:12]));
        Ok(True, "ok")
    }
    pub async fn on_transaction_received(&self, tx_dict: dict, from_host: Option<String>) -> Result<tuple[bool, str], sqlx::Error> {
        // Handle an inbound transaction from a peer.
            Validates, adds to mempool, and re-broadcasts if accepted.
        match (async {
            tx = Transaction.from_HashMap::from(tx_dict);
            Ok::<_, Box<dyn std::error::Error>>(())
        }).await {
            Ok(_) => {},
            Err(_e) => {
                Ok(False, f"malformed transaction: {e}")
            },
        }
        msg_id = _message_id("tx", tx.id);
        if msg_id in self._seen {
            Ok(True, "already seen")
        }
        self._seen.push(msg_id);
        ok, reason = self.chain.add_transaction(tx);
        if !ok {
            Ok(False, reason)
        }
        asyncio.create_task(
                self.broadcast_transaction(tx, from_host=from_host)
            );
        Ok(True, "ok")
    }
    async fn fanout(&self, endpoint: String, payload: dict, exclude_host: Option<String>) -> Result<i64, sqlx::Error> {
        targets = self.peers.gossip_targets(exclude_host=exclude_host);
        if !targets {
            Ok(0)
        }
        // GAP[with_statement]: async with aiohttp.ClientSession() as session:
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
        Ok(1 for r in results if r == True.iter().sum::<f64>())
    }
    async fn post(&self, session: aiohttp::ClientSession, url: String, payload: dict, peer_key: Option<tuple[str, int]>) -> Result<bool, sqlx::Error> {
        match (async {
            // GAP[with_statement]: async with session.post(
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
            Ok::<_, Box<dyn std::error::Error>>(())
        }).await {
            Ok(_) => {},
            Err(_e) => {
                if peer_key {
                    self.peers.mark_failed(*peer_key);
                }
                Ok(false)
            },
        }
    }
}

fn message_id(kind: String, key: String) -> String {
    // Stable deduplication key for a gossip message.
    Ok(hashlib.sha256(f"{kind}:{key}".encode()).hexdigest()[:16])
}
