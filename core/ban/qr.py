"""
📱 BAN QR CODE UTILS
━━━━━━━━━━━━━━━━━━━━

Generate and parse QR codes for BAN transfers.

"Scans BAN" **Receives Banana** "Nice"

That's the whole UX.
"""

import json
import base64
import zlib
from typing import Optional
from dataclasses import dataclass

# QR code generation (optional dependency)
try:
    import qrcode
    from qrcode.constants import ERROR_CORRECT_L
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

# For image handling
try:
    from PIL import Image
    import io
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


@dataclass
class BanQR:
    """A BAN transfer encoded as QR data."""
    raw_data: str           # The compressed, encoded string
    transfer_data: dict     # The decoded transfer payload
    
    @property
    def amount(self) -> float:
        return self.transfer_data.get("amount", 0)
    
    @property
    def memo(self) -> str:
        return self.transfer_data.get("memo", "")
    
    @property
    def sender(self) -> str:
        """Short sender address."""
        full = self.transfer_data.get("from", "")
        return full[:16] + "..." if len(full) > 16 else full


def compress_transfer(transfer_data: dict) -> str:
    """
    Compress a transfer payload for QR code.
    
    We use zlib + base64 to keep QR codes small.
    """
    json_str = json.dumps(transfer_data, separators=(',', ':'))  # Compact JSON
    compressed = zlib.compress(json_str.encode(), level=9)
    encoded = base64.urlsafe_b64encode(compressed).decode()
    return f"BAN:{encoded}"


def decompress_transfer(qr_data: str) -> dict:
    """
    Decompress a QR code payload back to transfer data.
    """
    if not qr_data.startswith("BAN:"):
        raise ValueError("Invalid BAN QR code (missing prefix)")
    
    encoded = qr_data[4:]  # Remove "BAN:" prefix
    compressed = base64.urlsafe_b64decode(encoded)
    json_str = zlib.decompress(compressed).decode()
    return json.loads(json_str)


def create_qr_string(transfer_data: dict) -> str:
    """
    Create a QR-encodable string from transfer data.
    
    This is what goes into the QR code.
    """
    return compress_transfer(transfer_data)


def parse_qr_string(qr_string: str) -> BanQR:
    """
    Parse a scanned QR string into a BanQR object.
    """
    transfer_data = decompress_transfer(qr_string)
    return BanQR(raw_data=qr_string, transfer_data=transfer_data)


def generate_qr_image(transfer_data: dict, size: int = 300) -> Optional[bytes]:
    """
    Generate a QR code image as PNG bytes.
    
    Returns None if qrcode library is not installed.
    """
    if not HAS_QRCODE or not HAS_PIL:
        return None
    
    qr_string = create_qr_string(transfer_data)
    
    qr = qrcode.QRCode(
        version=None,  # Auto-size
        error_correction=ERROR_CORRECT_L,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_string)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Resize
    img = img.resize((size, size), Image.Resampling.NEAREST)
    
    # Convert to bytes
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def generate_qr_ascii(transfer_data: dict) -> str:
    """
    Generate an ASCII representation of the QR code.
    
    For terminal display.
    """
    if not HAS_QRCODE:
        return "[QR code library not installed]"
    
    qr_string = create_qr_string(transfer_data)
    
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_L,
        box_size=1,
        border=1,
    )
    qr.add_data(qr_string)
    qr.make(fit=True)
    
    # Generate ASCII
    lines = []
    for row in qr.modules:
        line = ""
        for cell in row:
            line += "██" if cell else "  "
        lines.append(line)
    
    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# SIMPLE REQUEST QR (for receiving)
# ═══════════════════════════════════════════════════════════════════════════════

def create_request_qr(address: str, amount: Optional[float] = None, memo: str = "") -> str:
    """
    Create a payment request QR.
    
    This is for the RECEIVER to show.
    "Send me X BAN to this address"
    """
    request_data = {
        "type": "ban_request",
        "version": 1,
        "to": address,
        "amount": amount,
        "memo": memo,
    }
    return compress_transfer(request_data)


def parse_request_qr(qr_string: str) -> dict:
    """Parse a payment request QR."""
    data = decompress_transfer(qr_string)
    if data.get("type") != "ban_request":
        raise ValueError("Not a BAN request QR")
    return data


if __name__ == "__main__":
    # Demo
    print("🍌 BAN QR Demo\n")
    
    # Sample transfer
    transfer = {
        "id": "abc123def456",
        "from": "0123456789abcdef0123456789abcdef",
        "amount": 5.0,
        "timestamp": 1234567890,
        "memo": "Here's some bananas! 🍌",
        "signature": "sig123...",
        "type": "ban_transfer",
        "version": 1,
    }
    
    # Compress
    qr_string = create_qr_string(transfer)
    print(f"QR String ({len(qr_string)} chars):")
    print(qr_string[:80] + "...")
    
    # Decompress
    parsed = parse_qr_string(qr_string)
    print(f"\nParsed: {parsed.amount} BAN from {parsed.sender}")
    print(f"Memo: {parsed.memo}")
    
    # ASCII QR
    if HAS_QRCODE:
        print("\nASCII QR:")
        print(generate_qr_ascii(transfer))
    else:
        print("\n(Install 'qrcode' for QR generation)")



















