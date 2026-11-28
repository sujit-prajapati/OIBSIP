"""Automated unit tests asserting WCAG AA contrast compliance for all theme color pairs."""

import os
import sys
import unittest

# Add root folder to sys.path so tests can import modules directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ui import theme


def srgb_to_linear(channel: float) -> float:
    """Convert an 8-bit sRGB channel (0-255) to linear luminance value."""
    c = channel / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_code: str) -> float:
    """Calculate the relative luminance of a color from its hex representation."""
    cleaned = hex_code.lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    r = int(cleaned[0:2], 16)
    g = int(cleaned[2:4], 16)
    b = int(cleaned[4:6], 16)
    return 0.2126 * srgb_to_linear(r) + 0.7152 * srgb_to_linear(g) + 0.0722 * srgb_to_linear(b)


def calculate_contrast_ratio(hex1: str, hex2: str) -> float:
    """Compute the WCAG contrast ratio between two hex color strings."""
    l1 = relative_luminance(hex1)
    l2 = relative_luminance(hex2)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


class TestThemeContrast(unittest.TestCase):
    """Test suite ensuring all theme text and background pairings pass WCAG AA standards."""

    def test_primary_text_contrast_on_all_surfaces(self):
        """Primary text (TEXT_WHITE) must achieve >= 7:1 (AAA) or at least >= 4.5:1 (AA)."""
        surfaces = [
            ("BG_MAIN", theme.BG_MAIN),
            ("BG_SIDEBAR", theme.BG_SIDEBAR),
            ("BG_CARD", theme.BG_CARD),
            ("BG_CARD_LIGHT", theme.BG_CARD_LIGHT),
            ("BG_INPUT", theme.BG_INPUT),
        ]
        for name, bg in surfaces:
            ratio = calculate_contrast_ratio(theme.TEXT_WHITE, bg)
            self.assertGreaterEqual(
                ratio,
                4.5,
                f"TEXT_WHITE on {name} ({bg}) has contrast {ratio:.2f}:1, expected >= 4.5:1"
            )

    def test_secondary_and_subtle_text_contrast(self):
        """Muted / subtle text (TEXT_MUTED, TEXT_SUBTLE) must achieve >= 4.5:1 (AA) (D8)."""
        surfaces = [
            ("BG_MAIN", theme.BG_MAIN),
            ("BG_CARD", theme.BG_CARD),
            ("BG_CARD_LIGHT", theme.BG_CARD_LIGHT),
        ]
        for name, bg in surfaces:
            ratio_muted = calculate_contrast_ratio(theme.TEXT_MUTED, bg)
            self.assertGreaterEqual(
                ratio_muted,
                4.5,
                f"TEXT_MUTED on {name} ({bg}) has contrast {ratio_muted:.2f}:1, expected >= 4.5:1"
            )

            ratio_subtle = calculate_contrast_ratio(theme.TEXT_SUBTLE, bg)
            self.assertGreaterEqual(
                ratio_subtle,
                4.5,
                f"TEXT_SUBTLE on {name} ({bg}) has contrast {ratio_subtle:.2f}:1, expected >= 4.5:1"
            )

    def test_primary_button_fill_contrast(self):
        """Primary button (TEAL_PRIMARY) with white text must achieve >= 4.5:1 (D8)."""
        ratio = calculate_contrast_ratio("#FFFFFF", theme.TEAL_PRIMARY)
        self.assertGreaterEqual(
            ratio,
            4.5,
            f"White text on TEAL_PRIMARY ({theme.TEAL_PRIMARY}) has contrast {ratio:.2f}:1, expected >= 4.5:1"
        )

        ratio_white_token = calculate_contrast_ratio(theme.TEXT_WHITE, theme.TEAL_PRIMARY)
        self.assertGreaterEqual(
            ratio_white_token,
            4.5,
            f"TEXT_WHITE on TEAL_PRIMARY has contrast {ratio_white_token:.2f}:1, expected >= 4.5:1"
        )


if __name__ == "__main__":
    unittest.main()
