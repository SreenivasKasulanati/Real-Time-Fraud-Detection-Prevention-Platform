"""
Generate synthetic transaction data for testing fraud detection.
Creates realistic transactions with fraud patterns for all 5 fraud types.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import random
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any

from models.transaction import Transaction, FraudType


class TransactionDataGenerator:
    """
    Generates synthetic transaction data for testing.
    Includes both legitimate and fraudulent transactions.
    """

    def __init__(self, seed: int = 42):
        random.seed(seed)
        self.transaction_counter = 1

        # Sample data pools
        self.merchants = [
            ("Amazon", "retail"),
            ("Walmart", "retail"),
            ("Best Buy", "electronics"),
            ("Target", "retail"),
            ("Apple Store", "electronics"),
            ("Grocery Mart", "grocery"),
            ("Gas Station", "fuel"),
            ("Coffee Shop", "food"),
            ("Restaurant", "food"),
            ("Online Store", "retail"),
        ]

        self.user_ids = [f"user_{i:03d}" for i in range(1, 31)]  # 30 users

        self.zip_codes = [
            "10001",  # New York
            "94102",  # San Francisco
            "60601",  # Chicago
            "78701",  # Austin
            "33101",  # Miami
            "02108",  # Boston
            "98101",  # Seattle
            "30301",  # Atlanta
        ]

        self.ip_addresses = [
            "192.168.1.1",
            "10.0.0.1",
            "203.0.113.1",
            "198.51.100.1",
            "192.168.1.100",
            "10.0.0.50",
        ]

        self.device_ids = [f"device_{i:03d}" for i in range(1, 51)]  # 50 devices

        self.card_numbers = [f"{random.randint(1000, 9999)}" for _ in range(20)]

    def generate_legitimate_transaction(
        self,
        user_id: str = None,
        timestamp: datetime = None
    ) -> Transaction:
        """Generate a normal, legitimate transaction."""
        if not user_id:
            user_id = random.choice(self.user_ids)

        if not timestamp:
            timestamp = datetime.now()

        merchant, category = random.choice(self.merchants)
        zip_code = random.choice(self.zip_codes)

        # Normal transaction amounts
        if category in ["grocery", "fuel", "food"]:
            amount = round(random.uniform(5, 150), 2)
        elif category == "retail":
            amount = round(random.uniform(20, 500), 2)
        else:  # electronics
            amount = round(random.uniform(50, 800), 2)

        txn_id = f"txn_{self.transaction_counter:05d}"
        self.transaction_counter += 1

        return Transaction(
            transaction_id=txn_id,
            user_id=user_id,
            amount=amount,
            currency="USD",
            merchant=merchant,
            merchant_category=category,
            timestamp=timestamp.isoformat(),
            card_last_four=random.choice(self.card_numbers),
            device_id=random.choice(self.device_ids[:10]),  # Use common devices
            ip_address=random.choice(self.ip_addresses[:3]),  # Use common IPs
            billing_zip=zip_code,
            shipping_zip=zip_code,  # Same as billing
            cvv_provided=True,
            three_d_secure=random.choice([True, False]),
        )

    def generate_velocity_abuse_fraud(
        self,
        user_id: str = None,
        base_timestamp: datetime = None
    ) -> List[Transaction]:
        """
        Generate velocity abuse fraud pattern.
        Multiple rapid transactions in short time.
        """
        if not user_id:
            user_id = random.choice(self.user_ids)

        if not base_timestamp:
            base_timestamp = datetime.now()

        transactions = []

        # Generate 8 transactions within 5 minutes
        for i in range(8):
            timestamp = base_timestamp + timedelta(seconds=i * 30)  # Every 30 seconds
            merchant, category = random.choice(self.merchants)

            txn_id = f"txn_{self.transaction_counter:05d}"
            self.transaction_counter += 1

            txn = Transaction(
                transaction_id=txn_id,
                user_id=user_id,
                amount=round(random.uniform(50, 300), 2),
                currency="USD",
                merchant=merchant,
                merchant_category=category,
                timestamp=timestamp.isoformat(),
                card_last_four=random.choice(self.card_numbers),
                device_id=random.choice(self.device_ids),
                ip_address=random.choice(self.ip_addresses),
                billing_zip=random.choice(self.zip_codes),
                shipping_zip=random.choice(self.zip_codes),
                cvv_provided=True,
                three_d_secure=False,
            )
            transactions.append(txn)

        return transactions

    def generate_geographic_impossible_fraud(
        self,
        user_id: str = None,
        base_timestamp: datetime = None
    ) -> List[Transaction]:
        """
        Generate geographic impossible fraud pattern.
        Transactions from impossible locations within short time.
        """
        if not user_id:
            user_id = random.choice(self.user_ids)

        if not base_timestamp:
            base_timestamp = datetime.now()

        transactions = []

        # Transaction 1: New York
        txn1_id = f"txn_{self.transaction_counter:05d}"
        self.transaction_counter += 1

        txn1 = Transaction(
            transaction_id=txn1_id,
            user_id=user_id,
            amount=round(random.uniform(100, 400), 2),
            currency="USD",
            merchant="Store A",
            merchant_category="retail",
            timestamp=base_timestamp.isoformat(),
            card_last_four=random.choice(self.card_numbers),
            device_id=f"device_ny_{random.randint(1,100)}",
            ip_address="192.168.1.1",  # NY IP
            billing_zip="10001",  # New York
            shipping_zip="10001",
            cvv_provided=True,
            three_d_secure=False,
        )
        transactions.append(txn1)

        # Transaction 2: San Francisco (30 minutes later - impossible!)
        txn2_timestamp = base_timestamp + timedelta(minutes=30)
        txn2_id = f"txn_{self.transaction_counter:05d}"
        self.transaction_counter += 1

        txn2 = Transaction(
            transaction_id=txn2_id,
            user_id=user_id,
            amount=round(random.uniform(100, 400), 2),
            currency="USD",
            merchant="Store B",
            merchant_category="retail",
            timestamp=txn2_timestamp.isoformat(),
            card_last_four=random.choice(self.card_numbers),
            device_id=f"device_sf_{random.randint(1,100)}",
            ip_address="10.0.0.1",  # SF IP
            billing_zip="10001",  # Still NY billing
            shipping_zip="94102",  # SF shipping
            cvv_provided=True,
            three_d_secure=False,
        )
        transactions.append(txn2)

        return transactions

    def generate_amount_anomaly_fraud(
        self,
        user_id: str = None,
        timestamp: datetime = None
    ) -> Transaction:
        """
        Generate amount anomaly fraud.
        Unusually large transaction for the user.
        """
        if not user_id:
            user_id = random.choice(self.user_ids)

        if not timestamp:
            timestamp = datetime.now()

        # Extremely high amount (unusual)
        amount = round(random.uniform(2500, 5000), 2)

        txn_id = f"txn_{self.transaction_counter:05d}"
        self.transaction_counter += 1

        return Transaction(
            transaction_id=txn_id,
            user_id=user_id,
            amount=amount,
            currency="USD",
            merchant="Luxury Store",
            merchant_category="electronics",
            timestamp=timestamp.isoformat(),
            card_last_four=random.choice(self.card_numbers),
            device_id=random.choice(self.device_ids),
            ip_address=random.choice(self.ip_addresses),
            billing_zip=random.choice(self.zip_codes),
            shipping_zip=random.choice(self.zip_codes),
            cvv_provided=True,
            three_d_secure=False,
        )

    def generate_account_takeover_fraud(
        self,
        user_id: str = None,
        timestamp: datetime = None
    ) -> Transaction:
        """
        Generate account takeover fraud pattern.
        New device, different location, suspicious behavior.
        """
        if not user_id:
            user_id = random.choice(self.user_ids)

        if not timestamp:
            timestamp = datetime.now()

        txn_id = f"txn_{self.transaction_counter:05d}"
        self.transaction_counter += 1

        # Completely new device
        new_device = f"suspicious_device_{random.randint(1000, 9999)}"

        # Different location
        billing_zip = random.choice(self.zip_codes)
        shipping_zip = random.choice([z for z in self.zip_codes if z != billing_zip])

        return Transaction(
            transaction_id=txn_id,
            user_id=user_id,
            amount=round(random.uniform(500, 1500), 2),
            currency="USD",
            merchant="Electronics Store",
            merchant_category="electronics",
            timestamp=timestamp.isoformat(),
            card_last_four=random.choice(self.card_numbers),
            device_id=new_device,
            ip_address=random.choice(self.ip_addresses),
            billing_zip=billing_zip,
            shipping_zip=shipping_zip,
            cvv_provided=False,  # No CVV
            three_d_secure=False,
        )

    def generate_card_testing_fraud(
        self,
        user_id: str = None,
        base_timestamp: datetime = None
    ) -> List[Transaction]:
        """
        Generate card testing fraud pattern.
        Multiple small transactions to test stolen card.
        """
        if not user_id:
            user_id = random.choice(self.user_ids)

        if not base_timestamp:
            base_timestamp = datetime.now()

        transactions = []

        # Generate 5 small transactions
        small_amounts = [1.00, 2.00, 0.50, 5.00, 3.00]

        for i, amount in enumerate(small_amounts):
            timestamp = base_timestamp + timedelta(minutes=i * 2)
            merchant, category = random.choice(self.merchants)

            txn_id = f"txn_{self.transaction_counter:05d}"
            self.transaction_counter += 1

            txn = Transaction(
                transaction_id=txn_id,
                user_id=user_id,
                amount=amount,
                currency="USD",
                merchant=merchant,
                merchant_category=category,
                timestamp=timestamp.isoformat(),
                card_last_four=random.choice(self.card_numbers),
                device_id=random.choice(self.device_ids),
                ip_address=random.choice(self.ip_addresses),
                billing_zip=random.choice(self.zip_codes),
                shipping_zip=random.choice(self.zip_codes),
                cvv_provided=random.choice([True, False]),
                three_d_secure=False,
            )
            transactions.append(txn)

        return transactions

    def generate_test_dataset(
        self,
        total_transactions: int = 50,
        fraud_percentage: float = 0.10
    ) -> List[Transaction]:
        """
        Generate a complete test dataset with mix of legitimate and fraud.

        Args:
            total_transactions: Total number of transactions to generate
            fraud_percentage: Percentage of fraudulent transactions (0.0-1.0)

        Returns:
            List of transactions
        """
        transactions = []
        fraud_count = int(total_transactions * fraud_percentage)
        legitimate_count = total_transactions - fraud_count

        base_timestamp = datetime.now() - timedelta(days=7)

        # Generate legitimate transactions
        print(f"Generating {legitimate_count} legitimate transactions...")
        for i in range(legitimate_count):
            timestamp = base_timestamp + timedelta(
                hours=random.randint(0, 168),  # Random time in past week
                minutes=random.randint(0, 59)
            )
            txn = self.generate_legitimate_transaction(timestamp=timestamp)
            transactions.append(txn)

        # Generate fraud transactions (distribute across patterns)
        print(f"Generating {fraud_count} fraudulent transactions...")

        patterns_per_type = fraud_count // 5
        remaining = fraud_count % 5

        # Velocity abuse
        for _ in range(patterns_per_type):
            timestamp = base_timestamp + timedelta(days=random.randint(0, 6))
            fraud_txns = self.generate_velocity_abuse_fraud(base_timestamp=timestamp)
            transactions.extend(fraud_txns[:2])  # Add first 2 from the pattern

        # Geographic impossible
        for _ in range(patterns_per_type):
            timestamp = base_timestamp + timedelta(days=random.randint(0, 6))
            fraud_txns = self.generate_geographic_impossible_fraud(base_timestamp=timestamp)
            transactions.extend(fraud_txns)

        # Amount anomaly
        for _ in range(patterns_per_type):
            timestamp = base_timestamp + timedelta(days=random.randint(0, 6))
            txn = self.generate_amount_anomaly_fraud(timestamp=timestamp)
            transactions.append(txn)

        # Account takeover
        for _ in range(patterns_per_type):
            timestamp = base_timestamp + timedelta(days=random.randint(0, 6))
            txn = self.generate_account_takeover_fraud(timestamp=timestamp)
            transactions.append(txn)

        # Card testing
        for _ in range(patterns_per_type):
            timestamp = base_timestamp + timedelta(days=random.randint(0, 6))
            fraud_txns = self.generate_card_testing_fraud(base_timestamp=timestamp)
            transactions.extend(fraud_txns[:2])  # Add first 2

        # Add remaining to random patterns
        for _ in range(remaining):
            timestamp = base_timestamp + timedelta(days=random.randint(0, 6))
            txn = self.generate_amount_anomaly_fraud(timestamp=timestamp)
            transactions.append(txn)

        # Sort by timestamp
        transactions.sort(key=lambda t: t.timestamp)

        print(f"✓ Generated {len(transactions)} total transactions")

        return transactions


def save_transactions_to_json(transactions: List[Transaction], filename: str) -> None:
    """Save transactions to JSON file."""
    data = [txn.to_dict() for txn in transactions]

    filepath = os.path.join(os.path.dirname(__file__), filename)

    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"✓ Saved transactions to {filepath}")


def main():
    """Generate and save test data."""
    generator = TransactionDataGenerator()

    # Generate dataset
    transactions = generator.generate_test_dataset(
        total_transactions=50,
        fraud_percentage=0.10  # 10% fraud rate
    )

    # Save to JSON
    save_transactions_to_json(transactions, "test_transactions.json")

    print(f"\n{'='*60}")
    print("Test Data Generation Complete!")
    print(f"{'='*60}")
    print(f"Total Transactions: {len(transactions)}")
    print(f"File: data/test_transactions.json")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
