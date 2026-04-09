# BAN Core

`core/` currently contains two Python tracks:

- `api/main_v1.py` is the stable local API for the original Python wallet flow
- `api/main.py` is the experimental networked node and gossip path

## Run the stable local API

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m api.main_v1
```

## Run the experimental network node

```bash
source .venv/bin/activate
python3 -m api.main
```

## Run tests

```bash
source .venv/bin/activate
pytest tests/ -v
```

## Current guarantees

- Local wallet balances and history are persisted in SQLite
- QR transfers are signed and verified
- Duplicate receives on the same wallet are rejected
- The `main_v1` API path is covered by automated tests

## Current limitations

- The networked node path is still under active construction
- Shared-ledger consensus should be treated as experimental
