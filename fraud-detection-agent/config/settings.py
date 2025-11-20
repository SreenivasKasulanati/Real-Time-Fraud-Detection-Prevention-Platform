"""
Configuration settings for the Fraud Detection Platform.
Contains thresholds, limits, and configuration for all agents.
"""

import os
from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class VelocityThresholds:
    """Thresholds for velocity-based fraud detection."""
    max_transactions_per_minute: int = 5
    max_transactions_per_hour: int = 20
    max_transactions_per_day: int = 50
    max_amount_per_hour: float = 5000.0
    max_amount_per_day: float = 15000.0


@dataclass
class RiskScoringWeights:
    """Weights for different risk factors in composite risk score."""
    velocity_weight: float = 0.25
    pattern_weight: float = 0.30
    device_weight: float = 0.20
    geolocation_weight: float = 0.15
    amount_anomaly_weight: float = 0.10


@dataclass
class DecisionThresholds:
    """Thresholds for final decision making."""
    auto_approve_threshold: float = 0.3  # Below this = APPROVE
    manual_review_threshold: float = 0.7  # Between 0.3-0.7 = MANUAL_REVIEW
    # Above 0.7 = DECLINE


@dataclass
class AmountAnomalyThresholds:
    """Thresholds for detecting amount anomalies."""
    high_value_threshold: float = 1000.0
    suspicious_amount_multiplier: float = 3.0  # 3x average transaction


@dataclass
class GeolocationThresholds:
    """Thresholds for geolocation-based fraud detection."""
    max_distance_km: float = 500.0  # Max distance between IP and billing address
    impossible_travel_time_hours: float = 2.0  # Minimum hours between distant locations
    impossible_travel_distance_km: float = 1000.0  # Distance requiring impossible travel check


@dataclass
class GeminiConfig:
    """Configuration for Gemini AI integration."""
    model_name: str = "gemini-2.0-flash-exp"  # or "gemini-1.5-pro"
    temperature: float = 0.2  # Low temperature for consistent fraud detection
    max_tokens: int = 1000
    api_key: str = os.getenv("GOOGLE_API_KEY", "")


class FraudDetectionConfig:
    """Main configuration class for the fraud detection platform."""

    def __init__(self):
        self.velocity_thresholds = VelocityThresholds()
        self.risk_weights = RiskScoringWeights()
        self.decision_thresholds = DecisionThresholds()
        self.amount_thresholds = AmountAnomalyThresholds()
        self.geolocation_thresholds = GeolocationThresholds()
        self.gemini_config = GeminiConfig()

        # Session and memory settings
        self.session_timeout_minutes = 30
        self.memory_retention_days = 90

        # Logging settings
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        self.enable_detailed_logging = True

        # Performance settings
        self.parallel_agent_timeout_seconds = 10
        self.max_concurrent_transactions = 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary format."""
        return {
            "velocity_thresholds": self.velocity_thresholds.__dict__,
            "risk_weights": self.risk_weights.__dict__,
            "decision_thresholds": self.decision_thresholds.__dict__,
            "amount_thresholds": self.amount_thresholds.__dict__,
            "geolocation_thresholds": self.geolocation_thresholds.__dict__,
            "session_timeout_minutes": self.session_timeout_minutes,
            "memory_retention_days": self.memory_retention_days,
        }


# Global configuration instance
config = FraudDetectionConfig()
