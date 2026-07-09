"""
Enhanced test script to verify all new UPC Validator features:
1. Product category recognition
2. Missing digit detection and solving
3. Incorrect check digit correction
"""

from validator import UPCValidator
from generator import UPCGenerator

def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80 + "\n")

def test_category_recognition():
    """Test product category recognition based on first digit."""
    print_section("TEST 1: PRODUCT CATEGORY RECOGNITION")

    test_cases = [
        ("036000291452", "General Groceries"),
        ("212345678905", "Meat and Produce"),
        ("312345678905", "Drugs and Health Products"),
        ("412345678903", "Non-Food Items"),
        ("512345678901", "Coupons"),
        ("612345678909", "Other Items"),
        ("712345678907", "Other Items"),
        ("112345678904", "Reserved for Future Use"),
        ("812345678908", "Reserved for Future Use"),
        ("912345678906", "Reserved for Future Use"),
    ]

    print("Testing category detection for various first digits:\n")

    all_passed = True
    for upc, expected_category in test_cases:
        result = UPCValidator.validate(upc)
        detected_category = result.get('category', 'Unknown')

        status = "✅" if detected_category == expected_category else "❌"
        print(f"{status} UPC: {upc}")
        print(f"   Expected: {expected_category}")
        print(f"   Detected: {detected_category}")

        if detected_category != expected_category:
            all_passed = False
        print()

    if all_passed:
        print("✅ All category recognition tests PASSED!\n")
    else:
        print("❌ Some category recognition tests FAILED!\n")

    return all_passed

def test_missing_digit_detection():
    """Test missing digit detection and solving."""
    print_section("TEST 2: MISSING DIGIT DETECTION & SOLVING")

    test_cases = [
        ("03600029145?", "2", "036000291452"),  # Missing last digit
        ("?12345678905", "0", "012345678905"),  # Missing first digit
        ("0123456789?5", "0", "012345678905"),  # Missing 11th digit
    ]

    print("Testing missing digit solving:\n")

    all_passed = True
    for incomplete_upc, expected_digit, expected_complete in test_cases:
        print(f"Input: {incomplete_upc}")
        result = UPCValidator.validate(incomplete_upc)

        if result.get('has_missing_digit'):
            missing_info = result.get('missing_digit_info', {})

            if missing_info.get('solvable'):
                found_digit = str(missing_info.get('missing_digit', ''))
                complete_u