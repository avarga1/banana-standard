# BAN App

The mobile app is the main supported BAN alpha experience.

It runs as:

- Flutter UI in `app/lib/`
- On-device Rust core in `app/rust/`
- Local persistence via `SharedPreferences`

No Python node is required for mining, sending, or receiving QR transfers in the current app flow.

## Getting Started

```bash
flutter pub get
flutter run
```

## Quality Checks

```bash
flutter analyze
flutter test

cd rust
cargo test
```

## Current Guarantees

- Wallet keys stay on-device
- QR transfers are signed and verified
- Duplicate QR claims are rejected on the same device
- Mining and history are stored locally

## Current Limitations

- There is no shared network ledger in the app path yet
- Balances are local to the device
- Recovery/backup UX is still minimal
