"""
Quick Demo Runner for Fraud Detection Platform.
Run this to see the system in action with various fraud scenarios.
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import FraudDetectionOrchestrator
from models.transaction import Transaction
from data.generate_test_data import TransactionDataGenerator


async def run_demo():
    """
    Run a quick demo of the fraud detection platform.
    Shows various scenarios including legitimate and fraudulent transactions.
    """
    print("\n" + "🎬" + "="*78 + "🎬")
    print(" REAL-TIME FRAUD DETECTION PLATFORM - DEMO")
    print(" Google AI Agents Capstone Project")
    print("🎬" + "="*78 + "🎬\n")

    # Initialize orchestrator
    orchestrator = FraudDetectionOrchestrator()
    generator = TransactionDataGenerator()

    # Wait a moment for dramatic effect
    await asyncio.sleep(1)

    # ========================================
    # Scenario 1: Normal Legitimate Transaction
    # ========================================
    print("\n" + "▶️ " + "="*76)
    print("SCENARIO 1: Legitimate Customer Purchase")
    print("="*78)
    print("Customer 'alice_123' buying groceries - should be APPROVED")
    print("-"*78 + "\n")

    txn1 = Transaction(
        transaction_id="demo_001",
        user_id="alice_123",
        amount=47.52,
        currency="USD",
        merchant="Grocery Mart",
        merchant_category="grocery",
        timestamp=datetime.now().isoformat(),
        card_last_four="4532",
        device_id="device_alice_phone",
        ip_address="192.168.1.1",
        billing_zip="10001",
        shipping_zip="10001",
        cvv_provided=True,
        three_d_secure=True,
    )

    decision1 = await orchestrator.process_transaction(txn1)
    await asyncio.sleep(2)

    # ========================================
    # Scenario 2: Velocity Abuse
    # ========================================
    print("\n" + "▶️ " + "="*76)
    print("SCENARIO 2: Velocity Abuse - Rapid Transactions")
    print("="*78)
    print("Customer 'bob_456' making 5 rapid purchases - should be FLAGGED")
    print("-"*78 + "\n")

    # Create velocity pattern
    velocity_txns = generator.generate_velocity_abuse_fraud(
        user_id="bob_456",
        base_timestamp=datetime.now()
    )

    # Process first 3 to build pattern
    for txn in velocity_txns[:3]:
        await orchestrator.process_transaction(txn)

    # The 4th should trigger velocity detection
    decision2 = await orchestrator.process_transaction(velocity_txns[3])
    await asyncio.sleep(2)

    # ========================================
    # Scenario 3: Amount Anomaly
    # ========================================
    print("\n" + "▶️ " + "="*76)
    print("SCENARIO 3: Amount Anomaly - Unusually Large Purchase")
    print("="*78)
    print("Customer 'charlie_789' buying $3000 laptop (avg purchase: $50)")
    print("-"*78 + "\n")

    # First establish normal pattern
    for i in range(3):
        normal_txn = generator.generate_legitimate_transaction(
            user_id="charlie_789",
            timestamp=datetime.now() - timedelta(days=3-i)
        )
        normal_txn.amount = 45.00 + i * 5  # Small amounts
        await orchestrator.process_transaction(normal_txn)

    # Now large anomalous purchase
    txn3 = Transaction(
        transaction_id="demo_003",
        user_id="charlie_789",
        amount=2999.99,
        currency="USD",
        merchant="Apple Store",
        merchant_category="electronics",
        timestamp=datetime.now().isoformat(),
        card_last_four="4532",
        device_id="device_charlie_laptop",
        ip_address="192.168.1.1",
        billing_zip="10001",
        shipping_zip="10001",
        cvv_provided=True,
        three_d_secure=False,
    )

    decision3 = await orchestrator.process_transaction(txn3)
    await asyncio.sleep(2)

    # ========================================
    # Scenario 4: Account Takeover
    # ========================================
    print("\n" + "▶️ " + "="*76)
    print("SCENARIO 4: Account Takeover - Suspicious Activity")
    print("="*78)
    print("Customer 'diane_321' - new device, different location, no CVV")
    print("-"*78 + "\n")

    # Establish normal pattern
    for i in range(3):
        normal_txn = generator.generate_legitimate_transaction(
            user_id="diane_321",
            timestamp=datetime.now() - timedelta(days=5-i)
        )
        normal_txn.device_id = "device_diane_trusted"
        normal_txn.billing_zip = "10001"
        await orchestrator.process_transaction(normal_txn)

    # Suspicious account takeover transaction
    txn4 = Transaction(
        transaction_id="demo_004",
        user_id="diane_321",
        amount=899.99,
        currency="USD",
        merchant="Electronics Store",
        merchant_category="electronics",
        timestamp=datetime.now().isoformat(),
        card_last_four="4532",
        device_id="suspicious_device_unknown_xyz",  # New device!
        ip_address="10.0.0.1",  # Different IP
        billing_zip="10001",
        shipping_zip="94102",  # Different shipping!
        cvv_provided=False,  # No CVV!
        three_d_secure=False,
    )

    decision4 = await orchestrator.process_transaction(txn4)
    await asyncio.sleep(2)

    # ========================================
    # Scenario 5: Card Testing
    # ========================================
    print("\n" + "▶️ " + "="*76)
    print("SCENARIO 5: Card Testing - Multiple Small Transactions")
    print("="*78)
    print("Fraudster testing stolen card with small amounts")
    print("-"*78 + "\n")

    card_test_txns = generator.generate_card_testing_fraud(
        user_id="eve_999",
        base_timestamp=datetime.now()
    )

    # Process card testing transactions
    for txn in card_test_txns[:4]:
        await orchestrator.process_transaction(txn)

    decision5 = await orchestrator.process_transaction(card_test_txns[4])
    await asyncio.sleep(2)

    # ========================================
    # Demo Complete - Show Statistics
    # ========================================
    print("\n" + "🏁" + "="*76 + "🏁")
    print(" DEMO COMPLETE - SYSTEM STATISTICS")
    print("🏁" + "="*76 + "🏁\n")

    orchestrator.print_statistics()

    print("\n" + "✅" + "="*76 + "✅")
    print(" Demo completed successfully!")
    print(" ")
    print(" Next Steps:")
    print("   • Run comprehensive tests: python tests/test_fraud_scenarios.py")
    print("   • Generate test data: python data/generate_test_data.py")
    print("   • Review README.md for deployment options")
    print("✅" + "="*76 + "✅\n")


def main():
    """Main entry point."""
    print("\n🚀 Starting Fraud Detection Platform Demo...")
    print("⏱️  This will take about 30-60 seconds\n")

    try:
        asyncio.run(run_demo())
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error during demo: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
