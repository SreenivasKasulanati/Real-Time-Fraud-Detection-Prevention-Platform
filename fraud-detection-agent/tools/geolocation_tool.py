"""
Geolocation Checker Tool for fraud detection.
Validates IP location vs billing/shipping address and detects impossible travel.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import math

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.transaction import Transaction
from config.settings import config


class GeolocationCheckerTool:
    """
    Custom tool for geolocation validation and impossible travel detection.
    """

    def __init__(self):
        self.geo_config = config.geolocation_thresholds
        # Simplified coordinate database (ZIP -> lat/lon)
        # In production, use actual geocoding service
        self.zip_coordinates = self._initialize_zip_coordinates()

    def _initialize_zip_coordinates(self) -> Dict[str, Tuple[float, float]]:
        """
        Initialize simplified ZIP code to coordinate mapping.
        In production, use actual geocoding service.
        """
        return {
            "10001": (40.7506, -73.9971),  # New York, NY
            "94102": (37.7793, -122.4193),  # San Francisco, CA
            "60601": (41.8858, -87.6229),   # Chicago, IL
            "78701": (30.2747, -97.7403),   # Austin, TX
            "33101": (25.7752, -80.1947),   # Miami, FL
            "02108": (42.3584, -71.0598),   # Boston, MA
            "98101": (47.6080, -122.3352),  # Seattle, WA
            "30301": (33.7493, -84.3880),   # Atlanta, GA
            "85001": (33.4484, -112.0740),  # Phoenix, AZ
            "80201": (39.7499, -104.9987),  # Denver, CO
        }

    def check_geolocation(
        self,
        transaction: Transaction,
        previous_transaction: Optional[Transaction] = None
    ) -> Dict[str, Any]:
        """
        Perform comprehensive geolocation checks.

        Args:
            transaction: Current transaction
            previous_transaction: Previous transaction for impossible travel check

        Returns:
            Dictionary with geolocation analysis results
        """
        # Get coordinates for all locations
        ip_coords = self._get_coordinates_for_ip(transaction.ip_address)
        billing_coords = self._get_coordinates_for_zip(transaction.billing_zip)
        shipping_coords = self._get_coordinates_for_zip(transaction.shipping_zip)

        # Calculate distances
        ip_billing_distance = self._calculate_distance(ip_coords, billing_coords)
        billing_shipping_distance = self._calculate_distance(billing_coords, shipping_coords)

        # Check for impossible travel
        impossible_travel = False
        travel_details = None

        if previous_transaction:
            impossible_travel, travel_details = self._check_impossible_travel(
                transaction, previous_transaction
            )

        # Calculate geolocation risk score
        geo_risk_score = self._calculate_geolocation_risk_score(
            ip_billing_distance,
            billing_shipping_distance,
            impossible_travel
        )

        # Identify issues
        issues = []

        if ip_billing_distance > self.geo_config.max_distance_km:
            issues.append(
                f"IP location is {ip_billing_distance:.0f} km from billing address"
            )

        if billing_shipping_distance > 500:  # 500km threshold for shipping
            issues.append(
                f"Shipping address is {billing_shipping_distance:.0f} km from billing address"
            )

        if impossible_travel:
            issues.append(f"Impossible travel detected: {travel_details}")

        return {
            "geolocation_risk_score": geo_risk_score,
            "ip_billing_distance_km": ip_billing_distance,
            "billing_shipping_distance_km": billing_shipping_distance,
            "impossible_travel_detected": impossible_travel,
            "travel_details": travel_details,
            "geolocation_issues": issues,
            "ip_coordinates": ip_coords,
            "billing_coordinates": billing_coords,
        }

    def _get_coordinates_for_ip(self, ip_address: str) -> Tuple[float, float]:
        """
        Get coordinates for IP address.
        In production, use IP geolocation service.
        """
        # Simulated IP to location mapping
        ip_location_map = {
            "192.168.1.1": (40.7506, -73.9971),   # New York
            "10.0.0.1": (37.7793, -122.4193),     # San Francisco
            "203.0.113.1": (30.2747, -97.7403),   # Austin
            "198.51.100.1": (41.8858, -87.6229),  # Chicago
        }

        return ip_location_map.get(ip_address, (40.7506, -73.9971))  # Default to NY

    def _get_coordinates_for_zip(self, zip_code: str) -> Tuple[float, float]:
        """
        Get coordinates for ZIP code.
        In production, use geocoding service.
        """
        return self.zip_coordinates.get(zip_code, (40.7506, -73.9971))  # Default to NY

    def _calculate_distance(
        self,
        coords1: Tuple[float, float],
        coords2: Tuple[float, float]
    ) -> float:
        """
        Calculate distance between two coordinates using Haversine formula.

        Args:
            coords1: (latitude, longitude) tuple
            coords2: (latitude, longitude) tuple

        Returns:
            Distance in kilometers
        """
        lat1, lon1 = coords1
        lat2, lon2 = coords2

        # Haversine formula
        R = 6371  # Earth's radius in kilometers

        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)

        a = (math.sin(delta_lat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lon / 2) ** 2)

        c = 2 * math.asin(math.sqrt(a))

        distance = R * c

        return distance

    def _check_impossible_travel(
        self,
        current_txn: Transaction,
        previous_txn: Transaction
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if the time between transactions is too short for the distance traveled.

        Args:
            current_txn: Current transaction
            previous_txn: Previous transaction

        Returns:
            Tuple of (is_impossible, details_string)
        """
        # Get timestamps
        current_time = current_txn.get_timestamp()
        previous_time = previous_txn.get_timestamp()

        time_diff = (current_time - previous_time).total_seconds() / 3600  # Hours

        # Get IP coordinates for both transactions
        current_ip_coords = self._get_coordinates_for_ip(current_txn.ip_address)
        previous_ip_coords = self._get_coordinates_for_ip(previous_txn.ip_address)

        # Calculate distance
        distance_km = self._calculate_distance(previous_ip_coords, current_ip_coords)

        # Check if travel is impossible
        # Assume max travel speed of 900 km/h (commercial aircraft)
        max_possible_distance = time_diff * 900

        if distance_km > self.geo_config.impossible_travel_distance_km:
            if time_diff < self.geo_config.impossible_travel_time_hours:
                details = (
                    f"Traveled {distance_km:.0f} km in {time_diff:.1f} hours "
                    f"(would require {distance_km/time_diff:.0f} km/h)"
                )
                return True, details

        return False, None

    def _calculate_geolocation_risk_score(
        self,
        ip_billing_distance: float,
        billing_shipping_distance: float,
        impossible_travel: bool
    ) -> float:
        """
        Calculate geolocation risk score (0.0-1.0).

        Args:
            ip_billing_distance: Distance between IP and billing address (km)
            billing_shipping_distance: Distance between billing and shipping (km)
            impossible_travel: Whether impossible travel detected

        Returns:
            Risk score from 0.0 (safe) to 1.0 (high risk)
        """
        score = 0.0

        # IP to billing distance scoring
        if ip_billing_distance > self.geo_config.max_distance_km:
            # Normalized score: 0 at threshold, approaching 1.0 at 2000km
            distance_score = min(
                (ip_billing_distance - self.geo_config.max_distance_km) / 1500,
                0.5
            )
            score += distance_score

        # Billing to shipping distance scoring
        if billing_shipping_distance > 500:
            shipping_score = min(billing_shipping_distance / 2000, 0.3)
            score += shipping_score

        # Impossible travel is critical
        if impossible_travel:
            score += 0.6

        return min(score, 1.0)

    def validate_address_consistency(
        self,
        transaction: Transaction
    ) -> Dict[str, Any]:
        """
        Validate consistency between billing and shipping addresses.

        Args:
            transaction: Current transaction

        Returns:
            Dictionary with validation results
        """
        issues = []
        risk_score = 0.0

        # Check if billing and shipping match
        if transaction.billing_zip != transaction.shipping_zip:
            issues.append("Billing and shipping ZIP codes differ")
            risk_score += 0.3

        # Check if shipping to high-risk location
        # In production, maintain a database of high-risk ZIP codes
        high_risk_zips = ["00000", "99999"]
        if transaction.shipping_zip in high_risk_zips:
            issues.append(f"Shipping to high-risk location: {transaction.shipping_zip}")
            risk_score += 0.4

        return {
            "address_consistent": len(issues) == 0,
            "address_risk_score": min(risk_score, 1.0),
            "address_issues": issues,
        }


# Tool function interface for ADK
def geolocation_checker_tool(
    transaction_data: Dict[str, Any],
    previous_transaction_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    ADK-compatible tool function for geolocation checking.

    Args:
        transaction_data: Current transaction as dictionary
        previous_transaction_data: Optional previous transaction as dictionary

    Returns:
        Dictionary containing geolocation analysis results
    """
    tool = GeolocationCheckerTool()

    # Convert dictionaries to objects
    transaction = Transaction.from_dict(transaction_data)
    previous_transaction = (
        Transaction.from_dict(previous_transaction_data)
        if previous_transaction_data
        else None
    )

    # Check geolocation
    result = tool.check_geolocation(transaction, previous_transaction)

    # Also validate address consistency
    address_validation = tool.validate_address_consistency(transaction)
    result.update(address_validation)

    return result
