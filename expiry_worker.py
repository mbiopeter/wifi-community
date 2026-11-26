"""Run the subscription expiry sweep periodically as a separate process."""
import time
from app import app
from services import subscription
from services.network import get_network


def run():
    while True:
        try:
            with app.app_context():
                adapter = get_network()
                subscription.enforce_expirations(adapter)
        except Exception:
            app.logger.exception("Subscription expiry sweep failed")
        time.sleep(5)


if __name__ == "__main__":
    run()
