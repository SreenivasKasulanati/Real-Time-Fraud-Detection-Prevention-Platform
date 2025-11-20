"""
Risk Scoring Tool for fraud detection.
Calculates composite risk scores from multiple fraud signals.
"""

from typing import Dict, Any, List, Optional
import statistics

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.transaction import Transaction, RiskAnalysis, UserProfile
from config.settings import config


class RiskScoringTool:
    """
    Custom tool for calculating composite risk scores.
    Combines multiple fraud signals into a weighted risk score.
    """

    def __init__(self):
        self.risk_weights = config.risk_weights
        self.amount_thresholds = config.amount_thresholds

    def calculate_risk_score(
        self,
        transaction: Transaction,
        velocity_score: float,
        pattern_score: float,
        device_score: float,
        geolocation_score: float,
        user_profile: Optional[UserProfile] = None
    ) -> RiskAnalysis:
        """
        Calculate composite risk score from individual agent scores.

        Args:
            transaction: Current transaction
            velocity_score: Score from velocity agent (0.0-1.0)
            pattern_score: Score from pattern agent (0.0-1.0)
            device_score: Score from device agent (0.0-1.0)
            geolocation_score: Score from geolocation checks (0.0-1.0)
            user_profile: Optional user behavioral profile

        Returns:
            RiskAnalysis with composite score and risk factors
        """
        # Calculate amount anomaly score
        amount_anomaly_score = self._calculate_amount_anomaly_score(
            transaction, user_profile
        )

        # Calculate weighted composite score
        composite_score = (
            velocity_score * self.risk_weights.velocity_weight +
            pattern_score * self.risk_weights.pattern_weight +
            device_score * self.risk_weights.device_weight +
            geolocation_score * self.risk_weights.geolocation_weight +
            amount_anomaly_score * self.risk_weights.amount_anomaly_weight
        )

        # Ensure score is between 0 and 1
        composite_score = max(0.0, min(1.0, composite_score))

        # Individual scores for transparency
        individual_scores = {
            "velocity": velocity_score,
            "pattern": pattern_score,
            "device": device_score,
            "geolocation": geolocation_score,
            "amount_anomaly": amount_anomaly_score,
        }

        # Identify risk factors
        risk_factors = self._identify_risk_factors(
            individual_scores, transaction, user_profile
        )

        # Check for amount anomaly
        amount_anomaly_detected = amount_anomaly_score > 0.5

        # Get user average transaction if profile exists
        user_avg = user_profile.average_transaction_amount if user_profile else None

        return RiskAnalysis(
            composite_risk_score=composite_score,
            individual_scores=individual_scores,
            risk_factors=risk_factors,
            amount_anomaly_detected=amount_anomaly_detected,
            user_average_transaction=user_avg,
        )

    def _calculate_amount_anomaly_score(
        self,
        transaction: Transaction,
        user_profile: Optional[UserProfile]
    ) -> float:
        """
        Calculate risk score based on transaction amount anomalies.

        Returns:
            Score from 0.0 (normal) to 1.0 (highly anomalous)
        """
        score = 0.0

        # High value transaction check
        if transaction.amount >= self.amount_thresholds.high_value_threshold:
            score += 0.3

        # User behavior anomaly check
        if user_profile and user_profile.average_transaction_amount > 0:
            multiplier = transaction.amount / user_profile.average_transaction_amount

            if multiplier >= self.amount_thresholds.suspicious_amount_multiplier:
                # Transaction is 3x+ the user's average
                anomaly_score = min((multiplier - 1.0) / 5.0, 0.7)
                score += anomaly_score

        # Small transaction (potential card testing)
        if transaction.amount < 1.0:
            score += 0.4

        return min(score, 1.0)

    def _identify_risk_factors(
        self,
        individual_scores: Dict[str, float],
        transaction: Transaction,
        user_profile: Optional[UserProfile]
    ) -> List[str]:
        """
        Identify specific risk factors contributing to the score.

        Args:
            individual_scores: Dictionary of individual risk scores
            transaction: Current transaction
            user_profile: Optional user profile

        Returns:
            List of risk factor descriptions
        """
        risk_factors = []

        # High individual scores indicate risk factors
        if individual_scores["velocity"] > 0.5:
            risk_factors.append(
                f"High transaction velocity (score: {individual_scores['velocity']:.2f})"
            )

        if individual_scores["pattern"] > 0.5:
            risk_factors.append(
                f"Suspicious pattern detected (score: {individual_scores['pattern']:.2f})"
            )

        if individual_scores["device"] > 0.5:
            risk_factors.append(
                f"Suspicious device/IP (score: {individual_scores['device']:.2f})"
            )

        if individual_scores["geolocation"] > 0.5:
            risk_factors.append(
                f"Geolocation mismatch (score: {individual_scores['geolocation']:.2f})"
            )

        if individual_scores["amount_anomaly"] > 0.5:
            risk_factors.append(
                f"Amount anomaly detected (score: {individual_scores['amount_anomaly']:.2f})"
            )

        # High-value transaction
        if transaction.amount >= self.amount_thresholds.high_value_threshold:
            risk_factors.append(
                f"High-value transaction: ${transaction.amount:.2f}"
            )

        # Shipping/billing mismatch
        if transaction.shipping_zip != transaction.billing_zip:
            risk_factors.append(
                f"Billing and shipping ZIP code mismatch"
            )

        # No 3D Secure on high-value transaction
        if transaction.amount > 500 and not transaction.three_d_secure:
            risk_factors.append(
                "High-value transaction without 3D Secure authentication"
            )

        # New user with high-value transaction
        if user_profile and user_profile.total_transactions < 5 and transaction.amount > 200:
            risk_factors.append(
                f"New user (only {user_profile.total_transactions} transactions) with high amount"
            )

        return risk_factors

    def calculate_confidence_score(
        self,
        composite_risk_score: float,
        data_quality_score: float = 1.0
    ) -> float:
        """
        Calculate confidence in the risk assessment.

        Args:
            composite_risk_score: The calculated risk score
            data_quality_score: Score indicating data completeness (0.0-1.0)

        Returns:
            Confidence score (0.0-1.0)
        """
        # Confidence is higher when risk is clearly high or clearly low
        # Confidence is lower in the middle range

        if composite_risk_score < 0.2 or composite_risk_score > 0.8:
            base_confidence = 0.9
        elif composite_risk_score < 0.4 or composite_risk_score > 0.6:
            base_confidence = 0.7
        else:
            base_confidence = 0.5

        # Adjust for data quality
        confidence = base_confidence * data_quality_score

        return min(confidence, 1.0)


# Tool function interface for ADK
def risk_scoring_tool(
    transaction_data: Dict[str, Any],
    velocity_score: float,
    pattern_score: float,
    device_score: float,
    geolocation_score: float,
    user_profile_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    ADK-compatible tool function for risk scoring.

    Args:
        transaction_data: Current transaction as dictionary
        velocity_score: Score from velocity agent (0.0-1.0)
        pattern_score: Score from pattern agent (0.0-1.0)
        device_score: Score from device agent (0.0-1.0)
        geolocation_score: Score from geolocation checks (0.0-1.0)
        user_profile_data: Optional user profile as dictionary

    Returns:
        Dictionary containing risk analysis results
    """
    tool = RiskScoringTool()

    # Convert dictionaries to objects
    transaction = Transaction.from_dict(transaction_data)
    user_profile = UserProfile(**user_profile_data) if user_profile_data else None

    # Calculate risk score
    analysis = tool.calculate_risk_score(
        transaction,
        velocity_score,
        pattern_score,
        device_score,
        geolocation_score,
        user_profile
    )

    # Return as dictionary
    from dataclasses import asdict
    return asdict(analysis)
