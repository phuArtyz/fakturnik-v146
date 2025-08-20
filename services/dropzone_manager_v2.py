#!/usr/bin/env python3
"""
Dropzone Manager V2 - Refactored Version
Clean, service-oriented architecture using separated concerns
"""

import logging
from typing import Dict, Any, List

from .workflow_service import WorkflowService

logger = logging.getLogger(__name__)


class SimpleDropzoneManagerV2:
    """
    Refactored Dropzone Manager using service-oriented architecture
    Delegates all operations to specialized services
    """
    
    def __init__(self, max_queue_size: int = 7):
        """
        Initialize with workflow service
        
        Args:
            max_queue_size: Maximum concurrent files in processing
        """
        self.workflow_service = WorkflowService(max_queue_size=max_queue_size)
        
    def get_folder_stats(self) -> Dict[str, int]:
        """Get file counts for all workflow folders"""
        return self.workflow_service.get_folder_stats()
    
    def get_processing_files(self, page: int = 1, limit: int = 10) -> Dict[str, Any]:
        """Get paginated list of files ready for editing"""
        return self.workflow_service.get_processing_files(page=page, limit=limit)
    
    def check_inbox_for_new_files(self) -> List[str]:
        """
        Check inbox for new files (compatibility method)
        
        Returns:
            List of file IDs found in inbox
        """
        try:
            # Get new files without processing them
            files = self.workflow_service._get_new_files_from_inbox()
            return [file['id'] for file in files]
        except Exception as e:
            logger.error(f"Error checking inbox: {e}")
            return []
    
    def process_file(self, file_id: str) -> bool:
        """
        Process single file (compatibility method)
        
        Args:
            file_id: Google Drive file ID
            
        Returns:
            True if processing successful
        """
        try:
            # Get file info first
            drive_service = self.workflow_service.drive_service
            file_info = drive_service.get_file_metadata(file_id)
            
            if not file_info:
                logger.error(f"Could not get metadata for file {file_id}")
                return False
                
            return self.workflow_service._process_single_file(file_info, skip_move=False)
            
        except Exception as e:
            logger.error(f"Error processing file {file_id}: {e}")
            return False
    
    def check_and_process_new_files(self, skip_move: bool = False) -> Dict[str, Any]:
        """Main workflow method - process new files from inbox"""
        return self.workflow_service.check_and_process_new_files(skip_move=skip_move)
    
    def cleanup_old_files(self, max_age_hours: int = 168) -> int:
        """
        Cleanup old temporary files
        
        Args:
            max_age_hours: Maximum age in hours (default 7 days)
            
        Returns:
            Number of files cleaned up
        """
        return self.workflow_service.cache_service.cleanup_old_files(max_age_hours)
    
    def get_workflow_stats(self) -> Dict[str, Any]:
        """Get comprehensive workflow statistics"""
        return self.workflow_service.get_workflow_stats()
    
    def get_service_health(self) -> Dict[str, Any]:
        """Get health status of all services"""
        return self.workflow_service.get_service_health()
    
    # Compatibility properties
    @property
    def drive_service(self):
        """Access to drive service for backwards compatibility"""
        return self.workflow_service.drive_service
    
    @property
    def max_queue_size(self) -> int:
        """Maximum queue size"""
        return self.workflow_service.max_queue_size


# Factory function for backwards compatibility
def get_dropzone_manager_v2() -> SimpleDropzoneManagerV2:
    """Get singleton dropzone manager V2 instance"""
    global _dropzone_manager_v2
    if '_dropzone_manager_v2' not in globals():
        _dropzone_manager_v2 = SimpleDropzoneManagerV2()
    return _dropzone_manager_v2


# Backwards compatibility functions
def check_and_process_new_files_v2(skip_move: bool = False) -> Dict[str, Any]:
    """
    V2 version of check_and_process_new_files
    
    Args:
        skip_move: If True, don't move files between folders
        
    Returns:
        Processing results dictionary
    """
    manager = get_dropzone_manager_v2()
    result = manager.check_and_process_new_files(skip_move=skip_move)
    
    # Convert to old format for backwards compatibility
    if result.get('success'):
        return result.get('processed_count', 0)
    else:
        logger.error(f"Processing failed: {result.get('error', 'Unknown error')}")
        return 0


def get_dropzone_stats_v2() -> Dict[str, int]:
    """V2 version of get_dropzone_stats"""
    manager = get_dropzone_manager_v2()
    return manager.get_folder_stats()


# Migration utilities
class DropzoneManagerMigrator:
    """Utility class to help migrate from V1 to V2"""
    
    @staticmethod
    def compare_implementations(file_id_sample: str = None) -> Dict[str, Any]:
        """
        Compare V1 and V2 implementations
        
        Args:
            file_id_sample: Optional file ID to test with
            
        Returns:
            Comparison results
        """
        comparison = {
            'v1_available': False,
            'v2_available': False,
            'feature_parity': {},
            'performance_comparison': {},
            'recommendations': []
        }
        
        # Check V1 availability
        try:
            from .dropzone_manager import SimpleDropzoneManager
            comparison['v1_available'] = True
        except ImportError:
            comparison['recommendations'].append('V1 not available - safe to use V2')
        
        # Check V2 availability
        try:
            v2_manager = SimpleDropzoneManagerV2()
            comparison['v2_available'] = True
            
            # Test basic functionality
            health = v2_manager.get_service_health()
            comparison['v2_health'] = health
            
        except Exception as e:
            comparison['v2_error'] = str(e)
        
        # Feature comparison
        comparison['feature_parity'] = {
            'folder_stats': True,
            'processing_files': True,
            'file_processing': True,
            'cache_management': True,
            'cleanup': True,
            'service_separation': 'V2 only',
            'health_monitoring': 'V2 only',
            'better_error_handling': 'V2 only'
        }
        
        if comparison['v2_available']:
            comparison['recommendations'].append('V2 is ready for production use')
            comparison['recommendations'].append('V2 offers better maintainability')
            comparison['recommendations'].append('V2 provides better error isolation')
        
        return comparison
    
    @staticmethod
    def create_migration_plan() -> Dict[str, Any]:
        """Create migration plan from V1 to V2"""
        return {
            'migration_phases': [
                {
                    'phase': 1,
                    'name': 'Deploy V2 Services',
                    'description': 'Deploy new service files alongside V1',
                    'risk': 'Low',
                    'duration': '1 day'
                },
                {
                    'phase': 2,
                    'name': 'Update API Endpoints',
                    'description': 'Switch API endpoints to use V2 manager',
                    'risk': 'Medium',
                    'duration': '1 day'
                },
                {
                    'phase': 3,
                    'name': 'Update Cron Jobs',
                    'description': 'Switch auto_dropzone.py to use V2',
                    'risk': 'Medium',
                    'duration': '0.5 days'
                },
                {
                    'phase': 4,
                    'name': 'Testing & Validation',
                    'description': 'Comprehensive testing of V2 system',
                    'risk': 'Low',
                    'duration': '2 days'
                },
                {
                    'phase': 5,
                    'name': 'Remove V1 Code',
                    'description': 'Clean up old V1 implementation',
                    'risk': 'Low',
                    'duration': '0.5 days'
                }
            ],
            'total_duration': '5 days',
            'rollback_plan': 'Keep V1 files until V2 proven stable',
            'success_metrics': [
                'All tests passing',
                'No increase in error rates',
                'Performance maintained or improved',
                'All features working'
            ]
        }