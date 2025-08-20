#!/usr/bin/env python3
"""
Google Drive Service - Extracted from DropzoneManager
Handles all Google Drive operations for dropzone workflow
"""

import os
import logging
from typing import List, Dict, Optional, Tuple
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import io

logger = logging.getLogger(__name__)


class DriveService:
    """
    Dedicated service for Google Drive operations
    Handles file operations, folder management, and Drive API calls
    """
    
    def __init__(self, credentials_path: str, scopes: List[str]):
        """
        Initialize Google Drive service
        
        Args:
            credentials_path: Path to Google service account credentials
            scopes: List of required Google API scopes
        """
        self.credentials_path = credentials_path
        self.scopes = scopes
        self.drive_service = self._init_drive_service()
        
    def _init_drive_service(self):
        """Initialize Google Drive service with credentials"""
        try:
            credentials = Credentials.from_service_account_file(
                self.credentials_path, 
                scopes=self.scopes
            )
            return build('drive', 'v3', credentials=credentials)
        except Exception as e:
            logger.error(f"Failed to initialize Drive service: {e}")
            return None
    
    def list_files_in_folder(self, folder_id: str, fields: str = "files(id,name)", 
                           page_size: Optional[int] = None) -> List[Dict]:
        """
        List all files in a specific folder
        
        Args:
            folder_id: Google Drive folder ID
            fields: Fields to return from API
            page_size: Maximum number of files to return
            
        Returns:
            List of file metadata dictionaries
        """
        try:
            query_params = {
                'q': f"'{folder_id}' in parents and trashed=false",
                'fields': fields,
                'supportsAllDrives': True,
                'includeItemsFromAllDrives': True
            }
            
            if page_size:
                query_params['pageSize'] = page_size
                
            result = self.drive_service.files().list(**query_params).execute()
            return result.get('files', [])
            
        except Exception as e:
            logger.error(f"Error listing files in folder {folder_id}: {e}")
            return []
    
    def get_file_metadata(self, file_id: str, fields: str = "id,name,createdTime,modifiedTime") -> Optional[Dict]:
        """
        Get metadata for a specific file
        
        Args:
            file_id: Google Drive file ID
            fields: Fields to return from API
            
        Returns:
            File metadata dictionary or None if error
        """
        try:
            return self.drive_service.files().get(
                fileId=file_id,
                fields=fields,
                supportsAllDrives=True
            ).execute()
        except Exception as e:
            logger.error(f"Error getting file metadata for {file_id}: {e}")
            return None
    
    def download_file(self, file_id: str, destination_path: str) -> bool:
        """
        Download file from Google Drive to local path
        
        Args:
            file_id: Google Drive file ID
            destination_path: Local file path to save to
            
        Returns:
            True if successful, False otherwise
        """
        try:
            request = self.drive_service.files().get_media(fileId=file_id)
            
            with io.FileIO(destination_path, 'wb') as file_handle:
                downloader = MediaIoBaseDownload(file_handle, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
                    if status:
                        logger.debug(f"Download progress: {int(status.progress() * 100)}%")
            
            logger.info(f"Successfully downloaded file {file_id} to {destination_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error downloading file {file_id}: {e}")
            return False
    
    def move_file(self, file_id: str, from_folder: str, to_folder: str) -> bool:
        """
        Move file between folders in Google Drive with Shared Drive support
        
        Args:
            file_id: Google Drive file ID
            from_folder: Source folder ID
            to_folder: Destination folder ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # 🚀 SERENA FIX: Enhanced Shared Drive support with atomic parent replacement
            # First get current parents to ensure we have the exact parent ID
            file_metadata = self.drive_service.files().get(
                fileId=file_id,
                fields='id,parents',
                supportsAllDrives=True
            ).execute()
            
            current_parents = file_metadata.get('parents', [])
            logger.info(f"Current parents for file {file_id}: {current_parents}")
            
            # For Shared Drive files, we need to be more specific about parent removal
            if current_parents:
                # Remove the specific parent(s) and add the new one in one operation
                self.drive_service.files().update(
                    fileId=file_id,
                    addParents=to_folder,
                    removeParents=','.join(current_parents),
                    fields='id,parents',
                    supportsAllDrives=True
                ).execute()
            else:
                # Fallback: just add parent if no current parents
                self.drive_service.files().update(
                    fileId=file_id,
                    addParents=to_folder,
                    fields='id,parents',
                    supportsAllDrives=True
                ).execute()
            
            logger.info(f"Successfully moved file {file_id} from {current_parents} to {to_folder}")
            return True
            
        except Exception as e:
            logger.error(f"Error moving file {file_id}: {e}")
            
            # 🚀 SERENA FIX: Enhanced error handling for teamDrivesParentLimit
            error_str = str(e)
            if 'teamDrivesParentLimit' in error_str:
                logger.warning(f"🚨 SHARED DRIVE ERROR: Attempting copy-then-delete workaround for {file_id}")
                try:
                    # Create copy in destination folder
                    copy_metadata = {
                        'parents': [to_folder],
                        'name': f"moved_{file_id}"  # Temp name to avoid conflicts
                    }
                    
                    copied_file = self.drive_service.files().copy(
                        fileId=file_id,
                        body=copy_metadata,
                        supportsAllDrives=True
                    ).execute()
                    
                    # Get original filename and restore it
                    original_file = self.drive_service.files().get(
                        fileId=file_id,
                        fields='name',
                        supportsAllDrives=True
                    ).execute()
                    
                    # Rename copied file to original name
                    self.drive_service.files().update(
                        fileId=copied_file['id'],
                        body={'name': original_file['name']},
                        supportsAllDrives=True
                    ).execute()
                    
                    # Delete original file
                    self.drive_service.files().delete(
                        fileId=file_id,
                        supportsAllDrives=True
                    ).execute()
                    
                    logger.info(f"✅ SHARED DRIVE WORKAROUND: Successfully copied-then-deleted {file_id}")
                    return True
                    
                except Exception as copy_error:
                    logger.error(f"❌ SHARED DRIVE WORKAROUND FAILED: {copy_error}")
                    return False
            
            return False
    
    def count_files_in_folder(self, folder_id: str) -> int:
        """
        Count files in a specific folder
        
        Args:
            folder_id: Google Drive folder ID
            
        Returns:
            Number of files in folder
        """
        try:
            results = self.drive_service.files().list(
                q=f"'{folder_id}' in parents and trashed=false",
                fields="files(id)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute()
            
            return len(results.get('files', []))
            
        except Exception as e:
            logger.error(f"Error counting files in folder {folder_id}: {e}")
            return 0
    
    def get_folder_stats(self, folder_mapping: Dict[str, str]) -> Dict[str, int]:
        """
        Get file counts for multiple folders
        
        Args:
            folder_mapping: Dict mapping folder names to folder IDs
            
        Returns:
            Dict mapping folder names to file counts
        """
        stats = {}
        
        for name, folder_id in folder_mapping.items():
            stats[name] = self.count_files_in_folder(folder_id)
            
        return stats
    
    def is_healthy(self) -> bool:
        """
        Check if Drive service is properly initialized and accessible
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            if not self.drive_service:
                return False
                
            # Test with a simple API call
            self.drive_service.files().list(pageSize=1).execute()
            return True
            
        except Exception as e:
            logger.error(f"Drive service health check failed: {e}")
            return False


class DriveServiceFactory:
    """Factory for creating DriveService instances"""
    
    @staticmethod
    def create_dropzone_drive_service() -> DriveService:
        """Create DriveService configured for dropzone workflow"""
        from config.settings import GOOGLE_CREDENTIALS_PATH, GOOGLE_DRIVE_SCOPES
        
        return DriveService(
            credentials_path=GOOGLE_CREDENTIALS_PATH,
            scopes=GOOGLE_DRIVE_SCOPES
        )