"""
🍌 BAN GENESIS
━━━━━━━━━━━━━━

The Banana Standard genesis configuration.

When the shared ledger launches (v0.2), the genesis block will allocate
GENESIS_SUPPLY BAN to FOUNDER_ADDRESS. This address is controlled by the
project founder. The private key is not here — only the public address.

This is the Satoshi play, done right.
  - Satoshi mined the genesis block but never moved the coins.
  - We pre-allocate explicitly and document it openly.
  - No surprises. No shadows. Just bananas.

FOUNDER_ADDRESS is derived from a keypair generated offline.
The private key is held cold. It will never touch a hot wallet.

Supply schedule:
  - Genesis allocation:  2,100,000 BAN  (10% — founder reserve)
  - Mining supply:      18,900,000 BAN  (90% — community mined)
  - Total supply:       21,000,000 BAN  (because of course)
"""

# The founder's public address. Receives GENESIS_ALLOCATION at chain launch.
# Private key is offline. This address is intentionally public — transparency
# is the whole point.
FOUNDER_ADDRESS = "GENESIS_PENDING"  # Will be set at mainnet launch

TOTAL_SUPPLY = 21_000_000       # Maximum BAN that will ever exist
GENESIS_ALLOCATION = 2_100_000  # 10% founder reserve (locked at launch)
MINING_SUPPLY = 18_900_000      # 90% distributed via proof-of-work

# Mining schedule (halving every 210,000 blocks, like Bitcoin)
INITIAL_BLOCK_REWARD = 50.0     # BAN per block
HALVING_INTERVAL = 210_000      # blocks

# Genesis block timestamp (set at mainnet launch)
GENESIS_TIMESTAMP = None        # Unix timestamp, set at launch
