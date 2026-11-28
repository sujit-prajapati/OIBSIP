"""BMI Calculator module for BMI Health Tracker.

Provides core mathematical calculations, multi-unit conversions (cm, in, ft+in, kg, lb),
validation routines, category classification, health risk evaluation,
and medical disclaimer standards.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple


class ValidationError(ValueError):
    """Custom exception raised when user inputs fail business validation rules."""
    pass


# Supported Measurement Units for Height
UNIT_CM = "cm"
UNIT_IN = "in"
UNIT_FT_IN = "ft+in"
VALID_UNITS = (UNIT_CM, UNIT_IN, UNIT_FT_IN)

# Supported Measurement Units for Weight
UNIT_KG = "kg"
UNIT_LB = "lb"
VALID_WEIGHT_UNITS = (UNIT_KG, UNIT_LB)

# Official Health Disclaimer
HEALTH_DISCLAIMER = (
    "BMI is a general screening measure and is not a medical diagnosis. "
    "It may not be appropriate for every individual. "
    "Consult a qualified healthcare professional for personalized advice."
)

# Category definitions according to WHO standards
CATEGORY_UNDERWEIGHT = "Underweight"
CATEGORY_NORMAL = "Normal"
CATEGORY_OVERWEIGHT = "Overweight"
CATEGORY_OBESE = "Obese"

# Color scheme for visual presentation (Dark theme friendly hex colors)
CATEGORY_COLORS: Dict[str, str] = {
    CATEGORY_UNDERWEIGHT: "#38BDF8",  # Vibrant Blue / Sky
    CATEGORY_NORMAL: "#10B981",       # Emerald Green
    CATEGORY_OVERWEIGHT: "#F59E0B",   # Warm Amber / Orange
    CATEGORY_OBESE: "#EF4444",        # Crimson Red
}

CATEGORY_DESCRIPTIONS: Dict[str, str] = {
    CATEGORY_UNDERWEIGHT: "BMI less than 18.5 — Body mass is lower than typical optimal health ranges.",
    CATEGORY_NORMAL: "BMI between 18.5 and 24.9 — Optimal body weight associated with lowest health risks.",
    CATEGORY_OVERWEIGHT: "BMI between 25.0 and 29.9 — Moderate excess weight; lifestyle adjustments advised.",
    CATEGORY_OBESE: "BMI 30.0 or higher — Elevated body mass; consultation with healthcare provider recommended.",
}

HEALTH_ADVICE: Dict[str, str] = {
    CATEGORY_UNDERWEIGHT: (
        "Focus on nutrient-dense meals with adequate healthy fats, proteins, and complex carbohydrates. "
        "Consider strength training to build lean muscle mass. Consult a nutritionist if needed."
    ),
    CATEGORY_NORMAL: (
        "Great job! You are within the healthy BMI range. Maintain your balanced diet, "
        "stay physically active with regular exercise, and continue monitoring your health."
    ),
    CATEGORY_OVERWEIGHT: (
        "Consider incorporating more fiber-rich whole foods, reducing refined sugars, "
        "and engaging in 150+ minutes of moderate aerobic physical activity each week."
    ),
    CATEGORY_OBESE: (
        "Prioritize progressive lifestyle habits: portion awareness, consistent daily movement, "
        "and adequate sleep. We recommend discussing a personalized wellness plan with a medical professional."
    ),
}

# Physical realism limits (in metric kg and cm)
MIN_WEIGHT_KG = 10.0
MAX_WEIGHT_KG = 500.0
MIN_HEIGHT_CM = 40.0
MAX_HEIGHT_CM = 300.0

CM_PER_INCH = 2.54
INCHES_PER_FOOT = 12.0
KG_PER_LB = 0.45359237
LB_PER_KG = 2.20462262185


def convert_weight_to_kg(weight_val: Any, unit: str = UNIT_KG) -> float:
    """Convert weight from supported unit (kg, lb) to kilograms.

    Args:
        weight_val: Numeric or string representation of weight.
        unit: 'kg' or 'lb'.

    Returns:
        Weight in kilograms (float rounded to 2 decimal places).

    Raises:
        ValidationError: If weight is non-numeric, <= 0, or unit is invalid.
    """
    clean_unit = str(unit).strip().lower()
    if clean_unit not in VALID_WEIGHT_UNITS:
        raise ValidationError(
            f"Invalid weight unit '{unit}'. Supported units: 'kg', 'lb'."
        )

    if weight_val is None or (isinstance(weight_val, str) and not str(weight_val).strip()):
        raise ValidationError("Weight field is required.")

    try:
        val = float(weight_val)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid weight '{weight_val}'. Must be a valid number.")

    if val <= 0:
        raise ValidationError("Weight must be greater than zero.")

    if clean_unit == UNIT_LB:
        kg_val = val * KG_PER_LB
        return round(kg_val, 2)

    return round(val, 2)


def convert_kg_to_lb(weight_kg: float) -> float:
    """Convert kilograms to pounds (lbs) rounded to 1 decimal place."""
    if weight_kg <= 0:
        return 0.0
    return round(weight_kg * LB_PER_KG, 1)


def convert_to_cm(height_val: Any, unit: str = UNIT_CM, inches_val: Any = None) -> float:
    """Convert height from any supported unit to centimeters.

    Args:
        height_val: Height value in specified unit (or feet if unit is 'ft+in').
        unit: 'cm', 'in', or 'ft+in'.
        inches_val: Inches value when unit is 'ft+in'.

    Returns:
        Height in centimeters (float rounded to 2 decimal places).

    Raises:
        ValidationError: If units or values are invalid.
    """
    clean_unit = str(unit).strip().lower()
    if clean_unit not in VALID_UNITS:
        raise ValidationError(
            f"Invalid height unit '{unit}'. Supported units: 'cm', 'in', 'ft+in'."
        )

    if clean_unit == UNIT_CM:
        try:
            val = float(height_val)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid height in cm: '{height_val}'. Must be a valid number.")
        if val <= 0:
            raise ValidationError("Height must be greater than zero.")
        # Auto-convert meters to cm if user passed height < 3.0 (e.g. 1.68)
        if val < 3.0:
            val = val * 100.0
        return round(val, 2)

    elif clean_unit == UNIT_IN:
        try:
            val = float(height_val)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid height in inches: '{height_val}'. Must be a valid number.")
        if val <= 0:
            raise ValidationError("Height must be greater than zero.")
        cm = val * CM_PER_INCH
        return round(cm, 2)

    elif clean_unit == UNIT_FT_IN:
        # Validate feet
        if height_val is None or (isinstance(height_val, str) and not str(height_val).strip()):
            raise ValidationError("Feet value is required.")

        try:
            ft_float = float(height_val)
            if not ft_float.is_integer() or ft_float < 0:
                raise ValidationError("Feet must be a valid non-negative whole number (e.g., 5).")
            feet = int(ft_float)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid feet value '{height_val}'. Must be a whole number.")

        # Validate inches
        if inches_val is None or (isinstance(inches_val, str) and not str(inches_val).strip()):
            inches = 0.0
        else:
            try:
                inches = float(inches_val)
            except (ValueError, TypeError):
                raise ValidationError(f"Invalid inches value '{inches_val}'. Must be a valid number.")

        if inches < 0 or inches >= 12.0:
            raise ValidationError("Inches must be between 0 and less than 12 (0 <= inches < 12).")

        total_inches = (feet * INCHES_PER_FOOT) + inches
        if total_inches <= 0:
            raise ValidationError("Height in feet and inches must be greater than zero.")

        cm = total_inches * CM_PER_INCH
        return round(cm, 2)

    raise ValidationError(f"Unsupported height unit '{unit}'.")


def convert_cm_to_all(height_cm: float) -> Dict[str, Any]:
    """Calculate and return representation of a centimeter height across all units.

    Returns:
        dict with keys 'cm', 'in', 'feet', 'inches', 'total_inches', 'preview_text'.
    """
    if height_cm <= 0:
        return {
            "cm": 0.0,
            "in": 0.0,
            "feet": 0,
            "inches": 0.0,
            "total_inches": 0.0,
            "preview_text": ""
        }

    total_inches = height_cm / CM_PER_INCH
    feet = int(total_inches // INCHES_PER_FOOT)
    inches = total_inches % INCHES_PER_FOOT
    height_m = height_cm / 100.0

    preview = (
        f"≈ {height_cm:.1f} cm ({height_m:.2f} m)  •  "
        f"{feet} ft {inches:.1f} in  •  {total_inches:.2f} in"
    )

    return {
        "cm": round(height_cm, 1),
        "in": round(total_inches, 2),
        "feet": feet,
        "inches": round(inches, 1),
        "total_inches": round(total_inches, 2),
        "preview_text": preview
    }


def format_height_for_display(height_cm: float, unit: str = UNIT_CM) -> str:
    """Format height value for table or label display in the specified unit."""
    clean_unit = str(unit).strip().lower()
    if clean_unit == UNIT_IN:
        inches = height_cm / CM_PER_INCH
        return f"{inches:.1f} in"
    elif clean_unit == UNIT_FT_IN:
        total_inches = height_cm / CM_PER_INCH
        feet = int(total_inches // INCHES_PER_FOOT)
        inches = total_inches % INCHES_PER_FOOT
        return f"{feet} ft {inches:.1f} in"
    else:
        return f"{height_cm:.1f} cm"


def validate_inputs(
    username: str,
    weight_val: Any,
    height_val: Any,
    unit: str = UNIT_CM,
    inches_val: Any = None,
    weight_unit: str = UNIT_KG
) -> Tuple[str, float, float]:
    """Validate username, weight (in kg or lb), and height across supported unit modes.

    Args:
        username: Name of user.
        weight_val: Weight value.
        height_val: Height value (cm, inches, or feet).
        unit: 'cm', 'in', or 'ft+in'.
        inches_val: Optional inches value when unit is 'ft+in'.
        weight_unit: 'kg' or 'lb'.

    Returns:
        Tuple of (clean_username, float weight_kg, float height_cm).

    Raises:
        ValidationError: If any value is missing, non-numeric, or outside realistic physical limits.
    """
    clean_username = str(username).strip() if username is not None else ""
    if not clean_username:
        raise ValidationError("Username cannot be empty. Please enter or select a user.")

    # 1. Weight validation and conversion to canonical kg
    weight_kg = convert_weight_to_kg(weight_val, unit=weight_unit)

    if weight_kg < MIN_WEIGHT_KG or weight_kg > MAX_WEIGHT_KG:
        raise ValidationError(
            f"Weight {weight_kg:g} kg is out of realistic range ({MIN_WEIGHT_KG:g} to {MAX_WEIGHT_KG:g} kg)."
        )

    # 2. Height validation and conversion to canonical cm
    if height_val is None or (isinstance(height_val, str) and not str(height_val).strip()):
        raise ValidationError("Height field is required.")

    height_cm = convert_to_cm(height_val, unit=unit, inches_val=inches_val)

    if height_cm < MIN_HEIGHT_CM or height_cm > MAX_HEIGHT_CM:
        raise ValidationError(
            f"Calculated height {height_cm:g} cm is out of realistic range "
            f"({MIN_HEIGHT_CM:g} cm to {MAX_HEIGHT_CM:g} cm)."
        )

    return clean_username, round(weight_kg, 2), round(height_cm, 1)


def classify_bmi(bmi: float) -> str:
    """Classify a BMI score into standard WHO categories.

    - Underweight: BMI < 18.5
    - Normal: 18.5 <= BMI < 25.0
    - Overweight: 25.0 <= BMI < 30.0
    - Obese: BMI >= 30.0
    """
    if bmi < 18.5:
        return CATEGORY_UNDERWEIGHT
    elif bmi < 25.0:
        return CATEGORY_NORMAL
    elif bmi < 30.0:
        return CATEGORY_OVERWEIGHT
    else:
        return CATEGORY_OBESE


def calculate_bmi(weight: float, height: float, is_cm: Optional[bool] = None) -> Tuple[float, str]:
    """Calculate Body Mass Index (BMI) and determine its category.

    Formula:
        BMI = Weight (kg) / (Height (m))²

    Args:
        weight: Weight in kilograms (must be positive).
        height: Height in cm (or meters if height < 3.0 or is_cm=False).
        is_cm: Explicit flag indicating whether height is in cm. If None, auto-detected.

    Returns:
        Tuple of (bmi_rounded_2_decimals, category_name).

    Raises:
        ValueError: If weight or height are non-positive.
    """
    if weight <= 0 or height <= 0:
        raise ValueError("Weight and height must be positive.")

    # Determine height in meters
    if is_cm is True:
        height_m = height / 100.0
    elif is_cm is False:
        height_m = height
    else:
        height_m = height / 100.0 if height >= 3.0 else height

    if height_m <= 0:
        raise ValueError("Height must be positive.")

    bmi = weight / (height_m ** 2)
    bmi_rounded = round(bmi, 2)
    category = classify_bmi(bmi_rounded)

    return bmi_rounded, category


def get_category_color(category: str) -> str:
    """Return the associated color hex for a given BMI category."""
    return CATEGORY_COLORS.get(category, "#10B981")


def get_category_description(category: str) -> str:
    """Return an informative description for the given category."""
    return CATEGORY_DESCRIPTIONS.get(category, "")


def get_health_advice(category: str) -> str:
    """Return actionable lifestyle advice for the given category."""
    return HEALTH_ADVICE.get(category, "")


def get_healthy_weight_range(height_cm: float, weight_unit: str = UNIT_KG) -> Tuple[float, float]:
    """Calculate the ideal healthy weight range (BMI 18.5 to 24.9) for a given height in cm.

    Args:
        height_cm: Height in centimeters.
        weight_unit: 'kg' (default) or 'lb'.

    Returns:
        Tuple of (min_healthy_weight, max_healthy_weight).
    """
    if height_cm <= 0:
        return 0.0, 0.0
    height_m = height_cm / 100.0
    h_squared = height_m ** 2
    min_weight_kg = round(18.5 * h_squared, 1)
    max_weight_kg = round(24.9 * h_squared, 1)

    if weight_unit == UNIT_LB:
        return convert_kg_to_lb(min_weight_kg), convert_kg_to_lb(max_weight_kg)

    return min_weight_kg, max_weight_kg
