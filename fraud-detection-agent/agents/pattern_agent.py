"""
Pattern Recognition Agent using Gemini AI for fraud detection.
Analyzes transaction patterns and identifies fraud signatures using Google's Gemini model.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any, List
from datetime import datetime
import json

from models.transaction import Transaction, PatternAnalysis, FraudType
from memory.fraud_memory_bank import memory_bank
from config.settings import config


class PatternRecognitionAgent:
    """
    Agent responsible for pattern-based fraud detection using Gemini AI.

    This agent:
    - Uses Gemini to analyze transaction patterns
    - Identifies known fraud signatures
    - Provides pattern-based risk scoring
    - Generates AI-powered fraud explanations
    """

    def __init__(self):
        self.name = "PatternRecognitionAgent"
        self.gemini_config = config.gemini_config
        self.gemini_available = self._check_gemini_availability()

    def _check_gemini_availability(self) -> bool:
        """Check if Gemini API is available."""
        # Check for API key
        if not self.gemini_config.api_key:
            print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Warning - GOOGLE_API_KEY not set, using rule-based pattern matching")
            return False

        try:
            # Try to import google.generativeai
            import google.generativeai as genai
            genai.configure(api_key=self.gemini_config.api_key)
            return True
        except ImportError:
            print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Warning - google-generativeai not installed, using rule-based pattern matching")
            return False
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Warning - Gemini setup failed: {e}")
            return False

    async def analyze(self, transaction: Transaction) -> PatternAnalysis:
        """
        Analyze transaction for fraud patterns using Gemini AI.

        Args:
            transaction: Transaction to analyze

        Returns:
            PatternAnalysis with detected patterns and AI insights
        """
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Starting pattern analysis for transaction {transaction.transaction_id}")

        # Get user profile and transaction history
        user_profile = memory_bank.get_user_profile(transaction.user_id)
        historical_transactions = memory_bank.get_transaction_history(
            transaction.user_id,
            limit=10
        )

        # Get known fraud patterns
        fraud_patterns = memory_bank.get_fraud_patterns()

        # Detect patterns using rules and AI
        detected_patterns = self._detect_patterns_rule_based(
            transaction, user_profile, historical_transactions
        )

        # Use Gemini for advanced pattern analysis if available
        gemini_analysis = ""
        pattern_confidence = 0.0

        if self.gemini_available:
            gemini_analysis, pattern_confidence = await self._analyze_with_gemini(
                transaction, user_profile, historical_transactions, detected_patterns
            )
        else:
            # Fallback to rule-based confidence
            pattern_confidence = self._calculate_rule_based_confidence(detected_patterns)

        # Calculate pattern risk score
        pattern_risk_score = self._calculate_pattern_risk_score(
            detected_patterns, pattern_confidence
        )

        # Identify suspicious indicators
        suspicious_indicators = self._identify_suspicious_indicators(
            transaction, user_profile, historical_transactions
        )

        # Log findings
        self._log_analysis_results(
            transaction, detected_patterns, pattern_risk_score, gemini_analysis
        )

        return PatternAnalysis(
            pattern_risk_score=pattern_risk_score,
            detected_patterns=detected_patterns,
            pattern_confidence=pattern_confidence,
            gemini_analysis=gemini_analysis,
            suspicious_indicators=suspicious_indicators,
        )

    def _detect_patterns_rule_based(
        self,
        transaction: Transaction,
        user_profile: Any,
        historical_transactions: List[Transaction]
    ) -> List[FraudType]:
        """
        Detect fraud patterns using rule-based logic.

        Args:
            transaction: Current transaction
            user_profile: User behavioral profile
            historical_transactions: Recent transactions

        Returns:
            List of detected fraud types
        """
        detected = []

        # Pattern 1: Card Testing (small transactions)
        if transaction.amount < 5.0:
            small_txn_count = sum(
                1 for t in historical_transactions[-5:]
                if t.amount < 5.0
            )
            if small_txn_count >= 3:
                detected.append(FraudType.CARD_TESTING)

        # Pattern 2: Amount Anomaly
        if user_profile and user_profile.average_transaction_amount > 0:
            if transaction.amount > user_profile.average_transaction_amount * 3:
                detected.append(FraudType.AMOUNT_ANOMALY)

        # Pattern 3: Account Takeover indicators
        if user_profile:
            # New device
            if transaction.device_id not in user_profile.known_devices:
                # New location
                if transaction.billing_zip not in user_profile.typical_locations:
                    # Different shipping address
                    if transaction.billing_zip != transaction.shipping_zip:
                        detected.append(FraudType.ACCOUNT_TAKEOVER)

        # Pattern 4: Suspicious device
        if transaction.device_id.startswith("suspicious_") or not transaction.cvv_provided:
            detected.append(FraudType.SUSPICIOUS_DEVICE)

        return detected

    async def _analyze_with_gemini(
        self,
        transaction: Transaction,
        user_profile: Any,
        historical_transactions: List[Transaction],
        detected_patterns: List[FraudType]
    ) -> tuple[str, float]:
        """
        Use Gemini AI to analyze transaction patterns.

        Args:
            transaction: Current transaction
            user_profile: User behavioral profile
            historical_transactions: Recent transactions
            detected_patterns: Patterns detected by rules

        Returns:
            Tuple of (analysis_text, confidence_score)
        """
        try:
            import google.generativeai as genai

            # Configure Gemini
            model = genai.GenerativeModel(self.gemini_config.model_name)

            # Prepare context
            context = self._prepare_gemini_context(
                transaction, user_profile, historical_transactions, detected_patterns
            )

            # Create prompt
            prompt = f"""You are a fraud detection expert analyzing a financial transaction.

TRANSACTION DATA:
{json.dumps(context['transaction'], indent=2)}

USER PROFILE:
{json.dumps(context['user_profile'], indent=2)}

RECENT TRANSACTION HISTORY:
{json.dumps(context['recent_transactions'], indent=2)}

DETECTED PATTERNS (Rule-based):
{json.dumps(context['detected_patterns'], indent=2)}

KNOWN FRAUD PATTERNS:
{json.dumps(context['fraud_patterns'], indent=2)}

Please analyze this transaction and provide:
1. Whether you believe this transaction is fraudulent (Yes/No/Uncertain)
2. Confidence level (0.0 to 1.0)
3. Key fraud indicators you identified
4. Brief explanation (2-3 sentences)

Format your response as JSON:
{{
  "is_fraudulent": "Yes/No/Uncertain",
  "confidence": 0.0-1.0,
  "indicators": ["indicator1", "indicator2"],
  "explanation": "Brief explanation here"
}}
"""

            # Call Gemini
            response = model.generate_content(
                prompt,
                generation_config={
                    "temperature": self.gemini_config.temperature,
                    "max_output_tokens": self.gemini_config.max_tokens,
                }
            )

            # Parse response
            response_text = response.text.strip()

            # Try to extract JSON from response
            try:
                # Remove markdown code blocks if present
                if "```json" in response_text:
                    response_text = response_text.split("```json")[1].split("```")[0]
                elif "```" in response_text:
                    response_text = response_text.split("```")[1].split("```")[0]

                analysis_data = json.loads(response_text.strip())
                confidence = float(analysis_data.get("confidence", 0.5))
                explanation = analysis_data.get("explanation", response_text[:200])

                return explanation, confidence

            except json.JSONDecodeError:
                # If JSON parsing fails, use raw text
                return response_text[:200], 0.5

        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Gemini analysis failed: {e}")
            return "Gemini analysis unavailable", 0.5

    def _prepare_gemini_context(
        self,
        transaction: Transaction,
        user_profile: Any,
        historical_transactions: List[Transaction],
        detected_patterns: List[FraudType]
    ) -> Dict[str, Any]:
        """Prepare context data for Gemini analysis."""
        return {
            "transaction": {
                "amount": transaction.amount,
                "merchant": transaction.merchant,
                "merchant_category": transaction.merchant_category,
                "billing_zip": transaction.billing_zip,
                "shipping_zip": transaction.shipping_zip,
                "timestamp": transaction.timestamp,
            },
            "user_profile": {
                "total_transactions": user_profile.total_transactions if user_profile else 0,
                "average_amount": user_profile.average_transaction_amount if user_profile else 0,
                "account_age_days": user_profile.account_age_days if user_profile else 0,
            } if user_profile else {"message": "New user - no profile available"},
            "recent_transactions": [
                {
                    "amount": t.amount,
                    "merchant": t.merchant,
                    "timestamp": t.timestamp,
                }
                for t in historical_transactions[:5]
            ],
            "detected_patterns": [p.value for p in detected_patterns],
            "fraud_patterns": [
                {
                    "type": p.pattern_type.value,
                    "description": p.description,
                    "indicators": p.indicators,
                }
                for p in memory_bank.get_fraud_patterns()[:3]
            ],
        }

    def _calculate_rule_based_confidence(
        self,
        detected_patterns: List[FraudType]
    ) -> float:
        """Calculate confidence score based on rule-based detection."""
        if not detected_patterns:
            return 0.9  # High confidence it's not fraud

        # More patterns = lower confidence in safety
        pattern_count = len(detected_patterns)

        if pattern_count >= 3:
            return 0.85  # High confidence it's fraud
        elif pattern_count == 2:
            return 0.65
        else:
            return 0.50

    def _calculate_pattern_risk_score(
        self,
        detected_patterns: List[FraudType],
        confidence: float
    ) -> float:
        """Calculate pattern-based risk score (0.0-1.0)."""
        if not detected_patterns:
            return 0.0

        # Base score from pattern count
        base_score = min(len(detected_patterns) * 0.25, 0.75)

        # Adjust by confidence
        risk_score = base_score * confidence

        # Boost for high-severity patterns
        severity_boost = 0.0
        if FraudType.GEOGRAPHIC_IMPOSSIBLE in detected_patterns:
            severity_boost += 0.2
        if FraudType.ACCOUNT_TAKEOVER in detected_patterns:
            severity_boost += 0.15

        final_score = min(risk_score + severity_boost, 1.0)

        return final_score

    def _identify_suspicious_indicators(
        self,
        transaction: Transaction,
        user_profile: Any,
        historical_transactions: List[Transaction]
    ) -> List[str]:
        """Identify specific suspicious indicators."""
        indicators = []

        # Small transaction
        if transaction.amount < 5.0:
            indicators.append(f"Very small transaction amount: ${transaction.amount:.2f}")

        # Large transaction
        if transaction.amount > 1000:
            indicators.append(f"High-value transaction: ${transaction.amount:.2f}")

        # New user high amount
        if user_profile and user_profile.total_transactions < 3 and transaction.amount > 200:
            indicators.append(f"New user with high transaction amount")

        # Shipping mismatch
        if transaction.billing_zip != transaction.shipping_zip:
            indicators.append("Billing and shipping addresses differ")

        # No CVV
        if not transaction.cvv_provided:
            indicators.append("CVV not provided")

        # Electronics category (high fraud rate)
        if transaction.merchant_category.lower() == "electronics":
            indicators.append("High-risk merchant category: electronics")

        return indicators

    def _log_analysis_results(
        self,
        transaction: Transaction,
        detected_patterns: List[FraudType],
        risk_score: float,
        gemini_analysis: str
    ) -> None:
        """Log pattern analysis results."""
        print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {self.name}: Pattern Analysis Results:")
        print(f"  - Pattern risk score: {risk_score:.3f}")

        if detected_patterns:
            print(f"  - Detected patterns: {[p.value for p in detected_patterns]}")
        else:
            print(f"  ✓ No fraud patterns detected")

        if gemini_analysis and len(gemini_analysis) > 10:
            print(f"  - Gemini insight: {gemini_analysis[:100]}...")

    def get_agent_metadata(self) -> Dict[str, Any]:
        """Get agent metadata for orchestrator."""
        return {
            "name": self.name,
            "type": "parallel",
            "description": "AI-powered pattern recognition using Gemini",
            "capabilities": [
                "Fraud pattern matching",
                "Gemini AI analysis",
                "Behavioral anomaly detection",
            ],
            "gemini_available": self.gemini_available,
        }


# For backwards compatibility and ADK integration
async def pattern_agent_analyze(transaction_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Standalone function for pattern analysis.

    Args:
        transaction_data: Transaction as dictionary

    Returns:
        PatternAnalysis as dictionary
    """
    agent = PatternRecognitionAgent()
    transaction = Transaction.from_dict(transaction_data)
    analysis = await agent.analyze(transaction)

    from dataclasses import asdict
    result = asdict(analysis)
    # Convert enum values
    result['detected_patterns'] = [p.value for p in analysis.detected_patterns]
    return result
