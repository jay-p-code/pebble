import hmac
import hashlib
import os

def get_razorpay_client():
    import razorpay
    return razorpay.Client(
        auth=(
            os.environ.get("RAZORPAY_KEY_ID", ""),
            os.environ.get("RAZORPAY_KEY_SECRET", "")
        )
    )

def create_order(amount_inr: int = 220) -> dict:
    """Creates a Razorpay order in Paise."""
    client = get_razorpay_client()
    order = client.order.create({
        "amount": int(amount_inr * 100),  # Ensure strict integer type
        "currency": "INR",
        "payment_capture": 1 
    })
    return order

def verify_payment(order_id: str, payment_id: str, signature: str) -> bool:
    """Verifies Razorpay cryptographic signature."""
    secret = os.environ.get("RAZORPAY_KEY_SECRET", "").encode('utf-8')
    body = f"{order_id}|{payment_id}".encode('utf-8')
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)