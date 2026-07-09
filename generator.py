"""
UPC Generator Module - Enhanced with Category Support
"""

import random
from PIL import Image, ImageDraw, ImageFont
import io


class UPCGenerator:

    # Category-based first digit options
    CATEGORY_DIGITS = {
        'general_groceries': ['0'],
        'meat_produce': ['2'],
        'drugs_health': ['3'],
        'non_food': ['4'],
        'coupons': ['5'],
        'other': ['6', '7'],
        'reserved': ['1', '8', '9']
    }

    @staticmethod
    def generate_random_upc(category=None):

        if category and category in UPCGenerator.CATEGORY_DIGITS:
            first_digit = random.choice(UPCGenerator.CATEGORY_DIGITS[category])
        else:
            first_digit = str(random.randint(0, 9))

        remaining_10 = ''.join([str(random.randint(0, 9)) for _ in range(10)])

        first_11 = first_digit + remaining_10

        digits = [int(d) for d in first_11]
        total = 0
        for i, digit in enumerate(digits):
            multiplier = 3 if i % 2 == 0 else 1
            total += digit * multiplier

        check_digit = (10 - (total % 10)) % 10

        return first_11 + str(check_digit)

    @staticmethod
    def generate_by_category(category_name):

        return UPCGenerator.generate_random_upc(category=category_name)

    @staticmethod
    def create_barcode_image(upc_code, width=400, height=200):

        image = Image.new('RGB', (width, height), 'white')
        draw = ImageDraw.Draw(image)

        left_patterns = {
            '0': '0001101', '1': '0011001', '2': '0010011', '3': '0111101',
            '4': '0100011', '5': '0110001', '6': '0101111', '7': '0111011',
            '8': '0110111', '9': '0001011'
        }

        right_patterns = {
            '0': '1110010', '1': '1100110', '2': '1101100', '3': '1000010',
            '4': '1011100', '5': '1001110', '6': '1010000', '7': '1000100',
            '8': '1001000', '9': '1110100'
        }

        start_guard = '101'
        middle_guard = '01010'
        end_guard = '101'

        barcode_pattern = start_guard

        for digit in upc_code[:6]:
            barcode_pattern += left_patterns[digit]

        barcode_pattern += middle_guard

        for digit in upc_code[6:]:
            barcode_pattern += right_patterns[digit]

        barcode_pattern += end_guard

        margin = 40
        text_height = 30
        barcode_width = width - (2 * margin)
        barcode_height = height - text_height - margin
        bar_width = barcode_width / len(barcode_pattern)

        x = margin
        for bit in barcode_pattern:
            if bit == '1':
                draw.rectangle(
                    [x, margin, x + bar_width, margin + barcode_height],
                    fill='black'
                )
            x += bar_width

        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        except:
            font = ImageFont.load_default()

        formatted_upc = f"{upc_code[0]} {upc_code[1:6]} {upc_code[6:11]} {upc_code[11]}"

        bbox = draw.textbbox((0, 0), formatted_upc, font=font)
        text_width = bbox[2] - bbox[0]
        text_x = (width - text_width) // 2
        text_y = height - text_height + 5

        draw.text((text_x, text_y), formatted_upc, fill='black', font=font)

        return image

    @staticmethod
    def save_barcode(upc_code, filename):
        image = UPCGenerator.create_barcode_image(upc_code)
        image.save(filename)

    @staticmethod
    def get_barcode_bytes(upc_code):
        image = UPCGenerator.create_barcode_image(upc_code)
        byte_arr = io.BytesIO()
        image.save(byte_arr, format='PNG')
        return byte_arr.getvalue()