"""
Registration_App/ui/font_util.py
==================================
Font utilities for proper Khmer text rendering.
Provides fonts with Khmer fallback support.
"""

from PyQt6.QtGui import QFont, QFontDatabase


KHMER_FONT_FAMILIES = [
    "Khmer UI",
    "Noto Sans Khmer",
    "Khmer OS Siemreap",
    "Khmer OS Battambang",
    "Khmer OS",
    "Khmer MUOL",
]

KHMER_QSS_FONT_STACK = (
    "'Khmer UI', 'Noto Sans Khmer', 'Khmer OS Siemreap', "
    "'Khmer OS Battambang', 'Khmer OS', 'Segoe UI', Arial, sans-serif"
)


def get_khmer_font(size=10, bold=False):
    """
    Returns a QFont optimized for Khmer text.
    Tries Khmer OS first, then Khmer UI, then falls back to Noto Sans Khmer.
    
    Args:
        size (int): Font size
        bold (bool): Whether to use bold weight
        
    Returns:
        QFont: A font with Khmer support
    """
    # Try to find first available Khmer font
    available_fonts = QFontDatabase.families()
    selected_font = None
    
    for font_name in KHMER_FONT_FAMILIES:
        if font_name in available_fonts:
            selected_font = font_name
            break
    
    # Fallback to first Khmer font in system, or use generic
    if not selected_font:
        selected_font = KHMER_FONT_FAMILIES[0]
    
    font = QFont(selected_font, size)
    font.setFamilies([selected_font, *KHMER_FONT_FAMILIES, "Segoe UI", "Arial"])
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    if bold:
        font.setBold(True)
    
    return font


def get_english_font(size=10, bold=False):
    """
    Returns a QFont for English text.
    Uses Segoe UI as default with Arial fallback.
    
    Args:
        size (int): Font size
        bold (bool): Whether to use bold weight
        
    Returns:
        QFont: A font for English text
    """
    font = QFont("Segoe UI", size)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    if bold:
        font.setBold(True)
    return font


def get_mixed_font(size=10, bold=False):
    """
    Returns a QFont that supports both English and Khmer.
    Useful for labels that might contain both scripts.
    
    Args:
        size (int): Font size
        bold (bool): Whether to use bold weight
        
    Returns:
        QFont: A font supporting both scripts
    """
    font = QFont()
    font.setPointSize(size)
    
    # Set font families with Khmer as fallback
    families = ["Segoe UI", *KHMER_FONT_FAMILIES, "Arial"]
    font.setFamilies(families)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    
    if bold:
        font.setBold(True)
    
    return font
