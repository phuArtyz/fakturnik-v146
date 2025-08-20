#!/usr/bin/env python3
"""
Image Converter Service - Konwersja formatów obrazów dla lepszej kompatybilności
v1.46.10 - HEIC → JPG converter for better browser compatibility
"""

import os
import logging
from typing import Optional, Tuple
from PIL import Image

logger = logging.getLogger(__name__)


def convert_heic_to_jpg(heic_path: str, quality: int = 90) -> Tuple[bool, str, str]:
    """
    Konwertuje pliki HEIC/HEIF do JPG dla lepszej kompatybilności przeglądarek
    
    Args:
        heic_path: Ścieżka do pliku HEIC
        quality: Jakość JPG (1-100, domyślnie 90)
        
    Returns:
        Tuple[success, new_path, error_message]
    """
    try:
        # Check if file exists
        if not os.path.exists(heic_path):
            return False, heic_path, f"File not found: {heic_path}"
        
        # Check if it's actually HEIC/HEIF
        extension = os.path.splitext(heic_path)[1].lower()
        if extension not in ['.heic', '.heif']:
            logger.info(f"📄 File {heic_path} is not HEIC/HEIF, skipping conversion")
            return True, heic_path, "Not a HEIC file"
        
        # Try to register HEIF opener
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
            logger.info("📸 HEIF opener registered successfully")
        except ImportError:
            logger.error("❌ pillow-heif not installed. Install with: pip install pillow-heif")
            return False, heic_path, "pillow-heif not available"
        
        # Generate JPG filename
        base_name = os.path.splitext(heic_path)[0]
        jpg_path = f"{base_name}_converted.jpg"
        
        logger.info(f"🔄 Converting HEIC to JPG: {heic_path} → {jpg_path}")
        
        # Open and convert image
        with Image.open(heic_path) as image:
            # Convert to RGB if necessary (HEIC might be in different color space)
            if image.mode not in ['RGB', 'L']:  # L for grayscale
                logger.info(f"🎨 Converting from {image.mode} to RGB")
                image = image.convert('RGB')
            
            # Save as JPG with optimization
            image.save(
                jpg_path, 
                'JPEG', 
                quality=quality, 
                optimize=True,
                progressive=True  # For better web loading
            )
        
        # Verify the converted file exists and has reasonable size
        if os.path.exists(jpg_path):
            original_size = os.path.getsize(heic_path)
            converted_size = os.path.getsize(jpg_path)
            
            logger.info(f"✅ HEIC conversion successful:")
            logger.info(f"   📁 Original: {original_size:,} bytes ({heic_path})")
            logger.info(f"   📁 Converted: {converted_size:,} bytes ({jpg_path})")
            logger.info(f"   📊 Compression ratio: {converted_size/original_size:.1%}")
            
            return True, jpg_path, "Conversion successful"
        else:
            return False, heic_path, "Converted file not found after save"
            
    except Exception as e:
        error_msg = f"HEIC conversion failed: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return False, heic_path, error_msg


def should_convert_to_jpg(file_path: str) -> bool:
    """
    Sprawdza czy plik powinien być konwertowany do JPG dla lepszej kompatybilności
    
    Args:
        file_path: Ścieżka do pliku
        
    Returns:
        True jeśli plik powinien być konwertowany
    """
    if not file_path:
        return False
    
    extension = os.path.splitext(file_path)[1].lower()
    
    # Lista formatów które powinny być konwertowane do JPG dla lepszej kompatybilności
    formats_to_convert = ['.heic', '.heif']
    
    return extension in formats_to_convert


def get_web_compatible_path(file_path: str, convert_if_needed: bool = True) -> Tuple[bool, str, str]:
    """
    Zwraca ścieżkę do pliku kompatybilnego z przeglądarkami
    Automatycznie konwertuje HEIC → JPG jeśli potrzeba
    
    Args:
        file_path: Ścieżka do oryginalnego pliku
        convert_if_needed: Czy konwertować automatycznie jeśli potrzeba
        
    Returns:
        Tuple[success, web_compatible_path, message]
    """
    try:
        if not should_convert_to_jpg(file_path):
            # File is already web-compatible
            return True, file_path, "Already web-compatible"
        
        if not convert_if_needed:
            # Don't convert, just return original
            return True, file_path, "Conversion skipped"
        
        # Convert to JPG
        success, converted_path, message = convert_heic_to_jpg(file_path)
        
        if success and converted_path != file_path:
            logger.info(f"🌐 Web-compatible version created: {converted_path}")
            return True, converted_path, f"Converted: {message}"
        else:
            return False, file_path, f"Conversion failed: {message}"
            
    except Exception as e:
        logger.error(f"❌ Error getting web-compatible path: {e}")
        return False, file_path, str(e)


# Test function for development
def test_heic_conversion():
    """Test function for HEIC conversion"""
    test_files = [
        "test.heic",
        "test.heif", 
        "test.jpg",
        "test.pdf"
    ]
    
    for test_file in test_files:
        print(f"\n🧪 Testing: {test_file}")
        print(f"   Should convert: {should_convert_to_jpg(test_file)}")
        
        if test_file.endswith(('.heic', '.heif')):
            # Only test actual conversion if we have a real file
            if os.path.exists(test_file):
                success, path, message = convert_heic_to_jpg(test_file)
                print(f"   Conversion result: {success}")
                print(f"   Path: {path}")
                print(f"   Message: {message}")
            else:
                print(f"   File doesn't exist, skipping actual conversion")


if __name__ == "__main__":
    # Run tests if called directly
    test_heic_conversion()