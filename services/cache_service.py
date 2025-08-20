#!/usr/bin/env python3
"""
Cache Service - Extracted from DropzoneManager
Handles caching, temporary files, and cleanup operations
"""

import os
import time
import json
import logging
from typing import Dict, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class CacheService:
    """
    Dedicated service for caching and temporary file management
    Handles folder stats cache, temp file operations, and cleanup
    """
    
    def __init__(self, cache_file_path: str = "/tmp/dropzone_cache.json"):
        """
        Initialize cache service
        
        Args:
            cache_file_path: Path to cache file
        """
        self.cache_file = cache_file_path
        self.temp_dir = "/tmp"
        
    def load_cache(self) -> Dict:
        """
        Load cache data from file
        
        Returns:
            Cache dictionary, empty if file doesn't exist or error
        """
        try:
            if os.path.exists(self.cache_file):
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Error loading cache: {e}")
            
        return {}
    
    def save_cache(self, cache_data: Dict) -> bool:
        """
        Save cache data to file
        
        Args:
            cache_data: Dictionary to cache
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            logger.error(f"Error saving cache: {e}")
            return False
    
    def get_cached_stats(self, max_age_seconds: int = 120) -> Optional[Dict]:
        """
        Get cached folder statistics if fresh enough
        
        Args:
            max_age_seconds: Maximum age of cache in seconds
            
        Returns:
            Cached stats dict or None if too old/missing
        """
        cache = self.load_cache()
        last_update = cache.get('stats_updated', 0)
        
        if time.time() - last_update < max_age_seconds:
            return cache.get('folder_stats', {})
            
        return None
    
    def cache_folder_stats(self, stats: Dict) -> bool:
        """
        Cache folder statistics with timestamp
        
        Args:
            stats: Dictionary of folder statistics
            
        Returns:
            True if cached successfully, False otherwise
        """
        cache = self.load_cache()
        cache['folder_stats'] = stats
        cache['stats_updated'] = time.time()
        
        return self.save_cache(cache)
    
    def save_processing_data(self, file_id: str, ai_data: Dict, extracted_text: str, 
                           max_text_length: int = 1000) -> bool:
        """
        Save processing data for a file
        
        Args:
            file_id: Google Drive file ID
            ai_data: AI analysis results
            extracted_text: OCR extracted text
            max_text_length: Maximum length of text to store
            
        Returns:
            True if saved successfully, False otherwise
        """
        processing_data = {
            'file_id': file_id,
            'ai_data': ai_data,
            'extracted_text': extracted_text[:max_text_length] if extracted_text else '',
            'processed_at': datetime.now().isoformat(),
            'status': 'ready_for_edit'
        }
        
        processing_file = f"{self.temp_dir}/dropzone_data_{file_id}.json"
        
        try:
            with open(processing_file, 'w', encoding='utf-8') as f:
                json.dump(processing_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Saved processing data for file {file_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving processing data for {file_id}: {e}")
            return False
    
    def load_processing_data(self, file_id: str) -> Optional[Dict]:
        """
        Load processing data for a file
        
        Args:
            file_id: Google Drive file ID
            
        Returns:
            Processing data dict or None if not found
        """
        processing_file = f"{self.temp_dir}/dropzone_data_{file_id}.json"
        
        try:
            if os.path.exists(processing_file):
                with open(processing_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading processing data for {file_id}: {e}")
            
        return None
    
    def create_preview_copy(self, file_id: str, source_path: str) -> str:
        """
        Create preview copy of file in temp directory
        
        Args:
            file_id: Google Drive file ID
            source_path: Path to source file
            
        Returns:
            Path to preview copy
        """
        # 🚀 SERENA FIX: Preserve file extension for preview 
        _, ext = os.path.splitext(source_path)
        preview_path = f"{self.temp_dir}/dropzone_{file_id}{ext}"
        
        try:
            import shutil
            shutil.copy2(source_path, preview_path)
            logger.info(f"Created preview copy: {preview_path}")
            return preview_path
        except Exception as e:
            logger.error(f"Error creating preview copy: {e}")
            return preview_path  # Return path anyway for fallback
    
    def cleanup_old_files(self, max_age_hours: int = 168) -> int:
        """
        Cleanup old temporary files
        
        Args:
            max_age_hours: Maximum age of files in hours (default 7 days)
            
        Returns:
            Number of files cleaned up
        """
        cleaned_count = 0
        cutoff_time = time.time() - (max_age_hours * 3600)
        
        try:
            for filename in os.listdir(self.temp_dir):
                if filename.startswith('dropzone_'):
                    filepath = os.path.join(self.temp_dir, filename)
                    try:
                        if os.path.getmtime(filepath) < cutoff_time:
                            os.remove(filepath)
                            cleaned_count += 1
                            logger.debug(f"Cleaned up old file: {filename}")
                    except Exception as e:
                        logger.warning(f"Error cleaning up {filename}: {e}")
                        continue
                        
            if cleaned_count > 0:
                logger.info(f"Cleaned up {cleaned_count} old dropzone files")
                
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            
        return cleaned_count
    
    def get_temp_file_path(self, file_id: str, prefix: str = "dropzone_processing", filename: str = None) -> str:
        """
        Get temporary file path for a file ID with proper extension
        
        Args:
            file_id: Google Drive file ID
            prefix: Filename prefix
            filename: Original filename to preserve extension
            
        Returns:
            Full path to temp file
        """
        # 🚀 SERENA FIX: Preserve original file extension for proper preview
        if filename:
            _, ext = os.path.splitext(filename)
            if ext.lower() in ['.jpg', '.jpeg', '.png', '.heic']:
                return f"{self.temp_dir}/{prefix}_{file_id}{ext.lower()}"
        
        # Fallback to PDF for unknown/PDF files
        return f"{self.temp_dir}/{prefix}_{file_id}.pdf"
    
    def cleanup_file(self, file_path: str) -> bool:
        """
        Clean up a specific file
        
        Args:
            file_path: Path to file to remove
            
        Returns:
            True if removed successfully, False otherwise
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug(f"Cleaned up file: {file_path}")
                return True
            return True  # File doesn't exist, so "cleaned up"
        except Exception as e:
            logger.warning(f"Error cleaning up file {file_path}: {e}")
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get statistics about cache usage
        
        Returns:
            Dictionary with cache statistics
        """
        stats = {
            'cache_file_exists': os.path.exists(self.cache_file),
            'cache_file_size': 0,
            'temp_files_count': 0,
            'processing_files_count': 0,
            'preview_files_count': 0
        }
        
        try:
            if stats['cache_file_exists']:
                stats['cache_file_size'] = os.path.getsize(self.cache_file)
            
            # Count temp files
            for filename in os.listdir(self.temp_dir):
                if filename.startswith('dropzone_'):
                    stats['temp_files_count'] += 1
                    if 'dropzone_data_' in filename:
                        stats['processing_files_count'] += 1
                    elif filename.startswith('dropzone_') and filename.endswith('.pdf'):
                        stats['preview_files_count'] += 1
                        
        except Exception as e:
            logger.warning(f"Error getting cache stats: {e}")
            
        return stats