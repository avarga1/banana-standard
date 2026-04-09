from ban.ban import BAN


def seed_balance(ban: BAN, amount: float = 5.0) -> None:
    ban.wallet.record_mining(
        amount=amount,
        hash="0" * 64,
        nonce=1,
        difficulty=2,
    )


def test_local_qr_transfer_round_trip(tmp_path):
    sender = BAN(str(tmp_path / "sender.db"))
    receiver = BAN(str(tmp_path / "receiver.db"))

    try:
        seed_balance(sender, 3.5)

        qr_data = sender.send(1.25, "snack settlement")
        preview = receiver.preview_receive(qr_data)
        record = receiver.receive(qr_data)

        assert preview.amount == 1.25
        assert preview.memo == "snack settlement"
        assert record.amount == 1.25
        assert sender.balance == 2.25
        assert receiver.balance == 1.25
    finally:
        sender.close()
        receiver.close()


def test_duplicate_receive_is_rejected(tmp_path):
    sender = BAN(str(tmp_path / "sender.db"))
    receiver = BAN(str(tmp_path / "receiver.db"))

    try:
        seed_balance(sender, 2.0)
        qr_data = sender.send(0.5, "duplicate check")

        receiver.receive(qr_data)

        try:
            receiver.receive(qr_data)
        except ValueError as exc:
            assert "already received" in str(exc).lower()
        else:
            raise AssertionError("Expected duplicate receive to fail")
    finally:
        sender.close()
        receiver.close()
