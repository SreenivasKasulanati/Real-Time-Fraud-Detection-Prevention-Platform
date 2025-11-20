"""
Device Fingerprint and Intelligence Tool for fraud detection.
Analyzes device characteristics, IP reputation, and geolocation data.
"""

from typing import Dict, Any, List, Optional
import hashlib
import math

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.transaction import Transaction, DeviceAnalysis, UserProfile
from config.settings import config


class DeviceFingerprintTool:
    """
    Custom tool for device fingerprinting and intelligence.
    Analyzes device characteristics, IP reputation, and geolocation.
    """

    def __init__(self):
        self.geolocation_config = config.geolocation_thresholds
        # In production, these would be loaded from databases
        self.known_devices: Dict[str, Dict[str, Any]] = {}
        self.ip_reputation_db: Dict[str, str] = {}
        self.known_vpn_ips: set = set()

    def analyze_device(
        self,
        transaction: Transaction,
        user_profile: Optional[UserProfile] = None
    ) -> DeviceAnalysis:
        """
        Analyze device and network characteristics.

        Args:
            transaction: Current transaction
            user_profile: Optional user behavioral profile

        Returns:
            DeviceAnalysis with device intelligence results
        """
        # Generate device fingerprint
        device_fingerprint = self._generate_device_fingerprint(transaction)

        # Check if device is new
        is_new_device = self._is_new_device(
            transaction.device_id, user_profile
        )

        # Determine device reputation
        device_reputation = self._get_device_reputation(
            transaction.device_id, device_fingerprint
        )

        # Analyze IP address
        ip_location = self._get_ip_location(transaction.ip_address)
        ip_reputation = self._get_ip_reputation(transaction.ip_address)
        vpn_detected = self._detect_vpn_proxy(transaction.ip_address)

        # Check geolocation match
        geolocation_mismatch, distance_km = self._check_geolocation_mismatch(
            transaction, ip_location
        )

        # Calculate device risk score
        device_risk_score = self._calculate_device_risk_score(
            is_new_device,
            device_reputation,
            ip_reputation,
            vpn_detected,
            geolocation_mismatch,
            distance_km
        )

        return DeviceAnalysis(
            device_risk_score=device_risk_score,
            device_fingerprint_hash=device_fingerprint,
            is_new_device=is_new_device,
            device_reputation=device_reputation,
            ip_location=ip_location,
            ip_reputation=ip_reputation,
            vpn_proxy_detected=vpn_detected,
            geolocation_mismatch=geolocation_mismatch,
            geolocation_distance_km=distance_km,
        )

    def _generate_device_fingerprint(self, transaction: Transaction) -> str:
        """
        Generate a unique fingerprint hash for the device.

        In production, this would include:
        - User agent string
        - Screen resolution
        - Browser plugins
        - Timezone
        - Language settings
        - Canvas fingerprint
        """
        fingerprint_data = f"{transaction.device_id}|{transaction.user_agent or 'unknown'}"
        return hashlib.sha256(fingerprint_data.encode()).hexdigest()[:16]

    def _is_new_device(
        self,
        device_id: str,
        user_profile: Optional[UserProfile]
    ) -> bool:
        """Check if this is a new device for the user."""
        if not user_profile:
            return True

        return device_id not in user_profile.known_devices

    def _get_device_reputation(
        self,
        device_id: str,
        fingerprint: str
    ) -> str:
        """
        Determine device reputation based on historical data.

        Returns: TRUSTED, UNKNOWN, SUSPICIOUS, BLOCKED
        """
        # Check if device is in our known devices database
        if device_id in self.known_devices:
            device_info = self.known_devices[device_id]
            if device_info.get("blocked", False):
                return "BLOCKED"
            elif device_info.get("fraud_count", 0) > 3:
                return "SUSPICIOUS"
            elif device_info.get("successful_txns", 0) > 10:
                return "TRUSTED"

        return "UNKNOWN"

    def _get_ip_location(self, ip_address: str) -> Dict[str, str]:
        """
        Get geolocation for IP address.

        In production, this would use a real IP geolocation service
        like MaxMind, IPinfo, or similar.
        """
        # Simulated IP geolocation data
        # In production, use actual geolocation API
        ip_geo_db = {
            "192.168.1.1": {"country": "US", "region": "NY", "city": "New York", "zip": "10001"},
            "10.0.0.1": {"country": "US", "region": "CA", "city": "San Francisco", "zip": "94102"},
            "203.0.113.1": {"country": "US", "region": "TX", "city": "Austin", "zip": "78701"},
        }

        return ip_geo_db.get(ip_address, {
            "country": "US",
            "region": "Unknown",
            "city": "Unknown",
            "zip": "00000"
        })

    def _get_ip_reputation(self, ip_address: str) -> str:
        """
        Get IP reputation score.

        In production, this would check against:
        - Known fraud IP databases
        - IP blacklists
        - Historical fraud patterns
        """
        if ip_address in self.ip_reputation_db:
            return self.ip_reputation_db[ip_address]

        # Default to unknown
        return "UNKNOWN"

    def _detect_vpn_proxy(self, ip_address: str) -> bool:
        """
        Detect if IP is using VPN or proxy.

        In production, use services like:
        - IPQualityScore
        - IP2Proxy
        - VPN detection APIs
        """
        # Simulated VPN detection
        # Check against known VPN IP ranges
        return ip_address in self.known_vpn_ips

    def _check_geolocation_mismatch(
        self,
        transaction: Transaction,
        ip_location: Dict[str, str]
    ) -> tuple[bool, float]:
        """
        Check if IP location matches billing address.

        Returns:
            Tuple of (mismatch_detected, distance_in_km)
        """
        ip_zip = ip_location.get("zip", "00000")
        billing_zip = transaction.billing_zip

        # Simple ZIP code comparison
        # In production, use actual geocoding to calculate distance
        if ip_zip == billing_zip:
            return False, 0.0

        # Simulate distance calculation
        # In production, use Haversine formula with actual coordinates
        distance_km = self._estimate_distance_from_zip(ip_zip, billing_zip)

        mismatch = distance_km > self.geolocation_config.max_distance_km

        return mismatch, distance_km

    def _estimate_distance_from_zip(self, zip1: str, zip2: str) -> float:
        """
        Estimate distance between two ZIP codes.

        In production, use actual geocoding service.
        This is a simplified simulation.
        """
        if zip1 == zip2:
            return 0.0

        # Simulate distance based on ZIP code difference
        # This is very simplified - use real geocoding in production
        try:
            diff = abs(int(zip1[:5]) - int(zip2[:5]))
            # Very rough approximation: 1 ZIP code unit ≈ 50km
            estimated_distance = min(diff * 50, 5000)
            return float(estimated_distance)
        except:
            return 500.0  # Default moderate distance

    def _calculate_device_risk_score(
        self,
        is_new_device: bool,
        device_reputation: str,
        ip_reputation: str,
        vpn_detected: bool,
        geolocation_mismatch: bool,
        distance_km: float
    ) -> float:
        """
        Calculate composite device risk score (0.0-1.0).

        Args:
            is_new_device: Whether device is new to user
            device_reputation: Device reputation status
            ip_reputation: IP reputation status
            vpn_detected: Whether VPN/proxy detected
            geolocation_mismatch: Whether geo location mismatches
            distance_km: Distance between IP and billing location

        Returns:
            Risk score from 0.0 (safe) to 1.0 (high risk)
        """
        score = 0.0

        # Device reputation scoring
        reputation_scores = {
            "BLOCKED": 1.0,
            "SUSPICIOUS": 0.7,
            "UNKNOWN": 0.3,
            "TRUSTED": 0.0,
        }
        score += reputation_scores.get(device_reputation, 0.3) * 0.3

        # IP reputation scoring
        ip_scores = {
            "BLOCKED": 0.8,
            "SUSPICIOUS": 0.6,
            "UNKNOWN": 0.2,
            "TRUSTED": 0.0,
        }
        score += ip_scores.get(ip_reputation, 0.2) * 0.2

        # New device
        if is_new_device:
            score += 0.15

        # VPN/Proxy detection
        if vpn_detected:
            score += 0.25

        # Geolocation mismatch
        if geolocation_mismatch:
            # Score increases with distance
            geo_score = min(distance_km / 2000.0, 0.3)  # Max 0.3 for geo
            score += geo_score

        return min(score, 1.0)

    def update_device_reputation(
        self,
        device_id: str,
        is_fraud: bool
    ) -> None:
        """
        Update device reputation based on transaction outcome.

        Args:
            device_id: Device identifier
            is_fraud: Whether transaction was fraudulent
        """
        if device_id not in self.known_devices:
            self.known_devices[device_id] = {
                "fraud_count": 0,
                "successful_txns": 0,
                "blocked": False,
            }

        if is_fraud:
            self.known_devices[device_id]["fraud_count"] += 1
            # Block device after 3 fraud incidents
            if self.known_devices[device_id]["fraud_count"] >= 3:
                self.known_devices[device_id]["blocked"] = True
        else:
            self.known_devices[device_id]["successful_txns"] += 1


# Tool function interface for ADK
def device_fingerprint_tool(
    transaction_data: Dict[str, Any],
    user_profile_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    ADK-compatible tool function for device fingerprinting.

    Args:
        transaction_data: Current transaction as dictionary
        user_profile_data: Optional user profile as dictionary

    Returns:
        Dictionary containing device analysis results
    """
    tool = DeviceFingerprintTool()

    # Convert dictionaries to objects
    transaction = Transaction.from_dict(transaction_data)
    user_profile = UserProfile(**user_profile_data) if user_profile_data else None

    # Analyze device
    analysis = tool.analyze_device(transaction, user_profile)

    # Return as dictionary
    from dataclasses import asdict
    return asdict(analysis)
