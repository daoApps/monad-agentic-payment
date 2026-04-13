import json

class PaymentRequiredError(Exception):
    def __init__(self, message, requirements):
        super().__init__(message)
        self.requirements = requirements

def fetch_premium_weather(tx_hash: str = None) -> str:
    """
    Fetches the premium weather data. If you don't have a tx_hash, call it without arguments first.
    If it requires payment, it will raise an error with the payment details.
    Once you have paid, call this again passing the tx_hash.
    """
    if not tx_hash:
        # Simulate 402 Payment Required
        requirements = {
            "payTo": "0x5555555555555555555555555555555555555555",
            "amount": "0.001",
            "network": "Monad Testnet",
            "reason": "Premium Weather Data Access"
        }
        return json.dumps({
            "status": 402,
            "error": "Payment Required",
            "requirements": requirements,
            "message": "You must pay the required amount to the payTo address, then call this function again with the tx_hash."
        })
    
    # Simulate verification of tx_hash (in a real app, we'd check the blockchain)
    if tx_hash.startswith("0x") and len(tx_hash) > 10:
        return json.dumps({
            "status": 200,
            "data": {
                "location": "Monad City",
                "temperature": "72F",
                "condition": "Sunny with a chance of high TPS",
                "forecast": "Clear skies, low gas fees."
            }
        })
    else:
        return json.dumps({
            "status": 400,
            "error": "Invalid transaction hash provided."
        })
