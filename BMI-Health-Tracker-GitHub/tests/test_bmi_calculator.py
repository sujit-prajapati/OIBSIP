"""Automated unit tests for BMI Calculator logic, multi-unit conversions, and validation."""

import os
import sys
import unittest

# Add root folder to sys.path so tests can import modules directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from bmi_calculator import (
    CATEGORY_NORMAL,
    CATEGORY_OBESE,
    CATEGORY_OVERWEIGHT,
    CATEGORY_UNDERWEIGHT,
    HEALTH_DISCLAIMER,
    UNIT_CM,
    UNIT_FT_IN,
    UNIT_IN,
    ValidationError,
    calculate_bmi,
    classify_bmi,
    convert_cm_to_all,
    convert_kg_to_lb,
    convert_to_cm,
    convert_weight_to_kg,
    format_height_for_display,
    get_category_color,
    get_health_advice,
    get_healthy_weight_range,
    validate_inputs,
)


class TestBMICalculator(unittest.TestCase):
    """Test suite for mathematical calculation, multi-unit conversions, and categorization routines."""

    def test_normal_bmi_calculation(self):
        """Test calculation of standard normal BMI value."""
        # Weight 65 kg, Height 168 cm -> BMI = 65 / (1.68)^2 = 23.03
        bmi, category = calculate_bmi(65, 168, is_cm=True)
        self.assertEqual(bmi, 23.03)
        self.assertEqual(category, CATEGORY_NORMAL)

    def test_underweight_classification(self):
        """Test BMI value strictly below 18.5 classifies as Underweight."""
        # Weight 45 kg, Height 170 cm -> BMI = 45 / (1.70)^2 = 15.57
        bmi, category = calculate_bmi(45, 170)
        self.assertEqual(category, CATEGORY_UNDERWEIGHT)
        self.assertTrue(bmi < 18.5)
        self.assertEqual(classify_bmi(18.4), CATEGORY_UNDERWEIGHT)

    def test_normal_classification(self):
        """Test BMI value between 18.5 and 24.9 classifies as Normal."""
        self.assertEqual(classify_bmi(18.5), CATEGORY_NORMAL)
        self.assertEqual(classify_bmi(22.0), CATEGORY_NORMAL)
        self.assertEqual(classify_bmi(24.9), CATEGORY_NORMAL)

    def test_overweight_classification(self):
        """Test BMI value between 25.0 and 29.9 classifies as Overweight."""
        # Weight 78 kg, Height 170 cm -> BMI = 78 / 2.89 = 26.99
        bmi, category = calculate_bmi(78, 170)
        self.assertEqual(category, CATEGORY_OVERWEIGHT)
        self.assertEqual(classify_bmi(25.0), CATEGORY_OVERWEIGHT)
        self.assertEqual(classify_bmi(27.5), CATEGORY_OVERWEIGHT)
        self.assertEqual(classify_bmi(29.9), CATEGORY_OVERWEIGHT)

    def test_obese_classification(self):
        """Test BMI value of 30.0 or higher classifies as Obese."""
        # Weight 95 kg, Height 165 cm -> BMI = 95 / 2.7225 = 34.89
        bmi, category = calculate_bmi(95, 165)
        self.assertEqual(category, CATEGORY_OBESE)
        self.assertEqual(classify_bmi(30.0), CATEGORY_OBESE)
        self.assertEqual(classify_bmi(35.5), CATEGORY_OBESE)

    def test_decimal_weight_and_height(self):
        """Test calculation with decimal values for both weight and height."""
        # Weight 72.5 kg, Height 175.5 cm -> Height = 1.755 m -> BMI = 72.5 / (1.755)^2 = 23.54
        bmi, category = calculate_bmi(72.5, 175.5)
        self.assertEqual(bmi, 23.54)
        self.assertEqual(category, CATEGORY_NORMAL)

    def test_zero_weight_raises_error(self):
        """Test that zero weight raises ValueError in calculate_bmi."""
        with self.assertRaises(ValueError):
            calculate_bmi(0, 170)

    def test_negative_weight_raises_error(self):
        """Test that negative weight raises ValueError in calculate_bmi."""
        with self.assertRaises(ValueError):
            calculate_bmi(-65, 170)

    def test_zero_height_raises_error(self):
        """Test that zero height raises ValueError in calculate_bmi."""
        with self.assertRaises(ValueError):
            calculate_bmi(65, 0)

    def test_negative_height_raises_error(self):
        """Test that negative height raises ValueError in calculate_bmi."""
        with self.assertRaises(ValueError):
            calculate_bmi(65, -170)

    # =========================================================================
    # MULTI-UNIT HEIGHT CONVERSION AND BMI EQUIVALENCE TESTS (REQUIREMENT 1 & 8)
    # =========================================================================

    def test_168_cm_conversion_and_bmi(self):
        """Verify 168 cm converts properly and produces 23.03 BMI for 65 kg."""
        cm_val = convert_to_cm("168", unit=UNIT_CM)
        self.assertEqual(cm_val, 168.0)
        bmi, cat = calculate_bmi(65.0, cm_val)
        self.assertEqual(bmi, 23.03)
        self.assertEqual(cat, CATEGORY_NORMAL)

    def test_66_14_inches_conversion_and_bmi(self):
        """Verify 66.14 inches converts to ~168 cm and produces 23.03 BMI for 65 kg."""
        cm_val = convert_to_cm("66.14", unit=UNIT_IN)
        # 66.14 * 2.54 = 167.9956 cm -> 168.0 cm
        self.assertEqual(cm_val, 168.0)
        bmi, cat = calculate_bmi(65.0, cm_val)
        self.assertEqual(bmi, 23.03)
        self.assertEqual(cat, CATEGORY_NORMAL)

    def test_5_feet_6_inches_conversion_and_bmi(self):
        """Verify 5 feet 6 inches converts to 167.64 cm and produces ~23.13 BMI for 65 kg."""
        cm_val = convert_to_cm("5", unit=UNIT_FT_IN, inches_val="6")
        # (5 * 12 + 6) * 2.54 = 66 * 2.54 = 167.64 cm
        self.assertEqual(cm_val, 167.64)
        bmi, cat = calculate_bmi(65.0, cm_val)
        self.assertEqual(bmi, 23.13)
        self.assertEqual(cat, CATEGORY_NORMAL)

    def test_three_measurements_produce_approx_identical_bmi(self):
        """Verify 168 cm, 66.14 in, and 5 ft 6 in produce approximately identical BMI for 65 kg."""
        weight = 65.0
        cm_val = convert_to_cm("168", unit=UNIT_CM)
        in_val = convert_to_cm("66.14", unit=UNIT_IN)
        ft_in_val = convert_to_cm("5", unit=UNIT_FT_IN, inches_val="6")

        bmi_cm, cat_cm = calculate_bmi(weight, cm_val)
        bmi_in, cat_in = calculate_bmi(weight, in_val)
        bmi_ft_in, cat_ft_in = calculate_bmi(weight, ft_in_val)

        # All three must classify as Normal
        self.assertEqual(cat_cm, CATEGORY_NORMAL)
        self.assertEqual(cat_in, CATEGORY_NORMAL)
        self.assertEqual(cat_ft_in, CATEGORY_NORMAL)

        # Differences between results must be minimal (<= 0.15 BMI points)
        self.assertAlmostEqual(bmi_cm, bmi_in, places=2)
        self.assertLess(abs(bmi_cm - bmi_ft_in), 0.15)
        self.assertLess(abs(bmi_in - bmi_ft_in), 0.15)

    def test_invalid_units(self):
        """Verify unsupported unit specifiers raise ValidationError."""
        with self.assertRaises(ValidationError):
            convert_to_cm("168", unit="meters")
        with self.assertRaises(ValidationError):
            convert_to_cm("168", unit="cubits")
        with self.assertRaises(ValidationError):
            convert_to_cm("168", unit="")
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "65", "168", unit="unsupported_unit")

    def test_invalid_feet_and_inches(self):
        """Verify feet and inches validation boundaries."""
        # Negative feet
        with self.assertRaises(ValidationError):
            convert_to_cm("-5", unit=UNIT_FT_IN, inches_val="6")

        # Non-integer feet
        with self.assertRaises(ValidationError):
            convert_to_cm("5.5", unit=UNIT_FT_IN, inches_val="6")

        # Non-numeric feet
        with self.assertRaises(ValidationError):
            convert_to_cm("five", unit=UNIT_FT_IN, inches_val="6")

        # Negative inches
        with self.assertRaises(ValidationError):
            convert_to_cm("5", unit=UNIT_FT_IN, inches_val="-2")

        # Inches >= 12
        with self.assertRaises(ValidationError):
            convert_to_cm("5", unit=UNIT_FT_IN, inches_val="12")
        with self.assertRaises(ValidationError):
            convert_to_cm("5", unit=UNIT_FT_IN, inches_val="14.5")

        # Non-numeric inches
        with self.assertRaises(ValidationError):
            convert_to_cm("5", unit=UNIT_FT_IN, inches_val="six")

        # Zero feet and zero inches
        with self.assertRaises(ValidationError):
            convert_to_cm("0", unit=UNIT_FT_IN, inches_val="0")

    def test_validate_inputs_all_units(self):
        """Verify validate_inputs works across all 3 unit modes."""
        u1, w1, h1 = validate_inputs("Alice", "65", "168", unit=UNIT_CM)
        self.assertEqual(h1, 168.0)

        u2, w2, h2 = validate_inputs("Alice", "65", "66.14", unit=UNIT_IN)
        self.assertEqual(h2, 168.0)

        u3, w3, h3 = validate_inputs("Alice", "65", "5", unit=UNIT_FT_IN, inches_val="6")
        self.assertEqual(h3, 167.6)

    def test_validate_inputs_empty_username(self):
        """Test that empty or blank username raises ValidationError."""
        with self.assertRaises(ValidationError):
            validate_inputs("", "65", "170")
        with self.assertRaises(ValidationError):
            validate_inputs("   ", "65", "170")

    def test_validate_inputs_non_numeric_weight(self):
        """Test that non-numeric weight string raises ValidationError."""
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "abc", "170")
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "65kg", "170")

    def test_validate_inputs_non_numeric_height(self):
        """Test that non-numeric height string raises ValidationError."""
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "65", "xyz")
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "65", "170cm")

    def test_validate_inputs_unrealistic_bounds(self):
        """Test that extreme or unrealistic values raise ValidationError."""
        # Weight too low (< 10 kg) or too high (> 500 kg)
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "2", "170")
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "600", "170")

        # Height too low (< 40 cm) or too high (> 300 cm)
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "60", "20")
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "60", "350")
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "60", "1", unit=UNIT_FT_IN, inches_val="0")  # ~30.48 cm < 40 cm

    def test_healthy_weight_range(self):
        """Test ideal healthy weight range calculation."""
        # For 170 cm (1.7 m): min = 18.5 * 2.89 = 53.5 kg, max = 24.9 * 2.89 = 72.0 kg
        min_w, max_w = get_healthy_weight_range(170)
        self.assertEqual(min_w, 53.5)
        self.assertEqual(max_w, 72.0)

    def test_format_height_for_display(self):
        """Test height formatting helper for table and UI views."""
        self.assertEqual(format_height_for_display(168.0, unit=UNIT_CM), "168.0 cm")
        self.assertEqual(format_height_for_display(168.0, unit=UNIT_IN), "66.1 in")
        self.assertEqual(format_height_for_display(167.64, unit=UNIT_FT_IN), "5 ft 6.0 in")

    def test_convert_cm_to_all(self):
        """Test conversion preview dictionary generator."""
        res = convert_cm_to_all(168.0)
        self.assertEqual(res["cm"], 168.0)
        self.assertEqual(res["feet"], 5)
        self.assertAlmostEqual(res["inches"], 6.1, places=1)
        self.assertIn("168.0 cm", res["preview_text"])
        self.assertIn("5 ft", res["preview_text"])

    def test_health_disclaimer_content(self):
        """Verify the official health disclaimer string exists and contains screening advisory."""
        self.assertIn("BMI is a general screening measure", HEALTH_DISCLAIMER)
        self.assertIn("not a medical diagnosis", HEALTH_DISCLAIMER)
        self.assertIn("healthcare professional", HEALTH_DISCLAIMER)

    def test_weight_unit_conversions(self):
        """Verify weight conversions between kilograms and pounds."""
        # 150 lb to kg: 150 / 2.20462 = 68.0388 kg
        kg_val = convert_weight_to_kg(150.0, "lb")
        self.assertAlmostEqual(kg_val, 68.04, places=1)

        # 68.0388 kg to lb: ~150.0 lb
        lb_val = convert_kg_to_lb(68.0388)
        self.assertAlmostEqual(lb_val, 150.0, places=1)

        # kg to kg should return original
        self.assertEqual(convert_weight_to_kg(75.5, "kg"), 75.5)

    def test_validate_inputs_weight_unit_lb(self):
        """Verify input validation supports pounds properly."""
        user, wt_kg, ht_cm = validate_inputs("Alice", "150", "168", unit=UNIT_CM, weight_unit="lb")
        self.assertEqual(user, "Alice")
        self.assertAlmostEqual(wt_kg, 68.0, places=0)
        self.assertEqual(ht_cm, 168.0)

        # Test extreme pounds bounds
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "10", "168", weight_unit="lb")  # 10 lb is ~4.5 kg (< 10 kg)
        with self.assertRaises(ValidationError):
            validate_inputs("Alice", "1500", "168", weight_unit="lb")  # 1500 lb is > 500 kg

    def test_healthy_weight_range_lb(self):
        """Verify healthy weight range helper supports pounds mode."""
        min_kg, max_kg = get_healthy_weight_range(170, weight_unit="kg")
        min_lb, max_lb = get_healthy_weight_range(170, weight_unit="lb")
        self.assertAlmostEqual(min_lb, convert_kg_to_lb(min_kg), places=1)
        self.assertAlmostEqual(max_lb, convert_kg_to_lb(max_kg), places=1)


if __name__ == "__main__":
    unittest.main()
