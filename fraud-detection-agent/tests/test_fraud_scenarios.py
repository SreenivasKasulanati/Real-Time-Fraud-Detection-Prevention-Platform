"""
Comprehensive test scenarios for fraud detection platform.
Tests all 5 fraud patterns and validates agent behavior.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime, timedelta
from typing import List

from main import FraudDetectionOrchestrator
from models.transaction import Transaction, DecisionType, FraudType
from data.generate_test_data import TransactionDataGenerator


class FraudDetectionTestSuite:
    """
    Comprehensive test suite for fraud detection system.
    Tests all 5 fraud patterns and edge cases.
    """

    def __init__(self):
        self.orchestrator = FraudDetectionOrchestrator()
        self.generator = TransactionDataGenerator()
        self.test_results = []

    async def test_scenario_1_velocity_abuse(self) -> bool:
        """
        Test Scenario 1: Velocity Abuse
        Multiple rapid transactions in short time period.
        Expected: DECLINE or MANUAL_REVIEW
        """
        print("\n" + "="*80)
        print("TEST SCENARIO 1: Velocity Abuse")
        print("="*80)

        user_id = "test_user_velocity"
        base_timestamp = datetime.now()

        # Generate velocity abuse pattern
        transactions = self.generator.generate_velocity_abuse_fraud(
            user_id=user_id,
            base_timestamp=base_timestamp
        )

        # Process first few normal transactions
        for txn in transactions[:3]:
            await self.orchestrator.process_transaction(txn)

        # Process the rapid burst (should trigger velocity detection)
        decisions = []
        for txn in transactions[3:6]:
            decision = await self.orchestrator.process_transaction(txn)
            decisions.append(decision)

        # Validate: Should detect velocity abuse
        last_decision = decisions[-1]
        passed = (
            last_decision.decision in [DecisionType.DECLINE, DecisionType.MANUAL_REVIEW] and
            last_decision.composite_risk_score > 0.5
        )

        self._log_test_result("Velocity Abuse", passed, last_decision)
        return passed

    async def test_scenario_2_geographic_impossible(self) -> bool:
        """
        Test Scenario 2: Geographic Impossible Travel
        Transactions from distant locations within impossible timeframe.
        Expected: DECLINE
        """
        print("\n" + "="*80)
        print("TEST SCENARIO 2: Geographic Impossible Travel")
        print("="*80)

        user_id = "test_user_geo"

        # Generate geographic impossible pattern
        transactions = self.generator.generate_geographic_impossible_fraud(
            user_id=user_id,
            base_timestamp=datetime.now()
        )

        # Process first transaction (normal)
        decision1 = await self.orchestrator.process_transaction(transactions[0])

        # Process second transaction (impossible travel)
        decision2 = await self.orchestrator.process_transaction(transactions[1])

        # Validate: Should detect impossible travel
        passed = (
            decision2.composite_risk_score > 0.4 and
            (decision2.device_analysis.geolocation_mismatch or
             decision2.composite_risk_score > 0.6)
        )

        self._log_test_result("Geographic Impossible", passed, decision2)
        return passed

    async def test_scenario_3_amount_anomaly(self) -> bool:
        """
        Test Scenario 3: Amount Anomaly
        Transaction significantly larger than user's typical pattern.
        Expected: MANUAL_REVIEW or DECLINE
        """
        print("\n" + "="*80)
        print("TEST SCENARIO 3: Amount Anomaly")
        print("="*80)

        user_id = "test_user_amount"

        # First, establish normal pattern with small transactions
        for i in range(5):
            normal_txn = self.generator.generate_legitimate_transaction(
                user_id=user_id,
                timestamp=datetime.now() - timedelta(days=5-i)
            )
            normal_txn.amount = 25.00  # Small consistent amounts
            await self.orchestrator.process_transaction(normal_txn)

        # Now send large anomalous transaction
        anomaly_txn = self.generator.generate_amount_anomaly_fraud(
            user_id=user_id,
            timestamp=datetime.now()
        )

        decision = await self.orchestrator.process_transaction(anomaly_txn)

        # Validate: Should detect amount anomaly
        passed = (
            decision.risk_analysis.amount_anomaly_detected or
            decision.composite_risk_score > 0.4
        )

        self._log_test_result("Amount Anomaly", passed, decision)
        return passed

    async def test_scenario_4_account_takeover(self) -> bool:
        """
        Test Scenario 4: Account Takeover
        New device, different location, no CVV - signs of account compromise.
        Expected: DECLINE or MANUAL_REVIEW
        """
        print("\n" + "="*80)
        print("TEST SCENARIO 4: Account Takeover")
        print("="*80)

        user_id = "test_user_ato"

        # Establish normal pattern
        for i in range(5):
            normal_txn = self.generator.generate_legitimate_transaction(
                user_id=user_id,
                timestamp=datetime.now() - timedelta(days=5-i)
            )
            normal_txn.device_id = "device_001"  # Same device
            normal_txn.billing_zip = "10001"  # Same location
            await self.orchestrator.process_transaction(normal_txn)

        # Account takeover attempt
        ato_txn = self.generator.generate_account_takeover_fraud(
            user_id=user_id,
            timestamp=datetime.now()
        )

        decision = await self.orchestrator.process_transaction(ato_txn)

        # Validate: Should detect suspicious activity
        passed = (
            decision.device_analysis.is_new_device and
            decision.composite_risk_score > 0.3
        )

        self._log_test_result("Account Takeover", passed, decision)
        return passed

    async def test_scenario_5_card_testing(self) -> bool:
        """
        Test Scenario 5: Card Testing
        Multiple small transactions to test stolen card validity.
        Expected: MANUAL_REVIEW or DECLINE
        """
        print("\n" + "="*80)
        print("TEST SCENARIO 5: Card Testing")
        print("="*80)

        user_id = "test_user_cardtest"

        # Generate card testing pattern
        transactions = self.generator.generate_card_testing_fraud(
            user_id=user_id,
            base_timestamp=datetime.now()
        )

        # Process all card testing transactions
        decisions = []
        for txn in transactions:
            decision = await self.orchestrator.process_transaction(txn)
            decisions.append(decision)

        # Validate: Later transactions should be flagged
        last_decision = decisions[-1]
        passed = (
            FraudType.CARD_TESTING in last_decision.fraud_types or
            last_decision.velocity_analysis.velocity_risk_score > 0.3
        )

        self._log_test_result("Card Testing", passed, last_decision)
        return passed

    async def test_scenario_6_legitimate_transaction(self) -> bool:
        """
        Test Scenario 6: Legitimate Transaction
        Normal transaction should be approved.
        Expected: APPROVE
        """
        print("\n" + "="*80)
        print("TEST SCENARIO 6: Legitimate Transaction")
        print("="*80)

        user_id = "test_user_legit"

        # Establish normal pattern
        for i in range(5):
            normal_txn = self.generator.generate_legitimate_transaction(
                user_id=user_id,
                timestamp=datetime.now() - timedelta(days=5-i)
            )
            await self.orchestrator.process_transaction(normal_txn)

        # Another normal transaction
        legit_txn = self.generator.generate_legitimate_transaction(
            user_id=user_id,
            timestamp=datetime.now()
        )

        decision = await self.orchestrator.process_transaction(legit_txn)

        # Validate: Should be approved
        passed = (
            decision.decision == DecisionType.APPROVE and
            decision.composite_risk_score < 0.4
        )

        self._log_test_result("Legitimate Transaction", passed, decision)
        return passed

    async def test_scenario_7_feedback_loop(self) -> bool:
        """
        Test Scenario 7: Feedback Loop
        Process manual review feedback and verify learning.
        Expected: Successful feedback processing
        """
        print("\n" + "="*80)
        print("TEST SCENARIO 7: Feedback Loop")
        print("="*80)

        # Generate a transaction that goes to manual review
        txn = self.generator.generate_amount_anomaly_fraud(
            user_id="test_user_feedback",
            timestamp=datetime.now()
        )

        decision = await self.orchestrator.process_transaction(txn)

        # Simulate manual review - confirm it's fraud
        feedback_result = await self.orchestrator.process_manual_review_feedback(
            transaction_id=decision.transaction_id,
            is_fraud=True,
            reviewer_notes="Confirmed fraudulent - stolen card"
        )

        # Validate: Feedback processed successfully
        passed = (
            feedback_result['success'] and
            feedback_result['is_fraud'] == True
        )

        print(f"\nFeedback Loop Test:")
        print(f"  Transaction ID: {decision.transaction_id}")
        print(f"  Feedback Processed: {feedback_result['success']}")
        print(f"  Original Decision: {feedback_result.get('original_decision', 'N/A')}")
        print(f"  Result: {'✅ PASSED' if passed else '❌ FAILED'}")

        self.test_results.append(("Feedback Loop", passed))
        return passed

    def _log_test_result(self, scenario_name: str, passed: bool, decision) -> None:
        """Log test result details."""
        print(f"\n{scenario_name} Test Results:")
        print(f"  Decision: {decision.decision.value}")
        print(f"  Risk Score: {decision.composite_risk_score:.3f}")
        print(f"  Fraud Types: {[ft.value for ft in decision.fraud_types]}")
        print(f"  Result: {'✅ PASSED' if passed else '❌ FAILED'}")

        self.test_results.append((scenario_name, passed))

    async def run_all_tests(self) -> None:
        """Run all test scenarios."""
        print("\n" + "🧪" + "="*78 + "🧪")
        print("FRAUD DETECTION PLATFORM - COMPREHENSIVE TEST SUITE")
        print("🧪" + "="*78 + "🧪\n")

        tests = [
            self.test_scenario_1_velocity_abuse,
            self.test_scenario_2_geographic_impossible,
            self.test_scenario_3_amount_anomaly,
            self.test_scenario_4_account_takeover,
            self.test_scenario_5_card_testing,
            self.test_scenario_6_legitimate_transaction,
            self.test_scenario_7_feedback_loop,
        ]

        for test in tests:
            try:
                await test()
            except Exception as e:
                print(f"\n❌ Test failed with exception: {e}")
                import traceback
                traceback.print_exc()
                self.test_results.append((test.__name__, False))

        # Print summary
        self._print_test_summary()

    def _print_test_summary(self) -> None:
        """Print test summary."""
        print("\n" + "="*80)
        print("📊 TEST SUMMARY")
        print("="*80)

        total = len(self.test_results)
        passed = sum(1 for _, result in self.test_results if result)
        failed = total - passed

        for scenario, result in self.test_results:
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"  {scenario}: {status}")

        print(f"\n{'='*80}")
        print(f"Total Tests: {total}")
        print(f"Passed: {passed} ({passed/total*100:.1f}%)")
        print(f"Failed: {failed} ({failed/total*100:.1f}%)")
        print(f"{'='*80}")

        # Print system statistics
        self.orchestrator.print_statistics()

        if passed == total:
            print("\n🎉 ALL TESTS PASSED! 🎉\n")
        else:
            print(f"\n⚠️  {failed} TEST(S) FAILED ⚠️\n")


async def main():
    """Main test entry point."""
    test_suite = FraudDetectionTestSuite()
    await test_suite.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
