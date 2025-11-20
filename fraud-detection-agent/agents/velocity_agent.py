"""
Velocity Agent for detecting rapid transaction patterns.
Analyzes transaction frequency and velocity across multiple dimensions.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any
from datetime import datetime

from models.transaction import Transaction, VelocityAnalysis
from tools.velocity_tool import VelocityCalculatorTool
from memory.fraud_memory_bank import memory_bank
from config.settings import config


class VelocityAgent:
    """
    Agent responsible for detecting velocity-based fraud patterns.

    This agent:
    - Calculates transaction velocity per user/card/IP
    - Detects rapid transaction patterns
    - Identifies velocity abuse scenarios
    - Provides velocity risk scoring
    """

    def __init__(self):
        self.name = "VelocityAgent"
        self.velocity_tool = VelocityCalculatorTool()
        self.config = config.velocity_thresholds

    async def analyze(self, transaction: Transaction) -> VelocityAnalysis:
        """
        Analyze transaction for velocity-based fraud indicators.

        Args:
            transaction: Transaction to analyze

        Returns:
            VelocityAnalysis with detailed velocity metrics
        """
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Starting velocity analysis for transaction {transaction.transaction_id}")

        # Get historical transactions for the user
        historical_transactions = memory_bank.get_transaction_history(
            transaction.user_id,
            hours=24  # Look at last 24 hours
        )

        # Calculate velocity metrics
        analysis = self.velocity_tool.calculate_velocity(
            transaction,
            historical_transactions
        )

        # Log findings
        self._log_analysis_results(transaction, analysis)

        return analysis

    def _log_analysis_results(
        self,
        transaction: Transaction,
        analysis: VelocityAnalysis
    ) -> None:
        """Log velocity analysis results."""
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Velocity Analysis Results:")
        print(f"  - Transactions last minute: {analysis.transactions_last_minute}")
        print(f"  - Transactions last hour: {analysis.transactions_last_hour}")
        print(f"  - Transactions last day: {analysis.transactions_last_day}")
        print(f"  - Amount last hour: ${analysis.amount_last_hour:.2f}")
        print(f"  - Amount last day: ${analysis.amount_last_day:.2f}")
        print(f"  - Velocity risk score: {analysis.velocity_risk_score:.3f}")

        if analysis.velocity_exceeded:
            print(f"  ⚠️  VELOCITY THRESHOLD EXCEEDED!")
            for violation in analysis.violation_details:
                print(f"    - {violation}")
        else:
            print(f"  ✓ Velocity within normal limits")

    def get_agent_metadata(self) -> Dict[str, Any]:
        """Get agent metadata for orchestrator."""
        return {
            "name": self.name,
            "type": "parallel",
            "description": "Detects rapid transaction patterns and velocity abuse",
            "capabilities": [
                "Transaction velocity calculation",
                "Time-based fraud detection",
                "Multi-dimensional velocity tracking",
            ]
        }


# For backwards compatibility and ADK integration
async def velocity_agent_analyze(transaction_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Standalone function for velocity analysis.

    Args:
        transaction_data: Transaction as dictionary

    Returns:
        VelocityAnalysis as dictionary
    """
    agent = VelocityAgent()
    transaction = Transaction.from_dict(transaction_data)
    analysis = await agent.analyze(transaction)

    from dataclasses import asdict
    return asdict(analysis)
