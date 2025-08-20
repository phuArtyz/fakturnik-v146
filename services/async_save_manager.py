#!/usr/bin/env python3
"""
ASYNC SAVE MANAGER - Background job processing for invoice saves
Fakturnik v1.46 - Sequential Thinking + Context7 Architecture

WORKFLOW:
1. User clicks "Save" → Immediate local DB save (200ms)
2. Background job starts → Google Sheets, Drive, Saldeo
3. User gets job_id → Can track progress or continue editing
4. Real-time progress updates via polling endpoint
"""

import threading
import time
import uuid
from datetime import datetime, timedelta
from queue import Queue
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class AsyncSaveJob:
    """Single background save job"""
    
    def __init__(self, job_id: str, invoice_data: Dict[str, Any], user_id: str = None):
        self.job_id = job_id
        self.invoice_data = invoice_data
        self.user_id = user_id
        self.created_at = datetime.now()
        self.started_at = None
        self.completed_at = None
        
        # Job state
        self.status = 'queued'  # queued, running, completed, failed
        self.progress = 0  # 0-100
        self.current_step = 'waiting'
        self.message = 'Zadanie w kolejce...'
        self.error = None
        self.results = {}
        
        # Steps configuration
        self.steps = [
            {'name': 'google_sheets', 'weight': 30, 'description': 'Zapis do Google Sheets'},
            {'name': 'google_drive', 'weight': 50, 'description': 'Upload do Google Drive'},
            {'name': 'drive_link_update', 'weight': 10, 'description': 'Aktualizacja linku'},
            {'name': 'saldeo', 'weight': 10, 'description': 'Integracja Saldeo'}
        ]


class AsyncSaveManager:
    """Manages background invoice save operations"""
    
    def __init__(self):
        self.job_queue = Queue()
        self.jobs_status = {}  # {job_id: AsyncSaveJob}
        self.worker_thread = None
        self.is_running = False
        self.max_job_age_hours = 24  # Clean up old jobs after 24h
        
        logger.info("🔄 AsyncSaveManager initialized")
    
    def start_worker(self):
        """Start background worker thread"""
        if self.worker_thread and self.worker_thread.is_alive():
            logger.warning("Worker thread already running")
            return
            
        self.is_running = True
        self.worker_thread = threading.Thread(target=self._background_worker, daemon=True)
        self.worker_thread.start()
        logger.info("✅ Background worker thread started")
    
    def stop_worker(self):
        """Stop background worker thread"""
        self.is_running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=10)
        logger.info("🛑 Background worker stopped")
    
    def enqueue_save(self, invoice_data: Dict[str, Any], user_id: str = None) -> str:
        """Add save job to queue and return job_id"""
        job_id = f"save_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        job = AsyncSaveJob(job_id, invoice_data, user_id)
        self.jobs_status[job_id] = job
        self.job_queue.put(job)
        
        # Start worker if not running
        if not self.is_running:
            self.start_worker()
        
        logger.info(f"📋 Enqueued save job {job_id} for LP: {invoice_data.get('lp', 'unknown')}")
        return job_id
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get current job status"""
        job = self.jobs_status.get(job_id)
        if not job:
            return None
            
        return {
            'job_id': job.job_id,
            'status': job.status,
            'progress': job.progress,
            'current_step': job.current_step,
            'message': job.message,
            'error': job.error,
            'created_at': job.created_at.isoformat(),
            'started_at': job.started_at.isoformat() if job.started_at else None,
            'completed_at': job.completed_at.isoformat() if job.completed_at else None,
            'results': job.results,
            'total_time': self._calculate_total_time(job)
        }
    
    def _calculate_total_time(self, job: AsyncSaveJob) -> Optional[str]:
        """Calculate job processing time"""
        if not job.started_at:
            return None
        end_time = job.completed_at or datetime.now()
        duration = end_time - job.started_at
        return f"{duration.total_seconds():.1f}s"
    
    def _background_worker(self):
        """Background worker that processes jobs"""
        logger.info("🏃‍♂️ Background worker started")
        
        while self.is_running:
            try:
                # Get job with timeout to allow clean shutdown
                job = self.job_queue.get(timeout=1.0)
                if job:
                    self._process_job(job)
                    self.job_queue.task_done()
                    
            except:
                # Queue empty or timeout - continue loop
                continue
            
            # Clean up old jobs periodically
            self._cleanup_old_jobs()
    
    def _process_job(self, job: AsyncSaveJob):
        """Process a single save job"""
        try:
            job.status = 'running'
            job.started_at = datetime.now()
            job.current_step = 'starting'
            job.message = 'Rozpoczynam zapis...'
            
            logger.info(f"🔄 Processing job {job.job_id} for LP: {job.invoice_data.get('lp')}")
            
            # Process each step
            completed_weight = 0
            for step in job.steps:
                step_name = step['name']
                step_weight = step['weight']
                
                job.current_step = step_name
                job.message = step['description']
                
                # Execute step
                success, result = self._execute_step(step_name, job.invoice_data)
                
                if success:
                    job.results[step_name] = result
                    completed_weight += step_weight
                    job.progress = min(100, completed_weight)
                    logger.info(f"✅ Step {step_name} completed for job {job.job_id}")
                else:
                    # Step failed - decide whether to continue or fail job
                    job.results[step_name] = {'error': result}
                    logger.warning(f"❌ Step {step_name} failed for job {job.job_id}: {result}")
                    
                    # For critical steps, fail the job
                    if step_name in ['google_sheets']:
                        raise Exception(f"Critical step {step_name} failed: {result}")
                    
                    # For non-critical steps, continue with warning
                    completed_weight += step_weight
                    job.progress = min(100, completed_weight)
            
            # Job completed successfully
            job.status = 'completed'
            job.completed_at = datetime.now()
            job.progress = 100
            job.current_step = 'finished'
            job.message = 'Zapis zakończony pomyślnie!'
            
            logger.info(f"✅ Job {job.job_id} completed successfully")
            
        except Exception as e:
            # Job failed
            job.status = 'failed'
            job.completed_at = datetime.now()
            job.current_step = 'error'
            job.error = str(e)
            job.message = f'Błąd: {str(e)}'
            
            logger.error(f"❌ Job {job.job_id} failed: {e}")
    
    def _execute_step(self, step_name: str, invoice_data: Dict[str, Any]) -> tuple[bool, Any]:
        """Execute a single step of the save process"""
        try:
            if step_name == 'google_sheets':
                return self._save_to_google_sheets(invoice_data)
            elif step_name == 'google_drive':
                return self._upload_to_google_drive(invoice_data)
            elif step_name == 'drive_link_update':
                return self._update_drive_link(invoice_data)
            elif step_name == 'saldeo':
                return self._send_to_saldeo(invoice_data)
            else:
                return False, f"Unknown step: {step_name}"
                
        except Exception as e:
            return False, str(e)
    
    def _save_to_google_sheets(self, invoice_data: Dict[str, Any]) -> tuple[bool, Any]:
        """Save invoice to Google Sheets"""
        try:
            from services.google_sheets import save_to_google_sheets_v105
            
            # Add small delay to simulate real work and allow UI updates
            time.sleep(0.5)
            
            result = save_to_google_sheets_v105(invoice_data)
            return True, {'message': 'Zapisano do Google Sheets', 'result': result}
            
        except Exception as e:
            logger.error(f"Google Sheets save failed: {e}")
            return False, str(e)
    
    def _upload_to_google_drive(self, invoice_data: Dict[str, Any]) -> tuple[bool, Any]:
        """Upload file to Google Drive"""
        try:
            from services.google_drive import upload_to_google_drive
            
            # Get file path from invoice data
            file_path = invoice_data.get('local_file_path')
            if not file_path:
                return False, "No local file path provided"
            
            lp = invoice_data.get('lp', 'unknown')
            kontrahent = invoice_data.get('kontrahent', 'unknown')
            kwota = invoice_data.get('kwota_brutto', 0)
            
            # Add delay for UI updates
            time.sleep(1.0)
            
            drive_link = upload_to_google_drive(file_path, lp, kontrahent, kwota)
            
            if drive_link:
                # Store drive link for next step
                invoice_data['drive_link'] = drive_link
                return True, {'drive_link': drive_link, 'message': 'Upload do Google Drive zakończony'}
            else:
                return False, "Upload to Google Drive failed - no link returned"
                
        except Exception as e:
            logger.error(f"Google Drive upload failed: {e}")
            return False, str(e)
    
    def _update_drive_link(self, invoice_data: Dict[str, Any]) -> tuple[bool, Any]:
        """Update drive link in database"""
        try:
            from services.database_service import get_database_service
            
            lp = invoice_data.get('lp')
            drive_link = invoice_data.get('drive_link')
            
            if not lp or not drive_link:
                return False, "Missing LP or drive link"
            
            # Update database with drive link
            db_service = get_database_service()
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE faktury SET drive_link = ? WHERE lp = ?",
                    (drive_link, lp)
                )
                conn.commit()
            
            time.sleep(0.2)  # Small delay
            return True, {'message': 'Link Google Drive zaktualizowany w bazie'}
            
        except Exception as e:
            logger.error(f"Drive link update failed: {e}")
            return False, str(e)
    
    def _send_to_saldeo(self, invoice_data: Dict[str, Any]) -> tuple[bool, Any]:
        """Send invoice to Saldeo integration"""
        try:
            # Placeholder for Saldeo integration
            # TODO: Implement actual Saldeo API call
            
            time.sleep(0.5)  # Simulate API call
            
            # For now, just return success
            return True, {'message': 'Saldeo integration completed (placeholder)'}
            
        except Exception as e:
            logger.error(f"Saldeo integration failed: {e}")
            return False, str(e)
    
    def _cleanup_old_jobs(self):
        """Clean up old completed/failed jobs"""
        cutoff_time = datetime.now() - timedelta(hours=self.max_job_age_hours)
        
        jobs_to_remove = []
        for job_id, job in self.jobs_status.items():
            if job.created_at < cutoff_time and job.status in ['completed', 'failed']:
                jobs_to_remove.append(job_id)
        
        for job_id in jobs_to_remove:
            del self.jobs_status[job_id]
            
        if jobs_to_remove:
            logger.info(f"🧹 Cleaned up {len(jobs_to_remove)} old jobs")
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        total_jobs = len(self.jobs_status)
        queued = sum(1 for job in self.jobs_status.values() if job.status == 'queued')
        running = sum(1 for job in self.jobs_status.values() if job.status == 'running')
        completed = sum(1 for job in self.jobs_status.values() if job.status == 'completed')
        failed = sum(1 for job in self.jobs_status.values() if job.status == 'failed')
        
        return {
            'total_jobs': total_jobs,
            'queued': queued,
            'running': running,
            'completed': completed,
            'failed': failed,
            'queue_size': self.job_queue.qsize(),
            'worker_running': self.is_running
        }


# Singleton instance
_async_save_manager = None

def get_async_save_manager() -> AsyncSaveManager:
    """Get singleton async save manager"""
    global _async_save_manager
    if _async_save_manager is None:
        _async_save_manager = AsyncSaveManager()
        _async_save_manager.start_worker()
    return _async_save_manager