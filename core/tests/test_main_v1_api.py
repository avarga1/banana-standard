from fastapi.testclient import TestClient

from api import main_v1
from ban.ban import BAN


def seed_balance(ban: BAN, amount: float = 5.0) -> None:
    ban.wallet.record_mining(
        amount=amount,
        hash="1" * 64,
        nonce=2,
        difficulty=2,
    )


def test_send_preview_receive_flow(tmp_path):
    sender = BAN(str(tmp_path / "sender.db"))
    receiver = BAN(str(tmp_path / "receiver.db"))
    seed_balance(sender, 4.0)

    try:
        main_v1._ban = sender
        with TestClient(main_v1.app) as client:
            send = client.post("/send", json={"amount": 1.5, "memo": "api test"})
            assert send.status_code == 200
            qr_data = send.json()["qr_data"]

            main_v1._ban = receiver
            preview = client.post("/preview", json={"qr_data": qr_data})
            assert preview.status_code == 200
            assert preview.json()["valid"] is True
            assert preview.json()["amount"] == 1.5

            receive = client.post("/receive", json={"qr_data": qr_data})
            assert receive.status_code == 200
            assert receive.json()["success"] is True

            duplicate = client.post("/receive", json={"qr_data": qr_data})
            assert duplicate.status_code == 400
            assert "already received" in duplicate.json()["detail"].lower()
    finally:
        sender.close()
        receiver.close()
        main_v1._ban = None
