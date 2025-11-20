"""
Decision Fusion Agent for making final fraud decisions.
Aggregates all agent results and makes APPROVE/DECLINE/MANUAL_REVIEW decision.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any, List
from datetime import datetime

from models.transaction import (
    Transaction,
    FraudDecision,
    DecisionType,
    FraudType,
    VelocityAnalysis,
    PatternAnalysis,
    RiskAnalysis,
    DeviceAnalysis,
)
from config.settings import config


class DecisionFusionAgent:
    """
    Agent responsible for making final fraud detection decisions.

    This agent:
    - Aggregates results from all analysis agents
    - Makes final APPROVE/DECLINE/MANUAL_REVIEW decision
    - Calculates decision confidence
    - Generates decision explanations
    """

    def __init__(self):
        self.name = "DecisionFusionAgent"
        self.decision_config = config.decision_thresholds

    async def make_decision(
        self,
        transaction: Transaction,
        velocity_analysis: VelocityAnalysis,
        pattern_analysis: PatternAnalysis,
        risk_analysis: RiskAnalysis,
        device_analysis: DeviceAnalysis,
        processing_time_ms: float = 0.0
    ) -> FraudDecision:
        """
        Make final fraud detection decision.

        Args:
            transaction: Transaction being analyzed
            velocity_analysis: Results from velocity agent
            pattern_analysis: Results from pattern agent
            risk_analysis: Results from risk agent
            device_analysis: Results from device agent
            processing_time_ms: Total processing time

        Returns:
            FraudDecision with final verdict
        """
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Making final decision for transaction {transaction.transaction_id}")

        # Get composite risk score
        composite_risk_score = risk_analysis.composite_risk_score

        # Determine decision based on risk score and thresholds
        decision, confidence_score = self._determine_decision(
            composite_risk_score,
            velocity_analysis,
            pattern_analysis,
            device_analysis
        )

        # Identify fraud types
        fraud_types = self._identify_fraud_types(
            velocity_analysis,
            pattern_analysis,
            device_analysis
        )

        # Generate decision reason
        decision_reason = self._generate_decision_reason(
            decision,
            composite_risk_score,
            fraud_types,
            risk_analysis
        )

        # Create fraud decision
        fraud_decision = FraudDecision(
            transaction_id=transaction.transaction_id,
            decision=decision,
            confidence_score=confidence_score,
            composite_risk_score=composite_risk_score,
            fraud_types=fraud_types,
            decision_reason=decision_reason,
            timestamp=datetime.now().isoformat(),
            velocity_analysis=velocity_analysis,
            pattern_analysis=pattern_analysis,
            risk_analysis=risk_analysis,
            device_analysis=device_analysis,
            processing_time_ms=processing_time_ms,
            agents_executed=[
                "VelocityAgent",
                "PatternRecognitionAgent",
                "RiskScoringAgent",
                "DeviceIntelligenceAgent",
                "DecisionFusionAgent"
            ]
        )

        # Log decision
        self._log_decision(transaction, fraud_decision)

        return fraud_decision

    def _determine_decision(
        self,
        composite_risk_score: float,
        velocity_analysis: VelocityAnalysis,
        pattern_analysis: PatternAnalysis,
        device_analysis: DeviceAnalysis
    ) -> tuple[DecisionType, float]:
        """
        Determine decision and confidence based on risk score and analyses.

        Args:
            composite_risk_score: Composite risk score
            velocity_analysis: Velocity analysis results
            pattern_analysis: Pattern analysis results
            device_analysis: Device analysis results

        Returns:
            Tuple of (DecisionType, confidence_score)
        """
        # Critical fraud indicators that force DECLINE
        critical_indicators = []

        # Check for critical velocity violations
        if velocity_analysis.velocity_exceeded:
            for violation in velocity_analysis.violation_details:
                if "minute" in violation.lower():
                    critical_indicators.append("Critical velocity violation")

        # Check for impossible travel
        if device_analysis.geolocation_distance_km > 2000 and device_analysis.geolocation_mismatch:
            critical_indicators.append("Impossible travel detected")

        # Check for blocked device
        if device_analysis.device_reputation == "BLOCKED":
            critical_indicators.append("Blocked device")

        # Force decline if critical indicators exist
        if critical_indicators and composite_risk_score > 0.6:
            return DecisionType.DECLINE, 0.95

        # Standard threshold-based decision
        if composite_risk_score < self.decision_config.auto_approve_threshold:
            # Low risk - APPROVE
            confidence = self._calculate_approval_confidence(
                composite_risk_score, velocity_analysis, device_analysis
            )
            return DecisionType.APPROVE, confidence

        elif composite_risk_score < self.decision_config.manual_review_threshold:
            # Medium risk - MANUAL_REVIEW
            confidence = 0.6 + (composite_risk_score * 0.2)
            return DecisionType.MANUAL_REVIEW, confidence

        else:
            # High risk - DECLINE
            confidence = 0.7 + (composite_risk_score * 0.25)
            return DecisionType.DECLINE, min(confidence, 0.99)

    def _calculate_approval_confidence(
        self,
        risk_score: float,
        velocity_analysis: VelocityAnalysis,
        device_analysis: DeviceAnalysis
    ) -> float:
        """Calculate confidence for approval decision."""
        base_confidence = 0.8

        # Higher confidence if risk score is very low
        if risk_score < 0.1:
            base_confidence = 0.95

        # Reduce confidence for new devices
        if device_analysis.is_new_device:
            base_confidence -= 0.1

        # Reduce confidence for velocity issues
        if velocity_analysis.velocity_risk_score > 0.2:
            base_confidence -= 0.05

        return max(base_confidence, 0.5)

    def _identify_fraud_types(
        self,
        velocity_analysis: VelocityAnalysis,
        pattern_analysis: PatternAnalysis,
        device_analysis: DeviceAnalysis
    ) -> List[FraudType]:
        """Identify all detected fraud types."""
        fraud_types = []

        # Add pattern-detected fraud types
        fraud_types.extend(pattern_analysis.detected_patterns)

        # Add velocity-based fraud type
        if velocity_analysis.velocity_exceeded:
            if FraudType.VELOCITY_ABUSE not in fraud_types:
                fraud_types.append(FraudType.VELOCITY_ABUSE)

        # Add device-based fraud types
        if device_analysis.geolocation_distance_km > 1000:
            if FraudType.GEOGRAPHIC_IMPOSSIBLE not in fraud_types:
                fraud_types.append(FraudType.GEOGRAPHIC_IMPOSSIBLE)

        if device_analysis.device_reputation in ["SUSPICIOUS", "BLOCKED"]:
            if FraudType.SUSPICIOUS_DEVICE not in fraud_types:
                fraud_types.append(FraudType.SUSPICIOUS_DEVICE)

        # If no fraud types detected, mark as NONE
        if not fraud_types:
            fraud_types.append(FraudType.NONE)

        return fraud_types

    def _generate_decision_reason(
        self,
        decision: DecisionType,
        composite_risk_score: float,
        fraud_types: List[FraudType],
        risk_analysis: RiskAnalysis
    ) -> str:
        """Generate human-readable decision explanation."""
        if decision == DecisionType.APPROVE:
            if FraudType.NONE in fraud_types:
                return (
                    f"Transaction approved. Low risk score ({composite_risk_score:.2f}). "
                    f"No fraud indicators detected. Normal transaction pattern."
                )
            else:
                return (
                    f"Transaction approved with monitoring. Risk score: {composite_risk_score:.2f}. "
                    f"Minor concerns but within acceptable thresholds."
                )

        elif decision == DecisionType.MANUAL_REVIEW:
            fraud_types_str = ", ".join([ft.value for ft in fraud_types if ft != FraudType.NONE])
            top_factors = risk_analysis.risk_factors[:3]
            factors_str = "; ".join(top_factors) if top_factors else "Multiple risk factors"

            return (
                f"Manual review required. Risk score: {composite_risk_score:.2f}. "
                f"Detected patterns: {fraud_types_str}. "
                f"Key factors: {factors_str}."
            )

        else:  # DECLINE
            fraud_types_str = ", ".join([ft.value for ft in fraud_types if ft != FraudType.NONE])
            top_factors = risk_analysis.risk_factors[:3]
            factors_str = "; ".join(top_factors) if top_factors else "High risk indicators"

            return (
                f"Transaction declined. High risk score ({composite_risk_score:.2f}). "
                f"Fraud patterns: {fraud_types_str}. "
                f"Critical factors: {factors_str}."
            )

    def _log_decision(
        self,
        transaction: Transaction,
        decision: FraudDecision
    ) -> None:
        """Log final decision."""
        decision_symbol = {
            DecisionType.APPROVE: "✅",
            DecisionType.DECLINE: "🚫",
            DecisionType.MANUAL_REVIEW: "⚠️",
        }

        symbol = decision_symbol.get(decision.decision, "❓")

        print(f"\n{'='*80}")
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: FINAL DECISION")
        print(f"{'='*80}")
        print(f"{symbol} Decision: {decision.decision.value}")
        print(f"  Transaction ID: {transaction.transaction_id}")
        print(f"  User ID: {transaction.user_id}")
        print(f"  Amount: ${transaction.amount:.2f}")
        print(f"  Composite Risk Score: {decision.composite_risk_score:.3f}")
        print(f"  Confidence: {decision.confidence_score:.3f}")
        print(f"  Processing Time: {decision.processing_time_ms:.1f}ms")

        if decision.fraud_types and FraudType.NONE not in decision.fraud_types:
            print(f"  Fraud Types: {[ft.value for ft in decision.fraud_types]}")

        print(f"\n  Reason: {decision.decision_reason}")
        print(f"{'='*80}\n")

    def get_agent_metadata(self) -> Dict[str, Any]:
        """Get agent metadata for orchestrator."""
        return {
            "name": self.name,
            "type": "sequential",
            "description": "Makes final fraud detection decision",
            "capabilities": [
                "Decision aggregation",
                "Confidence scoring",
                "Decision explanation",
            ]
        }


# For backwards compatibility and ADK integration
async def decision_agent_make_decision(
    transaction_data: Dict[str, Any],
    velocity_analysis_data: Dict[str, Any],
    pattern_analysis_data: Dict[str, Any],
    risk_analysis_data: Dict[str, Any],
    device_analysis_data: Dict[str, Any],
    processing_time_ms: float = 0.0
) -> Dict[str, Any]:
    """
    Standalone function for decision making.

    Args:
        transaction_data: Transaction as dictionary
        velocity_analysis_data: Velocity analysis results
        pattern_analysis_data: Pattern analysis results
        risk_analysis_data: Risk analysis results
        device_analysis_data: Device analysis results
        processing_time_ms: Processing time in milliseconds

    Returns:
        FraudDecision as dictionary
    """
    agent = DecisionFusionAgent()

    # Convert to objects
    transaction = Transaction.from_dict(transaction_data)
    velocity_analysis = VelocityAnalysis(**velocity_analysis_data)
    pattern_analysis = PatternAnalysis(**pattern_analysis_data)
    risk_analysis = RiskAnalysis(**risk_analysis_data)
    device_analysis = DeviceAnalysis(**device_analysis_data)

    # Make decision
    decision = await agent.make_decision(
        transaction,
        velocity_analysis,
        pattern_analysis,
        risk_analysis,
        device_analysis,
        processing_time_ms
    )

    return decision.to_dict()
