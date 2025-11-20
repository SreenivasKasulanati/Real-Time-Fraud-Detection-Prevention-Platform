"""
Device Intelligence Agent for analyzing device and network characteristics.
Evaluates device fingerprints, IP reputation, and geolocation data.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any, Optional
from datetime import datetime

from models.transaction import Transaction, DeviceAnalysis
from tools.device_tool import DeviceFingerprintTool
from tools.geolocation_tool import GeolocationCheckerTool
from memory.fraud_memory_bank import memory_bank
from config.settings import config


class DeviceIntelligenceAgent:
    """
    Agent responsible for device and network intelligence.

    This agent:
    - Analyzes device fingerprints
    - Checks IP reputation
    - Validates geolocation data
    - Detects VPN/proxy usage
    - Identifies impossible travel patterns
    """

    def __init__(self):
        self.name = "DeviceIntelligenceAgent"
        self.device_tool = DeviceFingerprintTool()
        self.geolocation_tool = GeolocationCheckerTool()
        self.config = config.geolocation_thresholds

    async def analyze(self, transaction: Transaction) -> DeviceAnalysis:
        """
        Analyze device and network characteristics.

        Args:
            transaction: Transaction to analyze

        Returns:
            DeviceAnalysis with device intelligence results
        """
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Starting device intelligence analysis for transaction {transaction.transaction_id}")

        # Get user profile
        user_profile = memory_bank.get_user_profile(transaction.user_id)

        # Analyze device fingerprint and characteristics
        device_analysis = self.device_tool.analyze_device(transaction, user_profile)

        # Get previous transaction for impossible travel check
        previous_transaction = self._get_previous_transaction(transaction.user_id)

        # Perform geolocation checks
        geo_results = self.geolocation_tool.check_geolocation(
            transaction, previous_transaction
        )

        # Merge geolocation results into device analysis
        self._merge_geolocation_results(device_analysis, geo_results)

        # Log findings
        self._log_analysis_results(transaction, device_analysis, geo_results)

        return device_analysis

    def _get_previous_transaction(self, user_id: str) -> Optional[Transaction]:
        """Get the most recent previous transaction for a user."""
        history = memory_bank.get_transaction_history(user_id, limit=2)

        # Return the second most recent (first is current being processed)
        if len(history) >= 2:
            return history[1]

        return None

    def _merge_geolocation_results(
        self,
        device_analysis: DeviceAnalysis,
        geo_results: Dict[str, Any]
    ) -> None:
        """
        Merge geolocation check results into device analysis.

        Args:
            device_analysis: Device analysis to update
            geo_results: Geolocation check results
        """
        # Update geolocation fields
        device_analysis.geolocation_mismatch = (
            geo_results.get('geolocation_risk_score', 0.0) > 0.5
        )
        device_analysis.geolocation_distance_km = geo_results.get(
            'ip_billing_distance_km', 0.0
        )

        # If geolocation issues detected, increase device risk score
        if geo_results.get('impossible_travel_detected', False):
            # Boost risk score significantly for impossible travel
            device_analysis.device_risk_score = min(
                device_analysis.device_risk_score + 0.3,
                1.0
            )

    def _log_analysis_results(
        self,
        transaction: Transaction,
        device_analysis: DeviceAnalysis,
        geo_results: Dict[str, Any]
    ) -> None:
        """Log device intelligence analysis results."""
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Device Intelligence Results:")
        print(f"  - Device risk score: {device_analysis.device_risk_score:.3f}")
        print(f"  - Device fingerprint: {device_analysis.device_fingerprint_hash}")
        print(f"  - Device reputation: {device_analysis.device_reputation}")
        print(f"  - IP reputation: {device_analysis.ip_reputation}")

        if device_analysis.is_new_device:
            print(f"  ⚠️  New device detected for user")

        if device_analysis.vpn_proxy_detected:
            print(f"  ⚠️  VPN/Proxy detected")

        if device_analysis.geolocation_mismatch:
            print(f"  ⚠️  Geolocation mismatch detected")
            print(f"    • Distance: {device_analysis.geolocation_distance_km:.0f} km")

        if geo_results.get('impossible_travel_detected', False):
            print(f"  🚨 IMPOSSIBLE TRAVEL DETECTED!")
            print(f"    • {geo_results.get('travel_details', 'Details unavailable')}")

        if geo_results.get('geolocation_issues'):
            for issue in geo_results['geolocation_issues']:
                print(f"  • {issue}")

    def get_agent_metadata(self) -> Dict[str, Any]:
        """Get agent metadata for orchestrator."""
        return {
            "name": self.name,
            "type": "parallel",
            "description": "Device fingerprinting and network intelligence",
            "capabilities": [
                "Device fingerprinting",
                "IP reputation analysis",
                "Geolocation validation",
                "VPN/proxy detection",
                "Impossible travel detection",
            ]
        }


# For backwards compatibility and ADK integration
async def device_agent_analyze(transaction_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Standalone function for device intelligence analysis.

    Args:
        transaction_data: Transaction as dictionary

    Returns:
        DeviceAnalysis as dictionary
    """
    agent = DeviceIntelligenceAgent()
    transaction = Transaction.from_dict(transaction_data)
    analysis = await agent.analyze(transaction)

    from dataclasses import asdict
    return asdict(analysis)
