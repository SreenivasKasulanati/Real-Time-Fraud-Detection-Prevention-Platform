"""
Transaction data models and schemas for fraud detection.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum


class DecisionType(Enum):
    """Possible fraud detection decisions."""
    APPROVE = "APPROVE"
    DECLINE = "DECLINE"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class FraudType(Enum):
    """Types of fraud patterns detected."""
    VELOCITY_ABUSE = "VELOCITY_ABUSE"
    GEOGRAPHIC_IMPOSSIBLE = "GEOGRAPHIC_IMPOSSIBLE"
    AMOUNT_ANOMALY = "AMOUNT_ANOMALY"
    ACCOUNT_TAKEOVER = "ACCOUNT_TAKEOVER"
    CARD_TESTING = "CARD_TESTING"
    SUSPICIOUS_DEVICE = "SUSPICIOUS_DEVICE"
    PATTERN_MATCH = "PATTERN_MATCH"
    NONE = "NONE"


@dataclass
class Transaction:
    """Core transaction data model."""
    transaction_id: str
    user_id: str
    amount: float
    currency: str
    merchant: str
    merchant_category: str
    timestamp: str  # ISO format: "2025-11-20T14:30:00Z"
    card_last_four: str
    device_id: str
    ip_address: str
    billing_zip: str
    shipping_zip: str

    # Optional fields
    card_type: Optional[str] = None
    user_agent: Optional[str] = None
    session_id: Optional[str] = None
    merchant_id: Optional[str] = None
    cvv_provided: bool = True
    three_d_secure: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert transaction to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Transaction":
        """Create transaction from dictionary."""
        return cls(**data)

    def get_timestamp(self) -> datetime:
        """Parse and return timestamp as datetime object."""
        return datetime.fromisoformat(self.timestamp.replace('Z', '+00:00'))


@dataclass
class VelocityAnalysis:
    """Results from velocity agent analysis."""
    transactions_last_minute: int = 0
    transactions_last_hour: int = 0
    transactions_last_day: int = 0
    amount_last_hour: float = 0.0
    amount_last_day: float = 0.0
    velocity_risk_score: float = 0.0
    velocity_exceeded: bool = False
    violation_details: List[str] = field(default_factory=list)


@dataclass
class PatternAnalysis:
    """Results from pattern recognition agent."""
    pattern_risk_score: float = 0.0
    detected_patterns: List[FraudType] = field(default_factory=list)
    pattern_confidence: float = 0.0
    gemini_analysis: str = ""
    suspicious_indicators: List[str] = field(default_factory=list)


@dataclass
class RiskAnalysis:
    """Results from risk scoring agent."""
    composite_risk_score: float = 0.0
    individual_scores: Dict[str, float] = field(default_factory=dict)
    risk_factors: List[str] = field(default_factory=list)
    amount_anomaly_detected: bool = False
    user_average_transaction: Optional[float] = None


@dataclass
class DeviceAnalysis:
    """Results from device intelligence agent."""
    device_risk_score: float = 0.0
    device_fingerprint_hash: str = ""
    is_new_device: bool = False
    device_reputation: str = "UNKNOWN"  # TRUSTED, UNKNOWN, SUSPICIOUS, BLOCKED
    ip_location: Optional[Dict[str, str]] = None
    ip_reputation: str = "UNKNOWN"
    vpn_proxy_detected: bool = False
    geolocation_mismatch: bool = False
    geolocation_distance_km: float = 0.0


@dataclass
class FraudDecision:
    """Final fraud detection decision."""
    transaction_id: str
    decision: DecisionType
    confidence_score: float
    composite_risk_score: float
    fraud_types: List[FraudType]
    decision_reason: str
    timestamp: str

    # Individual agent results
    velocity_analysis: Optional[VelocityAnalysis] = None
    pattern_analysis: Optional[PatternAnalysis] = None
    risk_analysis: Optional[RiskAnalysis] = None
    device_analysis: Optional[DeviceAnalysis] = None

    # Processing metadata
    processing_time_ms: float = 0.0
    agents_executed: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert decision to dictionary."""
        result = {
            "transaction_id": self.transaction_id,
            "decision": self.decision.value,
            "confidence_score": self.confidence_score,
            "composite_risk_score": self.composite_risk_score,
            "fraud_types": [ft.value for ft in self.fraud_types],
            "decision_reason": self.decision_reason,
            "timestamp": self.timestamp,
            "processing_time_ms": self.processing_time_ms,
            "agents_executed": self.agents_executed,
        }

        # Include detailed analysis if available
        if self.velocity_analysis:
            result["velocity_analysis"] = asdict(self.velocity_analysis)
        if self.pattern_analysis:
            pattern_dict = asdict(self.pattern_analysis)
            pattern_dict["detected_patterns"] = [p.value for p in self.pattern_analysis.detected_patterns]
            result["pattern_analysis"] = pattern_dict
        if self.risk_analysis:
            result["risk_analysis"] = asdict(self.risk_analysis)
        if self.device_analysis:
            result["device_analysis"] = asdict(self.device_analysis)

        return result


@dataclass
class UserProfile:
    """User behavioral profile for fraud detection."""
    user_id: str
    total_transactions: int = 0
    average_transaction_amount: float = 0.0
    typical_merchants: List[str] = field(default_factory=list)
    known_devices: List[str] = field(default_factory=list)
    known_ip_addresses: List[str] = field(default_factory=list)
    typical_locations: List[str] = field(default_factory=list)
    account_age_days: int = 0
    last_transaction_timestamp: Optional[str] = None
    fraud_history_count: int = 0
    successful_transactions_count: int = 0


@dataclass
class FraudPattern:
    """Known fraud pattern for pattern matching."""
    pattern_id: str
    pattern_type: FraudType
    description: str
    indicators: List[str]
    severity: float  # 0.0 to 1.0
    created_at: str
    confidence_threshold: float = 0.7
