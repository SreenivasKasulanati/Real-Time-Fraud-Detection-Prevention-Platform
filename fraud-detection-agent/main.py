"""
Main Orchestrator for Real-Time Fraud Detection Platform.
Coordinates multi-agent fraud detection with parallel and sequential execution.

This orchestrator demonstrates:
1. Multi-agent coordination (Orchestrator pattern)
2. Parallel agent execution (Velocity, Pattern, Device agents run simultaneously)
3. Sequential agent execution (Risk Scoring → Decision Fusion)
4. Session management and memory
5. Custom tools integration
"""

import asyncio
import sys
import os
from typing import List, Dict, Any
from datetime import datetime
import time

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.transaction import Transaction, FraudDecision
from agents.velocity_agent import VelocityAgent
from agents.pattern_agent import PatternRecognitionAgent
from agents.device_agent import DeviceIntelligenceAgent
from agents.risk_agent import RiskScoringAgent
from agents.decision_agent import DecisionFusionAgent
from agents.feedback_agent import FeedbackLoopAgent
from memory.fraud_memory_bank import memory_bank
from config.settings import config


class FraudDetectionOrchestrator:
    """
    Main orchestrator for fraud detection system.

    Coordinates:
    1. PARALLEL execution: Velocity, Pattern, Device agents run simultaneously
    2. SEQUENTIAL execution: Risk Scoring agent aggregates results
    3. SEQUENTIAL execution: Decision Fusion agent makes final call
    4. Feedback Loop: Processes manual review outcomes
    """

    def __init__(self):
        self.name = "FraudDetectionOrchestrator"

        # Initialize all agents
        self.velocity_agent = VelocityAgent()
        self.pattern_agent = PatternRecognitionAgent()
        self.device_agent = DeviceIntelligenceAgent()
        self.risk_agent = RiskScoringAgent()
        self.decision_agent = DecisionFusionAgent()
        self.feedback_agent = FeedbackLoopAgent()

        # Configuration
        self.timeout = config.parallel_agent_timeout_seconds

        print(f"\n{'='*80}")
        print(f"🚀 Real-Time Fraud Detection Platform - INITIALIZED")
        print(f"{'='*80}")
        print(f"  Orchestrator: {self.name}")
        print(f"  Parallel Agents: Velocity, Pattern Recognition, Device Intelligence")
        print(f"  Sequential Agents: Risk Scoring → Decision Fusion")
        print(f"  Feedback Loop: Active")
        print(f"  Gemini AI: {'Enabled' if self.pattern_agent.gemini_available else 'Disabled (using rule-based)'}")
        print(f"{'='*80}\n")

    async def process_transaction(self, transaction: Transaction) -> FraudDecision:
        """
        Process a transaction through the fraud detection pipeline.

        Pipeline:
        1. Add transaction to memory
        2. PARALLEL: Run Velocity, Pattern, Device agents
        3. SEQUENTIAL: Run Risk Scoring agent
        4. SEQUENTIAL: Run Decision Fusion agent
        5. Store decision and return

        Args:
            transaction: Transaction to process

        Returns:
            FraudDecision with final verdict
        """
        start_time = time.time()

        print(f"\n{'*'*80}")
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Processing Transaction {transaction.transaction_id}")
        print(f"{'*'*80}")
        print(f"  User: {transaction.user_id}")
        print(f"  Amount: ${transaction.amount:.2f} {transaction.currency}")
        print(f"  Merchant: {transaction.merchant} ({transaction.merchant_category})")
        print(f"  Device: {transaction.device_id}")
        print(f"  IP: {transaction.ip_address}")
        print(f"{'*'*80}\n")

        # Step 1: Add transaction to memory (before analysis)
        memory_bank.add_transaction(transaction)

        # Create session for this transaction
        memory_bank.create_session(
            transaction.transaction_id,
            {
                "start_time": datetime.now().isoformat(),
                "user_id": transaction.user_id,
                "amount": transaction.amount,
            }
        )

        # Step 2: PARALLEL EXECUTION - Run analysis agents simultaneously
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Starting parallel agent execution...")

        try:
            # Execute agents in parallel with timeout
            velocity_analysis, pattern_analysis, device_analysis = await asyncio.gather(
                self.velocity_agent.analyze(transaction),
                self.pattern_agent.analyze(transaction),
                self.device_agent.analyze(transaction),
                return_exceptions=False
            )

            print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: ✓ Parallel agent execution completed")

        except asyncio.TimeoutError:
            print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: ⚠️ Timeout in parallel agent execution")
            raise
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: ❌ Error in parallel agent execution: {e}")
            raise

        # Step 3: SEQUENTIAL EXECUTION - Risk Scoring Agent
        print(f"\n[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Starting sequential execution - Risk Scoring...")

        risk_analysis = await self.risk_agent.analyze(
            transaction,
            velocity_analysis,
            pattern_analysis,
            device_analysis
        )

        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: ✓ Risk scoring completed")

        # Step 4: SEQUENTIAL EXECUTION - Decision Fusion Agent
        print(f"\n[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Starting sequential execution - Decision Fusion...")

        # Calculate processing time
        processing_time_ms = (time.time() - start_time) * 1000

        decision = await self.decision_agent.make_decision(
            transaction,
            velocity_analysis,
            pattern_analysis,
            risk_analysis,
            device_analysis,
            processing_time_ms
        )

        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: ✓ Decision fusion completed")

        # Step 5: Store decision in memory
        memory_bank.add_fraud_decision(decision)

        return decision

    async def process_batch(
        self,
        transactions: List[Transaction],
        max_concurrent: int = 5
    ) -> List[FraudDecision]:
        """
        Process multiple transactions with controlled concurrency.

        Args:
            transactions: List of transactions to process
            max_concurrent: Maximum concurrent transactions to process

        Returns:
            List of fraud decisions
        """
        print(f"\n[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Processing batch of {len(transactions)} transactions")
        print(f"  Max concurrent: {max_concurrent}")

        decisions = []
        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_with_semaphore(txn: Transaction) -> FraudDecision:
            async with semaphore:
                return await self.process_transaction(txn)

        # Process all transactions with concurrency control
        tasks = [process_with_semaphore(txn) for txn in transactions]
        decisions = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out exceptions
        successful_decisions = [d for d in decisions if isinstance(d, FraudDecision)]
        failed_count = len(decisions) - len(successful_decisions)

        print(f"\n[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Batch processing completed")
        print(f"  Successful: {len(successful_decisions)}")
        print(f"  Failed: {failed_count}")

        return successful_decisions

    async def process_manual_review_feedback(
        self,
        transaction_id: str,
        is_fraud: bool,
        reviewer_notes: str = ""
    ) -> Dict[str, Any]:
        """
        Process feedback from manual review.

        Args:
            transaction_id: Transaction identifier
            is_fraud: Whether transaction was confirmed as fraud
            reviewer_notes: Optional reviewer notes

        Returns:
            Feedback processing results
        """
        return await self.feedback_agent.process_feedback(
            transaction_id, is_fraud, reviewer_notes
        )

    def get_system_statistics(self) -> Dict[str, Any]:
        """Get comprehensive system statistics."""
        memory_stats = memory_bank.get_statistics()
        feedback_report = self.feedback_agent.generate_feedback_report()

        return {
            "memory_statistics": memory_stats,
            "feedback_report": feedback_report,
            "configuration": {
                "parallel_timeout_seconds": self.timeout,
                "auto_approve_threshold": config.decision_thresholds.auto_approve_threshold,
                "manual_review_threshold": config.decision_thresholds.manual_review_threshold,
            }
        }

    def print_statistics(self) -> None:
        """Print system statistics to console."""
        stats = self.get_system_statistics()

        print(f"\n{'='*80}")
        print(f"📊 FRAUD DETECTION SYSTEM STATISTICS")
        print(f"{'='*80}")

        memory_stats = stats['memory_statistics']
        print(f"\nMemory Statistics:")
        print(f"  Total Transactions: {memory_stats['total_transactions']}")
        print(f"  Total Users: {memory_stats['total_users']}")
        print(f"  Total Decisions: {memory_stats['total_decisions']}")

        print(f"\nDecision Breakdown:")
        for decision_type, count in memory_stats['decision_breakdown'].items():
            percentage = (count / max(memory_stats['total_decisions'], 1)) * 100
            print(f"  {decision_type}: {count} ({percentage:.1f}%)")

        print(f"\nFraud Patterns:")
        print(f"  Total Patterns: {memory_stats['fraud_patterns_count']}")
        print(f"  Manual Review Queue: {memory_stats['manual_review_queue_size']}")

        feedback_report = stats['feedback_report']
        print(f"\nFeedback Loop:")
        print(f"  Total Feedback Processed: {feedback_report['total_feedback_processed']}")
        print(f"  Learned Patterns: {feedback_report['learned_patterns_count']}")
        print(f"  Manual Review Rate: {feedback_report['manual_review_rate']:.1%}")

        print(f"{'='*80}\n")


async def main():
    """
    Main entry point for testing the orchestrator.
    """
    # Create orchestrator
    orchestrator = FraudDetectionOrchestrator()

    # Example transaction (legitimate)
    transaction1 = Transaction(
        transaction_id="txn_001",
        user_id="user_123",
        amount=49.99,
        currency="USD",
        merchant="Amazon",
        merchant_category="retail",
        timestamp=datetime.now().isoformat(),
        card_last_four="4532",
        device_id="device_abc",
        ip_address="192.168.1.1",
        billing_zip="10001",
        shipping_zip="10001",
        cvv_provided=True,
        three_d_secure=False,
    )

    # Process transaction
    decision1 = await orchestrator.process_transaction(transaction1)

    # Example transaction (suspicious)
    transaction2 = Transaction(
        transaction_id="txn_002",
        user_id="user_123",
        amount=1299.99,
        currency="USD",
        merchant="Electronics Store",
        merchant_category="electronics",
        timestamp=datetime.now().isoformat(),
        card_last_four="4532",
        device_id="suspicious_device_xyz",
        ip_address="10.0.0.1",
        billing_zip="10001",
        shipping_zip="94102",  # Different shipping address
        cvv_provided=False,
        three_d_secure=False,
    )

    # Process transaction
    decision2 = await orchestrator.process_transaction(transaction2)

    # Print statistics
    orchestrator.print_statistics()

    print("\n✅ Orchestrator test completed successfully!")


if __name__ == "__main__":
    # Run the orchestrator
    asyncio.run(main())
