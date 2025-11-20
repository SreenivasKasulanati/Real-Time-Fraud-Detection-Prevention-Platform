"""
Risk Scoring Agent for calculating composite risk scores.
Aggregates signals from multiple sources into weighted risk assessment.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any
from datetime import datetime

from models.transaction import Transaction, RiskAnalysis, VelocityAnalysis, PatternAnalysis, DeviceAnalysis
from tools.risk_scoring_tool import RiskScoringTool
from memory.fraud_memory_bank import memory_bank
from config.settings import config


class RiskScoringAgent:
    """
    Agent responsible for calculating composite risk scores.

    This agent:
    - Aggregates risk signals from multiple agents
    - Calculates weighted composite risk score
    - Identifies and ranks risk factors
    - Provides confidence scoring
    """

    def __init__(self):
        self.name = "RiskScoringAgent"
        self.risk_tool = RiskScoringTool()
        self.config = config.risk_weights

    async def analyze(
        self,
        transaction: Transaction,
        velocity_analysis: VelocityAnalysis,
        pattern_analysis: PatternAnalysis,
        device_analysis: DeviceAnalysis
    ) -> RiskAnalysis:
        """
        Calculate composite risk score from multiple agent analyses.

        Args:
            transaction: Transaction to analyze
            velocity_analysis: Results from velocity agent
            pattern_analysis: Results from pattern agent
            device_analysis: Results from device agent

        Returns:
            RiskAnalysis with composite score and risk factors
        """
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Starting risk score calculation for transaction {transaction.transaction_id}")

        # Extract individual risk scores
        velocity_score = velocity_analysis.velocity_risk_score
        pattern_score = pattern_analysis.pattern_risk_score
        device_score = device_analysis.device_risk_score
        geolocation_score = self._extract_geolocation_score(device_analysis)

        # Get user profile for additional context
        user_profile = memory_bank.get_user_profile(transaction.user_id)

        # Calculate composite risk score
        risk_analysis = self.risk_tool.calculate_risk_score(
            transaction=transaction,
            velocity_score=velocity_score,
            pattern_score=pattern_score,
            device_score=device_score,
            geolocation_score=geolocation_score,
            user_profile=user_profile
        )

        # Log findings
        self._log_analysis_results(transaction, risk_analysis)

        return risk_analysis

    def _extract_geolocation_score(self, device_analysis: DeviceAnalysis) -> float:
        """
        Extract geolocation risk score from device analysis.

        Args:
            device_analysis: Device analysis results

        Returns:
            Geolocation risk score (0.0-1.0)
        """
        score = 0.0

        # Geolocation mismatch
        if device_analysis.geolocation_mismatch:
            # Score based on distance
            distance = device_analysis.geolocation_distance_km
            score = min(distance / 2000.0, 0.6)  # Max 0.6 for distance

        # VPN/Proxy adds risk
        if device_analysis.vpn_proxy_detected:
            score += 0.4

        return min(score, 1.0)

    def calculate_decision_confidence(
        self,
        risk_analysis: RiskAnalysis
    ) -> float:
        """
        Calculate confidence in the risk assessment.

        Args:
            risk_analysis: Risk analysis results

        Returns:
            Confidence score (0.0-1.0)
        """
        # Check data quality based on number of risk factors identified
        data_quality = min(len(risk_analysis.risk_factors) / 5.0, 1.0)

        # Calculate confidence
        confidence = self.risk_tool.calculate_confidence_score(
            risk_analysis.composite_risk_score,
            data_quality
        )

        return confidence

    def _log_analysis_results(
        self,
        transaction: Transaction,
        risk_analysis: RiskAnalysis
    ) -> None:
        """Log risk analysis results."""
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Risk Scoring Results:")
        print(f"  - Composite risk score: {risk_analysis.composite_risk_score:.3f}")
        print(f"  - Individual scores:")

        for component, score in risk_analysis.individual_scores.items():
            weight = getattr(self.config, f"{component}_weight", 0.0)
            print(f"    • {component}: {score:.3f} (weight: {weight:.2f})")

        if risk_analysis.risk_factors:
            print(f"  - Risk factors identified:")
            for factor in risk_analysis.risk_factors:
                print(f"    • {factor}")

        if risk_analysis.amount_anomaly_detected:
            print(f"  ⚠️  Amount anomaly detected!")

    def get_agent_metadata(self) -> Dict[str, Any]:
        """Get agent metadata for orchestrator."""
        return {
            "name": self.name,
            "type": "parallel",
            "description": "Calculates composite risk scores from multiple signals",
            "capabilities": [
                "Multi-signal risk aggregation",
                "Weighted risk scoring",
                "Confidence assessment",
            ]
        }


# For backwards compatibility and ADK integration
async def risk_agent_analyze(
    transaction_data: Dict[str, Any],
    velocity_analysis_data: Dict[str, Any],
    pattern_analysis_data: Dict[str, Any],
    device_analysis_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Standalone function for risk scoring.

    Args:
        transaction_data: Transaction as dictionary
        velocity_analysis_data: Velocity analysis results
        pattern_analysis_data: Pattern analysis results
        device_analysis_data: Device analysis results

    Returns:
        RiskAnalysis as dictionary
    """
    agent = RiskScoringAgent()

    # Convert to objects
    transaction = Transaction.from_dict(transaction_data)
    velocity_analysis = VelocityAnalysis(**velocity_analysis_data)
    pattern_analysis = PatternAnalysis(**pattern_analysis_data)
    device_analysis = DeviceAnalysis(**device_analysis_data)

    # Analyze
    analysis = await agent.analyze(
        transaction, velocity_analysis, pattern_analysis, device_analysis
    )

    from dataclasses import asdict
    return asdict(analysis)
