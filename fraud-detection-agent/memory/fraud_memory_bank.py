"""
Fraud Memory Bank for storing and retrieving fraud patterns, user profiles, and transaction history.
Implements session management and persistent memory for the fraud detection system.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict
import json

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.transaction import (
    Transaction,
    FraudPattern,
    UserProfile,
    FraudDecision,
    FraudType,
)


class FraudMemoryBank:
    """
    Memory bank for fraud detection system.
    Stores user profiles, transaction history, fraud patterns, and decisions.
    """

    def __init__(self):
        # User profiles indexed by user_id
        self.user_profiles: Dict[str, UserProfile] = {}

        # Transaction history indexed by user_id
        self.transaction_history: Dict[str, List[Transaction]] = defaultdict(list)

        # All transactions (for system-wide analysis)
        self.all_transactions: List[Transaction] = []

        # Fraud patterns database
        self.fraud_patterns: Dict[str, FraudPattern] = {}

        # Fraud decisions history
        self.fraud_decisions: Dict[str, FraudDecision] = {}

        # Session data (transaction_id -> session_info)
        self.sessions: Dict[str, Dict[str, Any]] = {}

        # Manual review queue
        self.manual_review_queue: List[str] = []  # transaction_ids

        # Initialize with common fraud patterns
        self._initialize_fraud_patterns()

    def _initialize_fraud_patterns(self) -> None:
        """Initialize the memory bank with known fraud patterns."""
        patterns = [
            FraudPattern(
                pattern_id="VEL001",
                pattern_type=FraudType.VELOCITY_ABUSE,
                description="Multiple rapid transactions in short time",
                indicators=[
                    "5+ transactions within 1 minute",
                    "20+ transactions within 1 hour",
                    "Different merchants in rapid succession"
                ],
                severity=0.9,
                created_at=datetime.now().isoformat(),
            ),
            FraudPattern(
                pattern_id="GEO001",
                pattern_type=FraudType.GEOGRAPHIC_IMPOSSIBLE,
                description="Transactions from impossible geographic locations",
                indicators=[
                    "Transactions from different countries within minutes",
                    "Distance requires >900 km/h travel speed",
                    "IP location far from billing address"
                ],
                severity=0.95,
                created_at=datetime.now().isoformat(),
            ),
            FraudPattern(
                pattern_id="AMT001",
                pattern_type=FraudType.AMOUNT_ANOMALY,
                description="Transaction amount significantly differs from user pattern",
                indicators=[
                    "Amount >3x user average",
                    "First large transaction for new account",
                    "Round number high-value transaction"
                ],
                severity=0.7,
                created_at=datetime.now().isoformat(),
            ),
            FraudPattern(
                pattern_id="ATO001",
                pattern_type=FraudType.ACCOUNT_TAKEOVER,
                description="Behavioral changes indicating account takeover",
                indicators=[
                    "New device after long inactivity",
                    "Different location than usual",
                    "Changed shipping address",
                    "Unusual merchant category"
                ],
                severity=0.85,
                created_at=datetime.now().isoformat(),
            ),
            FraudPattern(
                pattern_id="CARD001",
                pattern_type=FraudType.CARD_TESTING,
                description="Multiple small transactions to test stolen card",
                indicators=[
                    "Multiple transactions <$5",
                    "Different merchants in short time",
                    "Transactions with round amounts ($1, $2, $5)"
                ],
                severity=0.8,
                created_at=datetime.now().isoformat(),
            ),
        ]

        for pattern in patterns:
            self.fraud_patterns[pattern.pattern_id] = pattern

    def add_transaction(self, transaction: Transaction) -> None:
        """
        Add a transaction to memory.

        Args:
            transaction: Transaction to add
        """
        # Add to user's transaction history
        self.transaction_history[transaction.user_id].append(transaction)

        # Add to all transactions
        self.all_transactions.append(transaction)

        # Update user profile
        self._update_user_profile(transaction)

    def get_user_profile(self, user_id: str) -> Optional[UserProfile]:
        """
        Get user profile by user_id.

        Args:
            user_id: User identifier

        Returns:
            UserProfile if exists, None otherwise
        """
        return self.user_profiles.get(user_id)

    def get_transaction_history(
        self,
        user_id: str,
        limit: Optional[int] = None,
        hours: Optional[int] = None
    ) -> List[Transaction]:
        """
        Get transaction history for a user.

        Args:
            user_id: User identifier
            limit: Maximum number of transactions to return
            hours: Only return transactions from last N hours

        Returns:
            List of transactions
        """
        transactions = self.transaction_history.get(user_id, [])

        # Filter by time if specified
        if hours:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            transactions = [
                t for t in transactions
                if t.get_timestamp() >= cutoff_time
            ]

        # Sort by timestamp (newest first)
        transactions.sort(key=lambda t: t.get_timestamp(), reverse=True)

        # Apply limit if specified
        if limit:
            transactions = transactions[:limit]

        return transactions

    def _update_user_profile(self, transaction: Transaction) -> None:
        """
        Update or create user profile based on transaction.

        Args:
            transaction: Transaction to process
        """
        user_id = transaction.user_id

        if user_id not in self.user_profiles:
            # Create new profile
            self.user_profiles[user_id] = UserProfile(
                user_id=user_id,
                total_transactions=0,
                average_transaction_amount=0.0,
                typical_merchants=[],
                known_devices=[],
                known_ip_addresses=[],
                typical_locations=[],
                account_age_days=0,
                last_transaction_timestamp=None,
                fraud_history_count=0,
                successful_transactions_count=0,
            )

        profile = self.user_profiles[user_id]

        # Update transaction count
        profile.total_transactions += 1

        # Update average transaction amount
        total_amount = (
            profile.average_transaction_amount * (profile.total_transactions - 1) +
            transaction.amount
        )
        profile.average_transaction_amount = total_amount / profile.total_transactions

        # Update known merchants
        if transaction.merchant not in profile.typical_merchants:
            profile.typical_merchants.append(transaction.merchant)
            # Keep only last 20 merchants
            profile.typical_merchants = profile.typical_merchants[-20:]

        # Update known devices
        if transaction.device_id not in profile.known_devices:
            profile.known_devices.append(transaction.device_id)
            # Keep only last 10 devices
            profile.known_devices = profile.known_devices[-10:]

        # Update known IPs
        if transaction.ip_address not in profile.known_ip_addresses:
            profile.known_ip_addresses.append(transaction.ip_address)
            # Keep only last 15 IPs
            profile.known_ip_addresses = profile.known_ip_addresses[-15:]

        # Update typical locations
        location = f"{transaction.billing_zip}"
        if location not in profile.typical_locations:
            profile.typical_locations.append(location)
            # Keep only last 5 locations
            profile.typical_locations = profile.typical_locations[-5:]

        # Update last transaction timestamp
        profile.last_transaction_timestamp = transaction.timestamp

        # Update account age (simplified - based on first transaction)
        if profile.total_transactions == 1:
            # First transaction, account age is 0
            profile.account_age_days = 0
        else:
            # Calculate from first transaction
            first_txn = self.transaction_history[user_id][0]
            age_delta = transaction.get_timestamp() - first_txn.get_timestamp()
            profile.account_age_days = age_delta.days

    def add_fraud_decision(self, decision: FraudDecision) -> None:
        """
        Store fraud detection decision.

        Args:
            decision: FraudDecision to store
        """
        self.fraud_decisions[decision.transaction_id] = decision

        # Add to manual review queue if needed
        from models.transaction import DecisionType
        if decision.decision == DecisionType.MANUAL_REVIEW:
            self.manual_review_queue.append(decision.transaction_id)

    def update_from_manual_review(
        self,
        transaction_id: str,
        is_fraud: bool
    ) -> None:
        """
        Update memory based on manual review outcome.

        Args:
            transaction_id: Transaction identifier
            is_fraud: Whether transaction was confirmed as fraud
        """
        # Get the original decision
        if transaction_id not in self.fraud_decisions:
            return

        decision = self.fraud_decisions[transaction_id]

        # Find the transaction
        transaction = None
        for txn in self.all_transactions:
            if txn.transaction_id == transaction_id:
                transaction = txn
                break

        if not transaction:
            return

        # Update user profile
        profile = self.user_profiles.get(transaction.user_id)
        if profile:
            if is_fraud:
                profile.fraud_history_count += 1
            else:
                profile.successful_transactions_count += 1

        # Remove from manual review queue
        if transaction_id in self.manual_review_queue:
            self.manual_review_queue.remove(transaction_id)

    def get_fraud_patterns(
        self,
        fraud_type: Optional[FraudType] = None
    ) -> List[FraudPattern]:
        """
        Get fraud patterns, optionally filtered by type.

        Args:
            fraud_type: Optional fraud type to filter by

        Returns:
            List of fraud patterns
        """
        patterns = list(self.fraud_patterns.values())

        if fraud_type:
            patterns = [p for p in patterns if p.pattern_type == fraud_type]

        # Sort by severity (highest first)
        patterns.sort(key=lambda p: p.severity, reverse=True)

        return patterns

    def create_session(
        self,
        transaction_id: str,
        session_data: Dict[str, Any]
    ) -> None:
        """
        Create a session for a transaction.

        Args:
            transaction_id: Transaction identifier
            session_data: Session data to store
        """
        self.sessions[transaction_id] = {
            "created_at": datetime.now().isoformat(),
            "data": session_data,
        }

    def get_session(self, transaction_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session data for a transaction.

        Args:
            transaction_id: Transaction identifier

        Returns:
            Session data if exists, None otherwise
        """
        return self.sessions.get(transaction_id)

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the memory bank.

        Returns:
            Dictionary with statistics
        """
        total_transactions = len(self.all_transactions)
        total_users = len(self.user_profiles)
        total_decisions = len(self.fraud_decisions)

        # Count decisions by type
        from models.transaction import DecisionType
        decision_counts = {
            "APPROVE": 0,
            "DECLINE": 0,
            "MANUAL_REVIEW": 0,
        }

        for decision in self.fraud_decisions.values():
            decision_counts[decision.decision.value] += 1

        return {
            "total_transactions": total_transactions,
            "total_users": total_users,
            "total_decisions": total_decisions,
            "decision_breakdown": decision_counts,
            "manual_review_queue_size": len(self.manual_review_queue),
            "fraud_patterns_count": len(self.fraud_patterns),
        }

    def export_to_json(self, filepath: str) -> None:
        """
        Export memory bank to JSON file.

        Args:
            filepath: Path to export file
        """
        data = {
            "user_profiles": {
                uid: profile.__dict__
                for uid, profile in self.user_profiles.items()
            },
            "fraud_patterns": {
                pid: pattern.__dict__
                for pid, pattern in self.fraud_patterns.items()
            },
            "statistics": self.get_statistics(),
        }

        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)


# Singleton instance
memory_bank = FraudMemoryBank()
