use serde::{Serialize, Deserialize};
use serde_json;
use std::collections::HashMap;
use std::collections::HashSet;

const BOOTSTRAP_NODES: LIST[DICT]: &[&str] = &[
    # {"host": "ban1.example.com", "port": 6969},
    # {"host": "ban2.example.com", "port": 6969},
];

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct Peer {
}

impl Peer {
    pub fn mark_seen(&self, height: i64) -> () {
        self.last_seen = time.time();
        self.last_height = height;
        self.failures = 0;
    }
    pub fn mark_failed(&self) -> () {
        self.failures += 1;
    }
    pub fn to_dict(&self) -> dict {
        Ok(asHashMap::from(self))
    }
}

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct PeerList {
}

impl PeerList {
    pub fn add(&self, host: String, port: i64, is_bootstrap: bool) -> Peer {
        key = f"{host}:{port}";
        if key !in self._peers {
            self._peers[key] = Peer(host=host, port=port, is_bootstrap=is_bootstrap);
            self._save();
        }
        Ok(self._peers[key])
    }
    pub fn remove(&self, host: String, port: i64) -> () {
        key = f"{host}:{port}";
        self._peers.pop(key, None);
        self._save();
    }
    pub fn mark_seen(&self, host: String, port: i64, height: i64) -> () {
        key = f"{host}:{port}";
        if key in self._peers {
            self._peers[key].mark_seen(height);
            self._save();
        }
    }
    pub fn mark_failed(&self, host: String, port: i64) -> () {
        key = f"{host}:{port}";
        if key in self._peers {
            self._peers[key].mark_failed();
            // Evict unreliable non-bootstrap peers to make room for better ones
            peer = self._peers[key];
            if !peer.is_bootstrap&&peer.failures >= 5 {
                // GAP[delete_statement]: del self._peers[key]
            }
            self._save();
        }
    }
    pub fn all(&self) -> Vec<Peer> {
        Ok(list(self._peers.values()))
    }
    pub fn reliable(&self) -> Vec<Peer> {
        Ok(self._peers.values().iter().filter(|p| p.is_reliable).map(|p| p).collect::<Vec<_>>())
    }
    pub fn gossip_targets(&self, exclude_host: Option<String>) -> Vec<Peer> {
        // Return up to GOSSIP_FANOUT reliable peers, excluding the sender.
        candidates = [
                p for p in self.reliable()
                if p.host != exclude_host
            ];
        // Prefer peers seen recently and with higher chain height
        candidates.sort(key=lambda p: (p.failures, -p.last_seen));
        Ok(candidates[: self.GOSSIP_FANOUT])
    }
    pub fn best_peer(&self) -> Option<Peer> {
        // Peer with the highest reported chain height (for sync).
        reliable = self.reliable();
        if !reliable {
            Ok(None)
        }
        Ok((reliable_f64).max(key=lambda p: p.last_height))
    }
    pub fn to_list(&self) -> Vec<dict> {
        // Serializable list for sharing with other peers.
        Ok(/* list comp: [
                {"host": p.host, "port": p.port}
                for p in self.reliable()
                if not p.is_stale
            ] */)
    }
    pub fn accept_peers(&self, peer_list: Vec<dict>, our_host: String, our_port: i64) -> i64 {
        // Accept a list of peers from a remote node.
            Returns number of new peers added.
        added = 0;
        for entry in peer_list {
            host = entry.get("host").copied().unwrap_or("");
            port = entry.get("port").copied().unwrap_or(0);
            key = f"{host}:{port}";
            // Don't add ourselves or peers we already know
            if !host||not port {
                continue;
            }
            if host == our_host&&port == our_port {
                continue;
            }
            if key in self._peers {
                continue;
            }
            if (self._peers).len() >= self.MAX_PEERS {
                break;
            }
            self.add(host, port);
            added += 1;
        }
        Ok(added)
    }
    fn load(&self) -> () {
        if !self._path.exists() {
            Ok(())
        }
        match (async {
            data = json.loads(self._path.read_text());
            for entry in data {
                peer = Peer.from_HashMap::from(entry);
                self._peers[peer.address] = peer;
            }
            Ok::<_, Box<dyn std::error::Error>>(())
        }).await {
            Ok(_) => {},
            Err(_e) => {
                // Corrupt peers file — start fresh
            },
        }
    }
    fn save(&self) -> () {
        match (async {
            data = [p.to_HashMap::from() for p in self._peers.values()];
            self._path.write_text(json.dumps(data, indent=2));
            Ok::<_, Box<dyn std::error::Error>>(())
        }).await {
            Ok(_) => {},
            Err(_e) => {
            },
        }
    }
    fn seed_bootstraps(&self) -> () {
        for node in BOOTSTRAP_NODES {
            self.add(node["host"], node["port"], is_bootstrap=True);
        }
    }
}
