# Contributing to BAN

First off — thanks for spending time on a banana cryptocurrency. You are the kind of person the internet needs more of.

---

## Ways to Contribute

- **Bug reports** — open an issue with reproduction steps
- **Feature requests** — open an issue, reference the [ROADMAP](ROADMAP.md)
- **Code** — fork, branch, PR (see below)
- **Cryptography review** — especially welcome; this is real crypto, please break it
- **Documentation** — clarity is underrated
- **Banana expertise** — if you work in produce, your domain knowledge is invaluable

---

## Development Setup

### Python (core node)

```bash
cd core
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run the stable local API
python3 -m api.main_v1

# Run the experimental network node
python3 -m api.main

# Run tests
pytest tests/
```

### Flutter (mobile app)

```bash
cd app
flutter pub get
flutter run        # Runs fully on-device
flutter test       # Unit tests
```

---

## Branch Naming

```
feat/short-description
fix/short-description
docs/short-description
refactor/short-description
```

---

## Pull Request Guidelines

1. **One concern per PR.** Don't bundle a bug fix with a refactor.
2. **Tests required for new behavior** in `core/`. Flutter widget tests welcome.
3. **Reference the roadmap item** if your PR advances a planned feature.
4. **Cryptography changes** require extra review. Tag the `crypto` label and explain your reasoning thoroughly. We'd rather be slow and correct than fast and broken.
5. **Keep the meme alive.** This project has a voice. If your PR kills the vibe, we'll ask you to re-word.

---

## Code Style

**Python**
- Black formatting (`black core/`)
- Type hints on public functions
- Docstrings on public classes

**Dart/Flutter**
- `flutter format app/`
- Prefer named parameters for clarity
- No `Map<String, dynamic>` in new code — use typed models

---

## What We're Not Looking For

- Removing the banana theme
- Adding a web dashboard (this is phone-native, not browser-native)
- Reverting to a centralized model
- PRs that increase the total supply above 21,000,000 BAN

---

## Questions?

Open an issue. We don't have a Discord because Discord requires an account, and accounts are antithetical to the banana standard.
