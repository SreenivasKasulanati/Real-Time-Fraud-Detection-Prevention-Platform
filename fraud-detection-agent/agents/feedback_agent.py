"""
Feedback Loop Agent for learning from manual review outcomes.
Updates fraud patterns and user profiles based on feedback.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any, List
from datetime import datetime

from models.transaction import FraudDecision, FraudPattern, FraudType
from memory.fraud_memory_bank import memory_bank
from config.settings import config


class FeedbackLoopAgent:
    """
    Agent responsible for learning from manual review outcomes.

    This agent:
    - Processes manual review feedback
    - Updates fraud pattern database
    - Refines user behavioral profiles
    - Improves detection accuracy over time
    """

    def __init__(self):
        self.name = "FeedbackLoopAgent"
        self.feedback_count = 0

    async def process_feedback(
        self,
        transaction_id: str,
        is_fraud: bool,
        reviewer_notes: str = ""
    ) -> Dict[str, Any]:
        """
        Process manual review feedback.

        Args:
            transaction_id: Transaction identifier
            is_fraud: Whether transaction was confirmed as fraud
            reviewer_notes: Optional notes from reviewer

        Returns:
            Dictionary with feedback processing results
        """
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Processing feedback for transaction {transaction_id}")

        self.feedback_count += 1

        # Update memory bank with feedback
        memory_bank.update_from_manual_review(transaction_id, is_fraud)

        # Get the original decision
        decision = memory_bank.fraud_decisions.get(transaction_id)

        if not decision:
            return {
                "success": False,
                "message": f"Transaction {transaction_id} not found",
            }

        # Analyze decision accuracy
        was_correct = self._analyze_decision_accuracy(decision, is_fraud)

        # Update patterns if fraud confirmed
        if is_fraud:
            self._update_fraud_patterns(decision)

        # Log feedback processing
        self._log_feedback(transaction_id, is_fraud, was_correct, reviewer_notes)

        return {
            "success": True,
            "transaction_id": transaction_id,
            "is_fraud": is_fraud,
            "original_decision": decision.decision.value,
            "was_correct": was_correct,
            "feedback_count": self.feedback_count,
        }

    def _analyze_decision_accuracy(
        self,
        decision: FraudDecision,
        is_fraud: bool
    ) -> bool:
        """
        Analyze whether the original decision was correct.

        Args:
            decision: Original fraud decision
            is_fraud: Actual fraud status from review

        Returns:
            True if decision was correct, False otherwise
        """
        from models.transaction import DecisionType

        if is_fraud:
            # Fraud confirmed - DECLINE or MANUAL_REVIEW were correct
            return decision.decision in [DecisionType.DECLINE, DecisionType.MANUAL_REVIEW]
        else:
            # Not fraud - APPROVE or MANUAL_REVIEW were acceptable
            return decision.decision in [DecisionType.APPROVE, DecisionType.MANUAL_REVIEW]

    def _update_fraud_patterns(self, decision: FraudDecision) -> None:
        """
        Update fraud pattern database based on confirmed fraud.

        Args:
            decision: Fraud decision for confirmed fraud case
        """
        # Extract indicators from the decision
        indicators = []

        # Add velocity indicators
        if decision.velocity_analysis and decision.velocity_analysis.velocity_exceeded:
            indicators.extend(decision.velocity_analysis.violation_details)

        # Add pattern indicators
        if decision.pattern_analysis and decision.pattern_analysis.suspicious_indicators:
            indicators.extend(decision.pattern_analysis.suspicious_indicators)

        # Add risk factors
        if decision.risk_analysis and decision.risk_analysis.risk_factors:
            indicators.extend(decision.risk_analysis.risk_factors[:3])

        # Create new pattern if we have indicators
        if indicators and decision.fraud_types:
            for fraud_type in decision.fraud_types:
                if fraud_type != FraudType.NONE:
                    pattern_id = f"AUTO_{fraud_type.value}_{self.feedback_count}"

                    new_pattern = FraudPattern(
                        pattern_id=pattern_id,
                        pattern_type=fraud_type,
                        description=f"Learned pattern from confirmed fraud case {decision.transaction_id}",
                        indicators=indicators[:5],  # Top 5 indicators
                        severity=decision.composite_risk_score,
                        created_at=datetime.now().isoformat(),
                        confidence_threshold=decision.confidence_score,
                    )

                    # Store in memory bank
                    memory_bank.fraud_patterns[pattern_id] = new_pattern

                    print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Created new fraud pattern: {pattern_id}")

    def generate_feedback_report(self) -> Dict[str, Any]:
        """
        Generate a report on feedback processing and model improvement.

        Returns:
            Dictionary with feedback statistics and insights
        """
        stats = memory_bank.get_statistics()

        # Calculate accuracy metrics
        total_decisions = stats['total_decisions']
        manual_reviews = stats['decision_breakdown'].get('MANUAL_REVIEW', 0)

        # Get learned patterns (auto-generated ones)
        learned_patterns = [
            p for p in memory_bank.fraud_patterns.values()
            if p.pattern_id.startswith('AUTO_')
        ]

        report = {
            "total_feedback_processed": self.feedback_count,
            "total_decisions": total_decisions,
            "manual_review_rate": manual_reviews / max(total_decisions, 1),
            "learned_patterns_count": len(learned_patterns),
            "total_fraud_patterns": len(memory_bank.fraud_patterns),
            "pending_reviews": stats['manual_review_queue_size'],
        }

        return report

    def _log_feedback(
        self,
        transaction_id: str,
        is_fraud: bool,
        was_correct: bool,
        reviewer_notes: str
    ) -> None:
        """Log feedback processing."""
        status_symbol = "✅" if was_correct else "❌"
        fraud_label = "FRAUD" if is_fraud else "LEGITIMATE"

        print(f"\n{'-'*60}")
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Feedback Processed")
        print(f"{'-'*60}")
        print(f"  Transaction: {transaction_id}")
        print(f"  Actual Status: {fraud_label}")
        print(f"  Decision Accuracy: {status_symbol} {'Correct' if was_correct else 'Incorrect'}")

        if reviewer_notes:
            print(f"  Reviewer Notes: {reviewer_notes}")

        print(f"  Total Feedback Processed: {self.feedback_count}")
        print(f"{'-'*60}\n")

    async def batch_update_patterns(
        self,
        feedback_batch: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Process a batch of feedback for efficient pattern updates.

        Args:
            feedback_batch: List of feedback dictionaries

        Returns:
            Batch processing results
        """
        results = {
            "processed": 0,
            "fraud_confirmed": 0,
            "legitimate_confirmed": 0,
            "patterns_created": 0,
        }

        for feedback in feedback_batch:
            transaction_id = feedback.get('transaction_id')
            is_fraud = feedback.get('is_fraud', False)
            notes = feedback.get('notes', '')

            result = await self.process_feedback(transaction_id, is_fraud, notes)

            if result['success']:
                results['processed'] += 1
                if is_fraud:
                    results['fraud_confirmed'] += 1
                else:
                    results['legitimate_confirmed'] += 1

        # Count newly created patterns
        learned_patterns = [
            p for p in memory_bank.fraud_patterns.values()
            if p.pattern_id.startswith('AUTO_')
        ]
        results['patterns_created'] = len(learned_patterns)

        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Batch update complete - {results}")

        return results

    def get_agent_metadata(self) -> Dict[str, Any]:
        """Get agent metadata for orchestrator."""
        return {
            "name": self.name,
            "type": "sequential",
            "description": "Learns from manual review feedback",
            "capabilities": [
                "Feedback processing",
                "Pattern learning",
                "Model improvement",
            ]
        }


# For backwards compatibility and ADK integration
async def feedback_agent_process(
    transaction_id: str,
    is_fraud: bool,
    reviewer_notes: str = ""
) -> Dict[str, Any]:
    """
    Standalone function for feedback processing.

    Args:
        transaction_id: Transaction identifier
        is_fraud: Whether transaction was confirmed as fraud
        reviewer_notes: Optional reviewer notes

    Returns:
        Feedback processing results as dictionary
    """
    agent = FeedbackLoopAgent()
    result = await agent.process_feedback(transaction_id, is_fraud, reviewer_notes)
    return result
