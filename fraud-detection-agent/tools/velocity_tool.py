"""
Velocity Calculator Tool for fraud detection.
Calculates transaction velocity per user/card/IP and detects rapid transaction patterns.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any
from collections import defaultdict

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.transaction import Transaction, VelocityAnalysis
from config.settings import config


class VelocityCalculatorTool:
    """
    Custom tool for calculating transaction velocity.
    Tracks transactions across multiple dimensions: user, card, IP address.
    """

    def __init__(self):
        self.transaction_history: List[Transaction] = []
        self.velocity_config = config.velocity_thresholds

    def calculate_velocity(
        self,
        transaction: Transaction,
        historical_transactions: List[Transaction]
    ) -> VelocityAnalysis:
        """
        Calculate velocity metrics for a transaction.

        Args:
            transaction: Current transaction to analyze
            historical_transactions: List of historical transactions for the user

        Returns:
            VelocityAnalysis with detailed velocity metrics
        """
        current_time = transaction.get_timestamp()

        # Time windows
        one_minute_ago = current_time - timedelta(minutes=1)
        one_hour_ago = current_time - timedelta(hours=1)
        one_day_ago = current_time - timedelta(days=1)

        # Filter transactions by time windows
        txns_last_minute = self._filter_by_time(
            historical_transactions, one_minute_ago, current_time, transaction.user_id
        )
        txns_last_hour = self._filter_by_time(
            historical_transactions, one_hour_ago, current_time, transaction.user_id
        )
        txns_last_day = self._filter_by_time(
            historical_transactions, one_day_ago, current_time, transaction.user_id
        )

        # Calculate counts
        count_minute = len(txns_last_minute)
        count_hour = len(txns_last_hour)
        count_day = len(txns_last_day)

        # Calculate amounts
        amount_hour = sum(t.amount for t in txns_last_hour)
        amount_day = sum(t.amount for t in txns_last_day)

        # Check for violations
        violations = []
        velocity_exceeded = False

        if count_minute > self.velocity_config.max_transactions_per_minute:
            violations.append(
                f"Exceeded max transactions per minute: {count_minute} > {self.velocity_config.max_transactions_per_minute}"
            )
            velocity_exceeded = True

        if count_hour > self.velocity_config.max_transactions_per_hour:
            violations.append(
                f"Exceeded max transactions per hour: {count_hour} > {self.velocity_config.max_transactions_per_hour}"
            )
            velocity_exceeded = True

        if count_day > self.velocity_config.max_transactions_per_day:
            violations.append(
                f"Exceeded max transactions per day: {count_day} > {self.velocity_config.max_transactions_per_day}"
            )
            velocity_exceeded = True

        if amount_hour > self.velocity_config.max_amount_per_hour:
            violations.append(
                f"Exceeded max amount per hour: ${amount_hour:.2f} > ${self.velocity_config.max_amount_per_hour:.2f}"
            )
            velocity_exceeded = True

        if amount_day > self.velocity_config.max_amount_per_day:
            violations.append(
                f"Exceeded max amount per day: ${amount_day:.2f} > ${self.velocity_config.max_amount_per_day:.2f}"
            )
            velocity_exceeded = True

        # Calculate velocity risk score (0.0 to 1.0)
        velocity_risk_score = self._calculate_velocity_risk_score(
            count_minute, count_hour, count_day,
            amount_hour, amount_day
        )

        return VelocityAnalysis(
            transactions_last_minute=count_minute,
            transactions_last_hour=count_hour,
            transactions_last_day=count_day,
            amount_last_hour=amount_hour,
            amount_last_day=amount_day,
            velocity_risk_score=velocity_risk_score,
            velocity_exceeded=velocity_exceeded,
            violation_details=violations,
        )

    def _filter_by_time(
        self,
        transactions: List[Transaction],
        start_time: datetime,
        end_time: datetime,
        user_id: str,
    ) -> List[Transaction]:
        """Filter transactions by time window and user."""
        return [
            t for t in transactions
            if t.user_id == user_id
            and start_time <= t.get_timestamp() < end_time
        ]

    def _calculate_velocity_risk_score(
        self,
        count_minute: int,
        count_hour: int,
        count_day: int,
        amount_hour: float,
        amount_day: float,
    ) -> float:
        """
        Calculate a normalized velocity risk score (0.0 to 1.0).
        Higher scores indicate higher risk.
        """
        # Calculate ratios against thresholds
        minute_ratio = min(count_minute / self.velocity_config.max_transactions_per_minute, 1.0)
        hour_ratio = min(count_hour / self.velocity_config.max_transactions_per_hour, 1.0)
        day_ratio = min(count_day / self.velocity_config.max_transactions_per_day, 1.0)
        amount_hour_ratio = min(amount_hour / self.velocity_config.max_amount_per_hour, 1.0)
        amount_day_ratio = min(amount_day / self.velocity_config.max_amount_per_day, 1.0)

        # Weighted average with emphasis on shorter time windows
        risk_score = (
            minute_ratio * 0.40 +  # Most critical
            hour_ratio * 0.25 +
            day_ratio * 0.15 +
            amount_hour_ratio * 0.15 +
            amount_day_ratio * 0.05
        )

        return min(risk_score, 1.0)

    def calculate_card_velocity(
        self,
        transaction: Transaction,
        historical_transactions: List[Transaction]
    ) -> Dict[str, Any]:
        """Calculate velocity for specific card number."""
        current_time = transaction.get_timestamp()
        one_hour_ago = current_time - timedelta(hours=1)

        card_txns = [
            t for t in historical_transactions
            if t.card_last_four == transaction.card_last_four
            and one_hour_ago <= t.get_timestamp() < current_time
        ]

        return {
            "card_last_four": transaction.card_last_four,
            "transactions_last_hour": len(card_txns),
            "unique_merchants": len(set(t.merchant for t in card_txns)),
            "total_amount": sum(t.amount for t in card_txns),
        }

    def calculate_ip_velocity(
        self,
        transaction: Transaction,
        historical_transactions: List[Transaction]
    ) -> Dict[str, Any]:
        """Calculate velocity for specific IP address."""
        current_time = transaction.get_timestamp()
        one_hour_ago = current_time - timedelta(hours=1)

        ip_txns = [
            t for t in historical_transactions
            if t.ip_address == transaction.ip_address
            and one_hour_ago <= t.get_timestamp() < current_time
        ]

        return {
            "ip_address": transaction.ip_address,
            "transactions_last_hour": len(ip_txns),
            "unique_users": len(set(t.user_id for t in ip_txns)),
            "unique_cards": len(set(t.card_last_four for t in ip_txns)),
        }


# Tool function interface for ADK
def velocity_calculator_tool(
    transaction_data: Dict[str, Any],
    historical_data: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    ADK-compatible tool function for velocity calculation.

    Args:
        transaction_data: Current transaction as dictionary
        historical_data: List of historical transactions as dictionaries

    Returns:
        Dictionary containing velocity analysis results
    """
    tool = VelocityCalculatorTool()

    # Convert dictionaries to Transaction objects
    transaction = Transaction.from_dict(transaction_data)
    historical_transactions = [Transaction.from_dict(t) for t in historical_data]

    # Calculate velocity
    analysis = tool.calculate_velocity(transaction, historical_transactions)

    # Return as dictionary
    from dataclasses import asdict
    return asdict(analysis)
