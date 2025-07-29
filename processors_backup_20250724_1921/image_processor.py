"""
Image preprocessing module for invoice analysis system.
Handles JPG, PNG, HEIC formats with enhancement for better OCR.
"""

import os
import logging
import tempfile
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageOps, ExifTags
from typing import Tuple, Optional
import io

# Configure logging
logger = logging.getLogger(__name__)

# Try to import HEIC support
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC_SUPPORT = True
    logger.info("✅ HEIC support enabled")
except ImportError:
    HEIC_SUPPORT = False
    logger.warning("⚠️ HEIC support not available - install pillow-heif")

class ImageProcessor:
    """Handles image preprocessing for better OCR results"""
    
    MAX_DIMENSION = 4096  # Max width/height dla Google AI
    JPEG_QUALITY = 95     # Zachowawcza kompresja
    
    def __init__(self):
        self.supported_formats = {'.jpg', '.jpeg', '.png'}
        if HEIC_SUPPORT:
            self.supported_formats.add('.heic')
    
    def is_supported(self, filename: str) -> bool:
        """Check if file format is supported"""
        ext = os.path.splitext(filename)[1].lower()
        return ext in self.supported_formats
    
    def process_image(self, file_path: str) -> str:
        """
        Main processing function - enhances image for OCR
        Returns: path to processed image
        """
        try:
            logger.info(f"🖼️ Processing image: {file_path}")
            
            # 1. Load image
            image = self._load_image(file_path)
            
            # 2. Auto-rotate based on EXIF
            image = self._auto_rotate_exif(image)
            
            # 3. Convert to OpenCV format for processing
            cv_image = self._pil_to_cv2(image)
            
            # 4. Detect and fix skew
            cv_image = self._deskew(cv_image)
            
            # 5. Enhance contrast and brightness
            cv_image = self._enhance_image(cv_image)
            
            # 6. Remove noise
            cv_image = self._denoise(cv_image)
            
            # 7. Convert back to PIL and optimize size
            final_image = self._cv2_to_pil(cv_image)
            final_image = self._optimize_for_api(final_image)
            
            # 8. Save processed image
            output_path = self._save_processed_image(final_image, file_path)
            
            logger.info(f"✅ Image processing complete: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"❌ Error processing image: {e}")
            # Zwróć oryginalny plik jeśli preprocessing się nie udał
            return file_path
    
    def _load_image(self, file_path: str) -> Image.Image:
        """Load image with HEIC support"""
        try:
            image = Image.open(file_path)
            # Convert to RGB if needed
            if image.mode not in ('RGB', 'L'):
                image = image.convert('RGB')
            return image
        except Exception as e:
            logger.error(f"Failed to load image: {e}")
            raise
    
    def _auto_rotate_exif(self, image: Image.Image) -> Image.Image:
        """Auto-rotate image based on EXIF orientation"""
        try:
            # Get EXIF data
            exif = image.getexif()
            if exif:
                for orientation in ExifTags.TAGS.keys():
                    if ExifTags.TAGS[orientation] == 'Orientation':
                        break
                
                orientation_value = exif.get(orientation)
                if orientation_value:
                    rotations = {
                        3: 180,
                        6: 270,
                        8: 90
                    }
                    if orientation_value in rotations:
                        image = image.rotate(rotations[orientation_value], expand=True)
                        logger.info(f"🔄 Rotated image {rotations[orientation_value]}°")
        except Exception as e:
            logger.warning(f"Could not read EXIF: {e}")
        
        return image
    
    def _pil_to_cv2(self, pil_image: Image.Image) -> np.ndarray:
        """Convert PIL Image to OpenCV format"""
        open_cv_image = np.array(pil_image)
        # Convert RGB to BGR if color image
        if len(open_cv_image.shape) == 3:
            open_cv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2BGR)
        return open_cv_image
    
    def _cv2_to_pil(self, cv_image: np.ndarray) -> Image.Image:
        """Convert OpenCV image to PIL format"""
        if len(cv_image.shape) == 3:
            # Convert BGR to RGB
            cv_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
        return Image.fromarray(cv_image)
    
    def _deskew(self, image: np.ndarray) -> np.ndarray:
        """Detect and correct skew in scanned documents"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image.copy()
            
            # Apply threshold
            thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
            
            # Find contours
            coords = np.column_stack(np.where(thresh > 0))
            
            if len(coords) > 100:  # Need enough points
                # Calculate rotation angle
                angle = cv2.minAreaRect(coords)[-1]
                
                # Adjust angle
                if angle < -45:
                    angle = -(90 + angle)
                else:
                    angle = -angle
                
                # Only correct if skew is significant
                if abs(angle) > 0.5 and abs(angle) < 10:
                    logger.info(f"📐 Deskewing by {angle:.2f}°")
                    (h, w) = image.shape[:2]
                    center = (w // 2, h // 2)
                    M = cv2.getRotationMatrix2D(center, angle, 1.0)
                    image = cv2.warpAffine(image, M, (w, h), 
                                         flags=cv2.INTER_CUBIC, 
                                         borderMode=cv2.BORDER_REPLICATE)
        except Exception as e:
            logger.warning(f"Deskew failed: {e}")
        
        return image
    
    def _enhance_image(self, image: np.ndarray) -> np.ndarray:
        """Enhance contrast and brightness for better OCR"""
        try:
            # Convert to grayscale for analysis
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            
            # Calculate histogram
            hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
            hist = hist.ravel() / hist.sum()
            
            # Check if image is too dark or too bright
            mean_brightness = np.mean(gray)
            
            if mean_brightness < 100:  # Too dark
                logger.info("🔆 Enhancing brightness - image too dark")
                # Increase brightness
                image = cv2.convertScaleAbs(image, alpha=1.2, beta=30)
            elif mean_brightness > 200:  # Too bright
                logger.info("🔅 Reducing brightness - image too bright")
                # Decrease brightness
                image = cv2.convertScaleAbs(image, alpha=0.9, beta=-10)
            
            # Apply CLAHE for local contrast enhancement
            if len(image.shape) == 3:
                # Convert to LAB color space
                lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                
                # Apply CLAHE to L channel
                clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
                l = clahe.apply(l)
                
                # Merge and convert back
                lab = cv2.merge([l, a, b])
                image = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            else:
                # Grayscale
                clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
                image = clahe.apply(image)
            
            logger.info("✨ Contrast enhanced")
            
        except Exception as e:
            logger.warning(f"Enhancement failed: {e}")
        
        return image
    
    def _denoise(self, image: np.ndarray) -> np.ndarray:
        """Remove noise from image"""
        try:
            # Use Non-local Means Denoising
            if len(image.shape) == 3:
                image = cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)
            else:
                image = cv2.fastNlMeansDenoising(image, None, 10, 7, 21)
            
            logger.info("🧹 Noise removed")
        except Exception as e:
            logger.warning(f"Denoising failed: {e}")
        
        return image
    
    def _optimize_for_api(self, image: Image.Image) -> Image.Image:
        """Optimize image size for Google Document AI"""
        # Check dimensions
        width, height = image.size
        
        if width > self.MAX_DIMENSION or height > self.MAX_DIMENSION:
            # Calculate new size maintaining aspect ratio
            ratio = min(self.MAX_DIMENSION / width, self.MAX_DIMENSION / height)
            new_size = (int(width * ratio), int(height * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
            logger.info(f"📏 Resized to {new_size}")
        
        # Ensure it's not too small
        min_dimension = 256
        if width < min_dimension or height < min_dimension:
            ratio = max(min_dimension / width, min_dimension / height)
            new_size = (int(width * ratio), int(height * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
            logger.info(f"📏 Upscaled to {new_size}")
        
        return image
    
    def _save_processed_image(self, image: Image.Image, original_path: str) -> str:
        """Save processed image to temp directory"""
        # Create temp filename
        base_name = os.path.basename(original_path)
        name, _ = os.path.splitext(base_name)
        
        # Always save as JPEG for consistency
        output_filename = f"{name}_processed.jpg"
        output_path = os.path.join(os.path.dirname(original_path), output_filename)
        
        # Save with high quality
        image.save(output_path, 'JPEG', quality=self.JPEG_QUALITY, optimize=True)
        
        # Check file size
        file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
        logger.info(f"💾 Saved processed image: {output_filename} ({file_size_mb:.2f}MB)")
        
        return output_path
    
    def estimate_quality(self, image_path: str) -> dict:
        """Estimate image quality for OCR"""
        try:
            image = cv2.imread(image_path)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Calculate metrics
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()  # Sharpness
            mean_brightness = np.mean(gray)
            
            quality = {
                'sharpness': 'good' if laplacian_var > 100 else 'poor',
                'brightness': 'good' if 50 < mean_brightness < 200 else 'poor',
                'overall': 'good' if laplacian_var > 100 and 50 < mean_brightness < 200 else 'poor'
            }
            
            if quality['overall'] == 'poor':
                logger.warning(f"⚠️ Low quality image detected - OCR may be affected")
            
            return quality
            
        except Exception as e:
            logger.error(f"Quality estimation failed: {e}")
            return {'overall': 'unknown'}


# Główna funkcja dla łatwego importu
def process_image_for_ocr(file_path: str) -> str:
    """
    Process image for optimal OCR results
    Returns: path to processed image
    """
    processor = ImageProcessor()
    return processor.process_image(file_path)
