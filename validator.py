class UPCValidator:

    CATEGORY_MAP = {
        '0': 'General Groceries',
        '2': 'Meat and Produce',
        '3': 'Drugs and Health Products',
        '4': 'Non-Food Items',
        '5': 'Coupons',
        '6': 'Other Items',
        '7': 'Other Items',
        '1': 'Reserved for Future Use',
        '8': 'Reserved for Future Use',
        '9': 'Reserved for Future Use'
    }

    @staticmethod
    def get_product_category(upc_code):
        if not upc_code or len(upc_code) == 0:
            return "Unknown Category"

        first_digit = upc_code[0]
        return UPCValidator.CATEGORY_MAP.get(first_digit, "Unknown Category")

    @staticmethod
    def detect_missing_digit(upc_input):
        if '?' not in upc_input:
            return None

        missing_count = upc_input.count('?')
        missing_positions = [i for i, c in enumerate(upc_input) if c == '?']

        if missing_count > 1:
            return {
                'detected': True,
                'solvable': False,
                'message': f'❌ Multiple missing digits detected ({missing_count}). Cannot auto-solve.',
                'steps': [
                    "╔" + "═" * 70 + "╗",
                    "║" + " " * 18 + "MISSING DIGIT DETECTION" + " " * 29 + "║",
                    "╚" + "═" * 70 + "╝",
                    "",
                    f"❌ Multiple missing digits detected ({missing_count}).",
                    "   I can only solve for one missing digit at a time.",
                    "",
                    "═" * 70
                ]
            }

        missing_pos = missing_positions[0]

        steps = []
        steps.append("╔" + "═" * 70 + "╗")
        steps.append("║" + " " * 18 + "MISSING DIGIT SOLUTION" + " " * 30 + "║")
        steps.append("╚" + "═" * 70 + "╝")
        steps.append("")
        steps.append("📋 PROBLEM:")
        steps.append(f"   Your input: {upc_input}")
        steps.append(f"   Missing digit at position {missing_pos + 1}")
        steps.append("")
        steps.append("─" * 70)
        steps.append("")
        steps.append("📖 STEP-BY-STEP SOLUTION:")
        steps.append("")
        steps.append("The UPC check digit algorithm requires:")
        steps.append("  • Multiply digits at odd positions (1,3,5,7,9,11) by 3")
        steps.append("  • Multiply digits at even positions (2,4,6,8,10,12) by 1")
        steps.append("  • Sum all results")
        steps.append("  • Total must be divisible by 10 (remainder = 0)")
        steps.append("")

        multiplier = 3 if missing_pos % 2 == 0 else 1
        steps.append(f"Step 1: The missing digit is at position {missing_pos + 1}")
        steps.append(f"        This position uses multiplier: ×{multiplier}")
        steps.append("")

        known_sum = 0
        calc_parts = []
        for i, char in enumerate(upc_input):
            if char != '?':
                digit = int(char)
                mult = 3 if i % 2 == 0 else 1
                contribution = digit * mult
                known_sum += contribution
                calc_parts.append(f"({digit}×{mult})")

        steps.append("Step 2: Calculate sum of all known digits:")
        steps.append(f"        {' + '.join(calc_parts)}")
        steps.append(f"        = {known_sum}")
        steps.append("")

        steps.append("Step 3: Find which digit (0-9) makes the total divisible by 10:")
        steps.append("")

        correct_digit = None
        for test_digit in range(10):
            test_contribution = test_digit * multiplier
            test_total = known_sum + test_contribution

            steps.append(f"        Testing {test_digit}: {known_sum} + ({test_digit}×{multiplier}) = {test_total}")
            steps.append(f"                    {test_total} ÷ 10 = remainder {test_total % 10}")

            if test_total % 10 == 0:
                steps.append(f"                    ✅ Perfect! The missing digit is {test_digit}")
                correct_digit = test_digit
                break
            else:
                steps.append(f"                    ❌ Not divisible by 10, try next...")
            steps.append("")

        if correct_digit is not None:
            complete_upc = upc_input.replace('?', str(correct_digit))
            category = UPCValidator.get_product_category(complete_upc)

            steps.append("─" * 70)
            steps.append("")
            steps.append("✅ SOLUTION:")
            steps.append(f"   Missing digit:    {correct_digit}")
            steps.append(f"   Complete UPC:     {complete_upc}")
            steps.append(f"   Product Category: {category}")
            steps.append("")
            steps.append("═" * 70)

            return {
                'detected': True,
                'solvable': True,
                'missing_digit': correct_digit,
                'complete_upc': complete_upc,
                'category': category,
                'steps': steps,
                'message': f'✅ Missing digit: {correct_digit}\nComplete UPC: {complete_upc}\nCategory: {category}'
            }
        else:
            steps.append("❌ Could not find a valid digit.")
            steps.append("")
            steps.append("═" * 70)
            return {
                'detected': True,
                'solvable': False,
                'steps': steps,
                'message': '❌ Could not solve for missing digit.'
            }

    @staticmethod
    def find_typo_position(upc_code):
        if len(upc_code) != 12 or not upc_code.isdigit():
            return None

        digits = [int(d) for d in upc_code]
        total = sum(digit * (3 if i % 2 == 0 else 1) for i, digit in enumerate(digits))

        if total % 10 == 0:
            return None  # Already valid

        steps = []
        steps.append("╔" + "═" * 70 + "╗")
        steps.append("║" + " " * 22 + "TYPO CORRECTION" + " " * 33 + "║")
        steps.append("╚" + "═" * 70 + "╝")
        steps.append("")
        steps.append("📋 PROBLEM:")
        steps.append(f"   Your input: {upc_code}")
        steps.append(f"   Current sum: {total}")
        steps.append(f"   {total} ÷ 10 = remainder {total % 10}")
        steps.append(f"   ❌ Not valid (remainder should be 0)")
        steps.append("")
        steps.append("─" * 70)
        steps.append("")
        steps.append("📖 STEP-BY-STEP SOLUTION:")
        steps.append("")
        steps.append("I'll scan all 12 positions to find which digit needs correction.")
        steps.append("")

        possible_corrections = []

        for pos in range(12):
            current_digit = int(upc_code[pos])
            multiplier = 3 if pos % 2 == 0 else 1

            for test_digit in range(10):
                if test_digit == current_digit:
                    continue

                new_contribution = test_digit * multiplier
                old_contribution = current_digit * multiplier
                new_total = total - old_contribution + new_contribution

                if new_total % 10 == 0:
                    corrected_upc = upc_code[:pos] + str(test_digit) + upc_code[pos + 1:]
                    possible_corrections.append({
                        'position': pos,
                        'current_digit': current_digit,
                        'correct_digit': test_digit,
                        'corrected_upc': corrected_upc,
                        'old_contribution': old_contribution,
                        'new_contribution': new_contribution,
                        'new_total': new_total,
                        'multiplier': multiplier
                    })

        if not possible_corrections:
            steps.append("❌ Could not find a single-digit correction.")
            steps.append("   The UPC may have multiple errors.")
            steps.append("")
            steps.append("═" * 70)
            return {
                'has_typo': False,
                'steps': steps,
                'message': '❌ Could not find a single-digit typo.'
            }

        correction = None
        for priority_pos in range(11, -1, -1):
            for corr in possible_corrections:
                if corr['position'] == priority_pos:
                    correction = corr
                    break
            if correction:
                break

        if not correction:
            correction = possible_corrections[0]

        pos = correction['position']
        current_digit = correction['current_digit']
        test_digit = correction['correct_digit']
        corrected_upc = correction['corrected_upc']
        old_contribution = correction['old_contribution']
        new_contribution = correction['new_contribution']
        new_total = correction['new_total']
        multiplier = correction['multiplier']

        category = UPCValidator.get_product_category(corrected_upc)

        steps.append("🔍 Scanning all positions:")
        steps.append("")
        for i in range(12):
            if i == pos:
                steps.append(f"   Position {i + 1}: {upc_code[i]} ❌ Found the error here!")
            else:
                steps.append(f"   Position {i + 1}: {upc_code[i]} ✓")
        steps.append("")
        steps.append("─" * 70)
        steps.append("")

        steps.append(f"Step 1: Identified wrong digit at position {pos + 1}")
        steps.append(f"        Current digit: {current_digit}")
        steps.append(f"        This position uses multiplier: ×{multiplier}")
        steps.append("")

        steps.append("Step 2: Calculate current contribution:")
        steps.append(f"        {current_digit} × {multiplier} = {old_contribution}")
        steps.append("")

        steps.append(f"Step 3: Find what digit makes the sum valid:")
        steps.append(f"        Changing {current_digit} → {test_digit}:")
        steps.append(f"        New contribution: {test_digit} × {multiplier} = {new_contribution}")
        steps.append(f"        Difference: {new_contribution - old_contribution:+d}")
        steps.append("")
        steps.append(f"        Old sum: {total}")
        steps.append(f"        New sum: {total} {new_contribution - old_contribution:+d} = {new_total}")
        steps.append(f"        Check: {new_total} ÷ 10 = remainder {new_total % 10}")
        steps.append(f"        ✅ Perfect! Remainder is 0")
        steps.append("")
        steps.append("─" * 70)
        steps.append("")
        steps.append("✅ SOLUTION:")
        steps.append(f"   Position with error: {pos + 1}")
        steps.append(f"   Wrong digit:         {current_digit}")
        steps.append(f"   Correct digit:       {test_digit}")
        steps.append("")
        steps.append(f"   Your input:     {upc_code}")
        steps.append(f"   Corrected UPC:  {corrected_upc}")
        steps.append(f"                   {' ' * pos}^ (corrected here)")
        steps.append("")
        steps.append(f"   Product Category: {category}")
        steps.append("")
        steps.append("═" * 70)

        return {
            'has_typo': True,
            'position': pos + 1,
            'wrong_digit': current_digit,
            'correct_digit': test_digit,
            'corrected_upc': corrected_upc,
            'category': category,
            'steps': steps,
            'message': f'✅ Typo found at position {pos + 1}\nChange {current_digit} → {test_digit}\nCorrected UPC: {corrected_upc}'
        }

    @staticmethod
    def get_metadata(upc_code):
        if len(upc_code) != 12 or not upc_code.isdigit():
            return {}

        number_system = upc_code[0]
        manufacturer_code = upc_code[1:6]
        product_code = upc_code[6:11]
        check_digit = upc_code[11]

        number_system_map = {
            '0': 'Regular UPC codes (USA/Canada)',
            '1': 'Regular UPC codes (USA/Canada)',
            '2': 'Random weight items (produce, meat, etc.)',
            '3': 'Drugs and health-related products (NDC)',
            '4': 'Loyalty cards and in-store use',
            '5': 'Coupons',
            '6': 'Regular UPC codes',
            '7': 'Regular UPC codes',
            '8': 'Regular UPC codes',
            '9': 'Regular UPC codes'
        }

        usage_context = {
            '0': 'Used for most retail products',
            '1': 'Used for most retail products',
            '2': 'Price embedded in barcode (weight/price varies)',
            '3': 'National Drug Code (NDC) format',
            '4': 'Not for point-of-sale scanning',
            '5': 'Discount amount encoded in product code',
            '6': 'General merchandise',
            '7': 'General merchandise',
            '8': 'General merchandise',
            '9': 'General merchandise'
        }

        is_restricted = False
        if manufacturer_code.startswith('00000') or manufacturer_code.startswith('00001'):
            is_restricted = True

        category = UPCValidator.get_product_category(upc_code)

        metadata = {
            'number_system': number_system,
            'number_system_desc': number_system_map.get(number_system, 'Unknown'),
            'usage_context': usage_context.get(number_system, 'General use'),
            'manufacturer_code': manufacturer_code,
            'product_code': product_code,
            'check_digit': check_digit,
            'format': 'UPC-A (Standard 12-digit)',
            'structure': f'{number_system}-{manufacturer_code}-{product_code}-{check_digit}',
            'gs1_prefix': f'0{number_system}' if number_system in ['0', '1'] else number_system,
            'is_restricted': is_restricted,
            'barcode_type': 'UPC-A / EAN-13 Compatible',
            'origin': 'USA/Canada (GS1 US)' if number_system in ['0', '1'] else 'Special Use',
            'category': category
        }

        return metadata

    @staticmethod
    def validate(upc_code):
        # Remove any spaces or dashes
        upc_code = upc_code.replace(" ", "").replace("-", "")

        missing_result = UPCValidator.detect_missing_digit(upc_code)
        if missing_result and missing_result['detected']:
            # Only show missing digit solution
            return {
                'valid': False,
                'has_missing_digit': True,
                'missing_digit_info': missing_result,
                'steps': missing_result['steps'],
                'sum': 0,
                'message': missing_result['message']
            }

        if not upc_code.isdigit():
            return {
                'valid': False,
                'steps': ['❌ Invalid: UPC must contain only digits'],
                'sum': 0,
                'message': '❌ Invalid: UPC must contain only digits'
            }

        if len(upc_code) != 12:
            return {
                'valid': False,
                'steps': [f'❌ Invalid: UPC must be exactly 12 digits (got {len(upc_code)})'],
                'sum': 0,
                'message': f'❌ Invalid: UPC must be exactly 12 digits (got {len(upc_code)})'
            }

        digits = [int(d) for d in upc_code]

        metadata = UPCValidator.get_metadata(upc_code)
        category = metadata.get('category', 'Unknown')

        total = sum(digit * (3 if i % 2 == 0 else 1) for i, digit in enumerate(digits))

        is_valid = (total % 10) == 0

        if is_valid:
            steps = []
            steps.append("╔" + "═" * 70 + "╗")
            steps.append("║" + " " * 20 + "UPC CODE VALIDATION" + " " * 31 + "║")
            steps.append("╚" + "═" * 70 + "╝")
            steps.append("")

            if metadata:
                steps.append("📊 UPC METADATA & STRUCTURE:")
                steps.append("─" * 70)
                steps.append(f"  UPC Code:           {upc_code}")
                steps.append(f"  Format:             {metadata.get('format', 'N/A')}")
                steps.append(f"  Barcode Type:       {metadata.get('barcode_type', 'N/A')}")
                steps.append(f"  Structure:          {metadata.get('structure', 'N/A')}")
                steps.append(f"  📦 Category:        {category}")
                steps.append("")

                steps.append("  📍 BREAKDOWN:")
                steps.append(f"     Number System:      {metadata.get('number_system', 'N/A')}")
                steps.append(f"     ├─ Description:     {metadata.get('number_system_desc', 'N/A')}")
                steps.append(f"     ├─ Usage:           {metadata.get('usage_context', 'N/A')}")
                steps.append(f"     └─ Origin:          {metadata.get('origin', 'N/A')}")
                steps.append("")
                steps.append(f"     Manufacturer Code:  {metadata.get('manufacturer_code', 'N/A')}")
                steps.append(f"     └─ Company ID assigned by GS1")
                steps.append("")
                steps.append(f"     Product Code:       {metadata.get('product_code', 'N/A')}")
                steps.append(f"     └─ Item number assigned by manufacturer")
                steps.append("")
                steps.append(f"     Check Digit:        {metadata.get('check_digit', 'N/A')}")
                steps.append(f"     └─ Validation digit (last digit)")

                if metadata.get('is_restricted'):
                    steps.append("")
                    steps.append("  ⚠️  Note: This appears to be a restricted distribution code")

                steps.append("")
                steps.append(f"  🌐 GS1 Prefix:      {metadata.get('gs1_prefix', 'N/A')}")
                steps.append("")
                steps.append("─" * 70)
                steps.append("")

            steps.append("🔢 VALIDATION CALCULATION:")
            steps.append("─" * 70)
            steps.append("Formula: 3a₁ + a₂ + 3a₃ + a₄ + 3a₅ + a₆ + 3a₇ + a₈ + 3a₉ + a₁₀ + 3a₁₁ + a₁₂")
            steps.append("")

            positions = "Position: " + " ".join([f"a{i + 1:2d}" for i in range(12)])
            values = "Digit:    " + " ".join([f"{d:3d}" for d in digits])
            multipliers = "Multiply: " + " ".join([f"×{3 if i % 2 == 0 else 1:2d}" for i in range(12)])

            steps.append(positions)
            steps.append(values)
            steps.append(multipliers)
            steps.append("")

            steps.append("Calculations:")
            for i, digit in enumerate(digits):
                multiplier = 3 if i % 2 == 0 else 1
                result = digit * multiplier
                steps.append(f"  a{i + 1:2d}: {multiplier} × {digit} = {result}")

            steps.append("")
            steps.append(f"Sum: {' + '.join([str(d * 3) if i % 2 == 0 else str(d) for i, d in enumerate(digits)])}")
            steps.append(f"   = {total}")
            steps.append("")

            steps.append(f"Modulo Check: {total} mod 10 = {total % 10}")
            steps.append("")
            steps.append("─" * 70)
            steps.append("✅ RESULT: VALID UPC")
            steps.append(f"   The sum ({total}) is divisible by 10.")
            steps.append(f"   This UPC code passes the check digit validation.")
            steps.append(f"   📦 Product Category: {category}")
            steps.append("")
            steps.append("═" * 70)

            return {
                'valid': True,
                'steps': steps,
                'sum': total,
                'message': f"✅ VALID UPC\nCategory: {category}",
                'category': category
            }
        else:
            typo_result = UPCValidator.find_typo_position(upc_code)

            if typo_result and typo_result.get('has_typo'):
                return {
                    'valid': False,
                    'has_typo': True,
                    'typo_info': typo_result,
                    'steps': typo_result['steps'],
                    'sum': total,
                    'message': typo_result['message'],
                    'category': typo_result.get('category')
                }
            else:
                # Could not find correction
                steps = []
                steps.append("╔" + "═" * 70 + "╗")
                steps.append("║" + " " * 22 + "VALIDATION FAILED" + " " * 31 + "║")
                steps.append("╚" + "═" * 70 + "╝")
                steps.append("")
                steps.append("❌ RESULT: INVALID UPC")
                steps.append(f"   The sum ({total}) is NOT divisible by 10.")
                steps.append(f"   Could not determine a single-digit correction.")
                steps.append("")
                steps.append("═" * 70)

                return {
                    'valid': False,
                    'steps': steps,
                    'sum': total,
                    'message': "❌ INVALID UPC"
                }

    @staticmethod
    def calculate_check_digit(first_11_digits):
        if len(first_11_digits) != 11 or not first_11_digits.isdigit():
            raise ValueError("Must provide exactly 11 digits")

        digits = [int(d) for d in first_11_digits]
        total = sum(digit * (3 if i % 2 == 0 else 1) for i, digit in enumerate(digits))
        check_digit = (10 - (total % 10)) % 10

        return first_11_digits + str(check_digit)