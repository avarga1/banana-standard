//! BAN Core — on-device crypto, mining, and QR.
//!
//! All functions in this file are exposed to Flutter via flutter_rust_bridge.
//! No server. No Python. Runs entirely on the phone.

use std::io::{Read, Write};
use std::time::{SystemTime, UNIX_EPOCH};

use base64::{engine::general_purpose::URL_SAFE_NO_PAD, Engine};
use flate2::{read::ZlibDecoder, write::ZlibEncoder, Compression};
use hex;
use k256::ecdsa::{SigningKey, VerifyingKey, Signature, signature::Signer, signature::Verifier};
use rand_core::OsRng;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

// ─────────────────────────────────────────────────────────────────────────────
// Types returned to Flutter
// ─────────────────────────────────────────────────────────────────────────────

pub struct WalletKeys {
    pub address: String,
    pub private_key_hex: String,
    pub public_key_hex: String,
}

pub struct MineResult {
    pub nonce: u64,
    pub hash: String,
    pub ban_earned: f64,
    pub difficulty: u32,
    pub time_taken_ms: u64,
}

pub struct QrPayload {
    pub id: String,
    pub from_address: String,
    pub amount: f64,
    pub timestamp: f64,
    pub memo: String,
    pub signature: String,
    pub public_key: String,
}

// ─────────────────────────────────────────────────────────────────────────────
// Wallet
// ─────────────────────────────────────────────────────────────────────────────

/// Generate a new SECP256k1 keypair.
/// Returns address (first 16 chars of SHA-256(pubkey)), private key hex, public key hex.
pub fn generate_wallet() -> WalletKeys {
    let signing_key = SigningKey::random(&mut OsRng);
    let verifying_key = signing_key.verifying_key();

    let private_key_hex = hex::encode(signing_key.to_bytes());
    let public_key_hex = hex::encode(verifying_key.to_encoded_point(false).as_bytes());

    let mut hasher = Sha256::new();
    hasher.update(verifying_key.to_encoded_point(false).as_bytes());
    let address = hex::encode(&hasher.finalize()[..8]); // 16 hex chars

    WalletKeys {
        address,
        private_key_hex,
        public_key_hex,
    }
}

/// Derive address from an existing public key hex.
pub fn address_from_public_key(public_key_hex: String) -> Result<String, String> {
    let bytes = hex::decode(&public_key_hex).map_err(|e| e.to_string())?;
    let mut hasher = Sha256::new();
    hasher.update(&bytes);
    Ok(hex::encode(&hasher.finalize()[..8]))
}

// ─────────────────────────────────────────────────────────────────────────────
// Mining
// ─────────────────────────────────────────────────────────────────────────────

/// Proof-of-work: find nonce where SHA-256(challenge + nonce) starts with `difficulty` zeros.
/// Blocking — call from a background isolate in Flutter.
pub fn mine_once(address: String, difficulty: u32) -> MineResult {
    let start = SystemTime::now();
    let timestamp = unix_now_ms();

    let prefix = "0".repeat(difficulty as usize);
    let base_reward = 0.1_f64;
    let reward_multiplier = 1.5_f64.powi(difficulty as i32 - 2);
    let ban_earned = (base_reward * reward_multiplier * 1e8).round() / 1e8;

    let mut nonce: u64 = 0;
    loop {
        let challenge = format!("{address}:{timestamp}:{nonce}");
        let mut hasher = Sha256::new();
        hasher.update(challenge.as_bytes());
        let hash = hex::encode(hasher.finalize());

        if hash.starts_with(&prefix) {
            let elapsed = start
                .elapsed()
                .map(|d| d.as_millis() as u64)
                .unwrap_or(0);
            return MineResult {
                nonce,
                hash,
                ban_earned,
                difficulty,
                time_taken_ms: elapsed,
            };
        }
        nonce += 1;
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// Signing
// ─────────────────────────────────────────────────────────────────────────────

/// Sign arbitrary bytes with a private key. Returns signature hex.
pub fn sign(private_key_hex: String, payload: Vec<u8>) -> Result<String, String> {
    let key_bytes = hex::decode(&private_key_hex).map_err(|e| e.to_string())?;
    let signing_key = SigningKey::from_bytes(key_bytes.as_slice().into())
        .map_err(|e| e.to_string())?;

    let sig: Signature = signing_key.sign(&payload);
    Ok(hex::encode(sig.to_bytes()))
}

/// Verify a signature. Returns true if valid.
pub fn verify_signature(
    public_key_hex: String,
    payload: Vec<u8>,
    signature_hex: String,
) -> bool {
    let Ok(key_bytes) = hex::decode(&public_key_hex) else { return false };
    let Ok(sig_bytes) = hex::decode(&signature_hex) else { return false };

    let Ok(verifying_key) = VerifyingKey::from_sec1_bytes(&key_bytes) else { return false };
    let Ok(sig) = Signature::from_slice(&sig_bytes) else { return false };

    verifying_key.verify(&payload, &sig).is_ok()
}

// ─────────────────────────────────────────────────────────────────────────────
// QR encoding
// ─────────────────────────────────────────────────────────────────────────────

#[derive(Serialize, Deserialize)]
struct TransferData {
    id: String,
    from: String,
    to: String,
    amount: f64,
    timestamp: f64,
    memo: String,
    signature: String,
    public_key: String,
}

/// Create a signed QR string for a transfer.
/// Signs the payload, compresses with zlib, encodes as base64. Prefix: "BAN:"
pub fn create_qr(
    tx_id: String,
    from_address: String,
    amount: f64,
    memo: String,
    private_key_hex: String,
    public_key_hex: String,
) -> Result<String, String> {
    let timestamp = unix_now_f64();

    // Build signing payload (deterministic JSON, no `to` — filled by recipient)
    let sign_data = serde_json::json!({
        "id": tx_id,
        "from": from_address,
        "to": null,
        "amount": amount,
        "timestamp": timestamp,
        "memo": memo,
    });
    let payload_bytes = serde_json::to_vec(&sign_data).map_err(|e| e.to_string())?;
    let signature = sign(private_key_hex, payload_bytes)?;

    let transfer = TransferData {
        id: tx_id,
        from: from_address,
        to: String::new(),
        amount,
        timestamp,
        memo,
        signature,
        public_key: public_key_hex,
    };

    let json = serde_json::to_vec(&transfer).map_err(|e| e.to_string())?;

    // zlib compress
    let mut encoder = ZlibEncoder::new(Vec::new(), Compression::best());
    encoder.write_all(&json).map_err(|e| e.to_string())?;
    let compressed = encoder.finish().map_err(|e| e.to_string())?;

    let encoded = URL_SAFE_NO_PAD.encode(&compressed);
    Ok(format!("BAN:{encoded}"))
}

/// Decode and verify a QR string. Returns the transfer payload if signature is valid.
pub fn decode_qr(qr_string: String) -> Result<QrPayload, String> {
    let encoded = qr_string
        .strip_prefix("BAN:")
        .ok_or("not a BAN QR code")?;

    let compressed = URL_SAFE_NO_PAD.decode(encoded).map_err(|e| e.to_string())?;

    let mut decoder = ZlibDecoder::new(&compressed[..]);
    let mut json = Vec::new();
    decoder.read_to_end(&mut json).map_err(|e| e.to_string())?;

    let transfer: TransferData =
        serde_json::from_slice(&json).map_err(|e| e.to_string())?;

    // Verify signature
    let sign_data = serde_json::json!({
        "id": transfer.id,
        "from": transfer.from,
        "to": null,
        "amount": transfer.amount,
        "timestamp": transfer.timestamp,
        "memo": transfer.memo,
    });
    let payload_bytes = serde_json::to_vec(&sign_data).map_err(|e| e.to_string())?;

    if !verify_signature(
        transfer.public_key.clone(),
        payload_bytes,
        transfer.signature.clone(),
    ) {
        return Err("invalid signature — QR may be forged".into());
    }

    Ok(QrPayload {
        id: transfer.id,
        from_address: transfer.from,
        amount: transfer.amount,
        timestamp: transfer.timestamp,
        memo: transfer.memo,
        signature: transfer.signature,
        public_key: transfer.public_key,
    })
}

// ─────────────────────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────────────────────

fn unix_now_ms() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

fn unix_now_f64() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

/// Unique ID for a new transaction.
pub fn new_tx_id() -> String {
    // 16 random bytes → 32 hex chars
    let mut bytes = [0u8; 16];
    getrandom::getrandom(&mut bytes).expect("rng failed");
    hex::encode(bytes)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn address_matches_public_key_derivation() {
        let wallet = generate_wallet();
        let derived = address_from_public_key(wallet.public_key_hex.clone())
            .expect("address derivation should succeed");
        assert_eq!(wallet.address, derived);
    }

    #[test]
    fn qr_round_trip_verifies_signature() {
        let wallet = generate_wallet();
        let qr = create_qr(
            "tx-123".to_string(),
            wallet.address.clone(),
            2.5,
            "Payment for snacks".to_string(),
            wallet.private_key_hex,
            wallet.public_key_hex.clone(),
        )
        .expect("QR creation should succeed");

        let payload = decode_qr(qr).expect("QR should decode");
        assert_eq!(payload.id, "tx-123");
        assert_eq!(payload.from_address, wallet.address);
        assert_eq!(payload.amount, 2.5);
        assert_eq!(payload.memo, "Payment for snacks");
        assert_eq!(payload.public_key, wallet.public_key_hex);
    }

    #[test]
    fn tampered_qr_is_rejected() {
        let wallet = generate_wallet();
        let qr = create_qr(
            "tx-999".to_string(),
            wallet.address,
            1.0,
            "Original memo".to_string(),
            wallet.private_key_hex,
            wallet.public_key_hex,
        )
        .expect("QR creation should succeed");

        let encoded = qr.strip_prefix("BAN:").expect("BAN prefix");
        let compressed = URL_SAFE_NO_PAD
            .decode(encoded)
            .expect("base64 decode should succeed");

        let mut decoder = ZlibDecoder::new(&compressed[..]);
        let mut json = Vec::new();
        decoder
            .read_to_end(&mut json)
            .expect("zlib decode should succeed");

        let mut transfer: serde_json::Value =
            serde_json::from_slice(&json).expect("json should decode");
        transfer["amount"] = serde_json::json!(999.0);

        let tampered_json = serde_json::to_vec(&transfer).expect("json should encode");
        let mut encoder = ZlibEncoder::new(Vec::new(), Compression::best());
        encoder
            .write_all(&tampered_json)
            .expect("zlib encode should succeed");
        let tampered = encoder.finish().expect("compression should finish");
        let tampered_qr = format!("BAN:{}", URL_SAFE_NO_PAD.encode(tampered));

        let error = decode_qr(tampered_qr).err().expect("tampered QR must fail");
        assert!(error.contains("invalid signature"));
    }
}
