#!/usr/bin/env python3
"""
Test cases for the EU Cosmetic Regulation Rule Engine
Tests various scenarios to verify deterministic behavior
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from regulation_engine import RegulationRuleEngine
from regulation_engine.config import Config
from regulation_engine.models import ComplianceStatus
from regulation_engine.formatter import AnswerFormatter


def run_test_case(engine, formatter, question, expected_status, expected_allowed, description):
    """Run a single test case and verify the result."""
    print(f"\n{'='*80}")
    print(f"TEST: {description}")
    print(f"Question: {question}")
    print('='*80)
    
    answer = engine.answer_question(question)
    
    # Verify status
    status_ok = answer.status == expected_status
    allowed_ok = answer.allowed == expected_allowed
    
    print(f"\nResult:")
    print(f"  Status: {answer.status.value} (Expected: {expected_status.value}) {'✓' if status_ok else '✗'}")
    print(f"  Allowed: {answer.allowed} (Expected: {expected_allowed}) {'✓' if allowed_ok else '✗'}")
    print(f"\nReason: {answer.reason}")
    
    if answer.sources:
        print(f"\nSources:")
        for source in answer.sources:
            print(f"  - {source.annex} Reference {source.reference_number}: {source.chemical_name}")
    
    # Print full answer for inspection
    print(f"\nFull Answer:")
    print(formatter.format(answer))
    
    return status_ok and allowed_ok


def main():
    """Run all test cases."""
    print("="*80)
    print("EU COSMETIC REGULATION RULE ENGINE - TEST SUITE")
    print("="*80)
    
    # Initialize engine (will prompt for API key if not set)
    try:
        config = Config.from_env()
        engine = RegulationRuleEngine(config)
        formatter = AnswerFormatter()
    except Exception as e:
        print(f"Error initializing engine: {e}")
        return
    
    test_results = []
    
    # ========================================================================
    # TEST GROUP 1: Prohibited Substances (Annex II)
    # ========================================================================
    print("\n\n" + "="*80)
    print("TEST GROUP 1: PROHIBITED SUBSTANCES (Annex II)")
    print("="*80)
    
    test_results.append((
        "Prohibited - Methotrexate",
        run_test_case(
            engine, formatter,
            "For Methotrexate, used at any percentage in cosmetic products in the EU, what does the regulation say?",
            ComplianceStatus.PROHIBITED,
            False,
            "Methotrexate is in Annex II (prohibited)"
        )
    ))
    
    test_results.append((
        "Prohibited - Spironolactone",
        run_test_case(
            engine, formatter,
            "For Spironolactone, used at 0.1% in anti-acne products in the EU, what does the regulation say?",
            ComplianceStatus.PROHIBITED,
            False,
            "Spironolactone is in Annex II (prohibited, regardless of percentage)"
        )
    ))
    
    test_results.append((
        "Prohibited - Acetylcholine",
        run_test_case(
            engine, formatter,
            "For Acetylcholine, used at any percentage in anti-aging creams in the EU, what does the regulation say?",
            ComplianceStatus.PROHIBITED,
            False,
            "Acetylcholine is in Annex II (prohibited)"
        )
    ))
    
    # ========================================================================
    # TEST GROUP 2: Restricted Substances - ALLOWED Cases
    # ========================================================================
    print("\n\n" + "="*80)
    print("TEST GROUP 2: RESTRICTED SUBSTANCES - ALLOWED")
    print("="*80)
    
    test_results.append((
        "Restricted Allowed - Thioglycolic acid within limit",
        run_test_case(
            engine, formatter,
            "For Thioglycolic acid, used at 10% in hair waving or straightening products in the EU, what does the regulation say?",
            ComplianceStatus.RESTRICTED_ALLOWED,
            True,
            "Thioglycolic acid at 10% is within allowed range (8-11%)"
        )
    ))
    
    test_results.append((
        "Restricted Allowed - Ammonia within limit",
        run_test_case(
            engine, formatter,
            "For Ammonia, used at 5% in hair products in the EU, what does the regulation say?",
            ComplianceStatus.RESTRICTED_ALLOWED,
            True,
            "Ammonia at 5% is within allowed limit (6%)"
        )
    ))
    
    test_results.append((
        "Restricted Allowed - Oxalic acid within limit",
        run_test_case(
            engine, formatter,
            "For Oxalic acid, used at 3% in hair products in the EU, what does the regulation say?",
            ComplianceStatus.RESTRICTED_ALLOWED,
            True,
            "Oxalic acid at 3% is within allowed limit (5%)"
        )
    ))
    
    # ========================================================================
    # TEST GROUP 3: Restricted Substances - NOT ALLOWED Cases
    # ========================================================================
    print("\n\n" + "="*80)
    print("TEST GROUP 3: RESTRICTED SUBSTANCES - NOT ALLOWED")
    print("="*80)
    
    test_results.append((
        "Restricted Not Allowed - Thioglycolic acid exceeds limit",
        run_test_case(
            engine, formatter,
            "For Thioglycolic acid, used at 15% in hair waving or straightening products in the EU, what does the regulation say?",
            ComplianceStatus.RESTRICTED_NOT_ALLOWED,
            False,
            "Thioglycolic acid at 15% exceeds maximum allowed (11%)"
        )
    ))
    
    test_results.append((
        "Restricted Not Allowed - Ammonia exceeds limit",
        run_test_case(
            engine, formatter,
            "For Ammonia, used at 8% in hair products in the EU, what does the regulation say?",
            ComplianceStatus.RESTRICTED_NOT_ALLOWED,
            False,
            "Ammonia at 8% exceeds maximum allowed (6%)"
        )
    ))
    
    # ========================================================================
    # TEST GROUP 4: Edge Cases
    # ========================================================================
    print("\n\n" + "="*80)
    print("TEST GROUP 4: EDGE CASES")
    print("="*80)
    
    test_results.append((
        "Not Found - Unknown ingredient",
        run_test_case(
            engine, formatter,
            "For XYZ-123-Chemical, used at 5% in face cream in the EU, what does the regulation say?",
            ComplianceStatus.NOT_FOUND,
            True,
            "Unknown ingredient not in Annex II or III (subject to general safety requirements)"
        )
    ))
    
    test_results.append((
        "Restricted Allowed - At maximum limit",
        run_test_case(
            engine, formatter,
            "For Thioglycolic acid, used at 11% in hair waving or straightening products in the EU, what does the regulation say?",
            ComplianceStatus.RESTRICTED_ALLOWED,
            True,
            "Thioglycolic acid at exactly maximum allowed (11%)"
        )
    ))
    
    # ========================================================================
    # TEST SUMMARY
    # ========================================================================
    print("\n\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)
    
    print(f"\nTotal Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {passed/total*100:.1f}%")
    
    print("\nDetailed Results:")
    for test_name, result in test_results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {test_name}")
    
    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review the output above.")


if __name__ == '__main__':
    main()


