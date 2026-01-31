"""
Main Carbon Tracker.

Responsibilities:
- Start and stop telemetry collection
- Run sampling loop every N seconds
- Collect raw CPU/GPU/RAM power metrics
- Buffer metrics and send in batches
- Support context manager interface

Flow:
1. Initialize samplers (CPU, GPU, RAM)
2. Every interval:
   - sample hardware
   - append timestamped metric event to buffer
3. When buffer reaches batch size:
   - send batch via HTTP exporter
"""
import logging
import time
import uuid
import threading
from datetime import datetime
from typing import Optional, List, Dict
from contextlib import contextmanager

from eco_gen_ai_sdk.config import SDKConfig
from eco_gen_ai_sdk.samplers import CPUSampler, GPUSampler, RAMSampler
from eco_gen_ai_sdk.exporter import HTTPExporter

logger = logging.getLogger(__name__)


class CarbonTracker:
    """
    Main tracker for measuring carbon emissions of AI workloads.
    
    Usage:
        tracker = CarbonTracker(api_key="sk_live_xxx")
        
        with tracker.track("my-training-run"):
            train_model()
    """
    
    def __init__(
        self,
        api_key: str,
        api_url: str = "http://localhost:8000",
        sampling_interval: float = 5.0,
        batch_size: int = 20,
        enable_gpu: bool = True,
        enable_cpu: bool = True,
        enable_ram: bool = True,
        **kwargs
    ):
        """
        Initialize Carbon Tracker.
        
        Args:
            api_key: Backend API key
            api_url: Backend API URL
            sampling_interval: Seconds between samples
            batch_size: Events per batch
            enable_gpu: Enable GPU sampling
            enable_cpu: Enable CPU sampling
            enable_ram: Enable RAM sampling
        """
        self.config = SDKConfig(
            api_key=api_key,
            api_url=api_url,
            sampling_interval=sampling_interval,
            batch_size=batch_size,
            enable_gpu=enable_gpu,
            enable_cpu=enable_cpu,
            enable_ram=enable_ram,
            **kwargs
        )
        self.config.validate()
        
        # Initialize samplers
        self.cpu_sampler = CPUSampler() if enable_cpu else None
        self.gpu_sampler = GPUSampler() if enable_gpu else None
        self.ram_sampler = RAMSampler() if enable_ram else None
        
        # HTTP exporter
        self.exporter = HTTPExporter(
            api_url=api_url,
            api_key=api_key,
            timeout=self.config.timeout
        )
        
        # State
        self.run_id: Optional[uuid.UUID] = None
        self.host_id = uuid.uuid4()
        self.buffer: List[Dict] = []
        self.running = False
        self.sampling_thread: Optional[threading.Thread] = None
        
        logger.info("CarbonTracker initialized")
        self._log_hardware_info()
    
    def _log_hardware_info(self):
        """Log detected hardware."""
        if self.cpu_sampler and self.cpu_sampler.is_available():
            logger.info(f"CPU: {self.cpu_sampler.get_hardware_info()}")
        
        if self.gpu_sampler and self.gpu_sampler.is_available():
            logger.info(f"GPU: {self.gpu_sampler.get_hardware_info()}")
        
        if self.ram_sampler and self.ram_sampler.is_available():
            logger.info(f"RAM: {self.ram_sampler.get_hardware_info()}")
    
    def start(self, run_name: Optional[str] = None) -> uuid.UUID:
        """
        Start tracking.
        
        Args:
            run_name: Optional name for this run
            
        Returns:
            run_id: UUID for this tracking session
        """
        if self.running:
            logger.warning("Tracker already running")
            return self.run_id
        
        # Create run on backend
        self.run_id = self._create_run(run_name)
        
        # Start sampling loop
        self.running = True
        self.sampling_thread = threading.Thread(target=self._sampling_loop, daemon=True)
        self.sampling_thread.start()
        
        logger.info(f"Started tracking run {self.run_id}")
        return self.run_id
    
    def stop(self):
        """Stop tracking and flush remaining data."""
        if not self.running:
            logger.warning("Tracker not running")
            return
        
        self.running = False
        
        # Wait for sampling thread to finish
        if self.sampling_thread:
            self.sampling_thread.join(timeout=5.0)
        
        # Flush remaining buffer
        self._flush_buffer()
        
        # Mark run as completed on backend
        self._complete_run()
        
        logger.info(f"Stopped tracking run {self.run_id}")
        self.run_id = None
    
    def _sampling_loop(self):
        """Main sampling loop (runs in background thread)."""
        while self.running:
            try:
                # Take samples from all available hardware
                event = self._collect_sample()
                
                if event:
                    self.buffer.append(event)
                    
                    # Flush if buffer is full
                    if len(self.buffer) >= self.config.batch_size:
                        self._flush_buffer()
                
                # Sleep until next sample
                time.sleep(self.config.sampling_interval)
                
            except Exception as e:
                logger.error(f"Sampling error: {e}")
                time.sleep(1.0)  # Brief pause before retry
    
    def _collect_sample(self) -> Optional[Dict]:
        """Collect a single telemetry sample from all hardware."""
        event = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "run_id": str(self.run_id),
            "host_id": str(self.host_id),
            "sdk_version": "1.0.0"
        }
        
        # CPU sample
        if self.cpu_sampler and self.cpu_sampler.is_available():
            cpu_result = self.cpu_sampler.sample()
            if cpu_result:
                event["cpu"] = {
                    "power_w": cpu_result.power_w,
                    "utilization": cpu_result.utilization,
                    "method": cpu_result.method
                }
        
        # GPU sample
        if self.gpu_sampler and self.gpu_sampler.is_available():
            gpu_result = self.gpu_sampler.sample()
            if gpu_result:
                event["gpu"] = {
                    "power_w": gpu_result.power_w,
                    "utilization": gpu_result.utilization,
                    "method": gpu_result.method,
                    "memory_used_mb": gpu_result.metadata.get("memory_used_mb")
                }
        
        # RAM sample
        if self.ram_sampler and self.ram_sampler.is_available():
            ram_result = self.ram_sampler.sample()
            if ram_result:
                event["ram"] = {
                    "power_w": ram_result.power_w,
                    "memory_gb": ram_result.metadata.get("total_memory_gb")
                }
        
        return event
    
    def _flush_buffer(self):
        """Send buffered events to backend."""
        if not self.buffer:
            return
        
        try:
            success = self.exporter.export_batch_sync(self.buffer)
            if success:
                logger.debug(f"Flushed {len(self.buffer)} events")
                self.buffer.clear()
            else:
                logger.warning(f"Failed to flush {len(self.buffer)} events")
                # Keep buffer for retry
        except Exception as e:
            logger.error(f"Error flushing buffer: {e}")
    
    def _create_run(self, name: Optional[str]) -> uuid.UUID:
        """Create a run on the backend."""
        try:
            import requests
            
            url = f"{self.config.api_url}/v1/runs"
            headers = {
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "name": name or f"run-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                "host_id": str(self.host_id)
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            
            run_data = response.json()
            run_id = uuid.UUID(run_data["id"])
            logger.info(f"Created run {run_id}")
            return run_id
            
        except Exception as e:
            logger.error(f"Failed to create run: {e}")
            # Generate local UUID as fallback
            return uuid.uuid4()
    
    def _complete_run(self):
        """Mark run as completed on backend."""
        if not self.run_id:
            return
        
        try:
            import requests
            
            url = f"{self.config.api_url}/v1/runs/{self.run_id}"
            headers = {
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "status": "completed",
                "ended_at": datetime.utcnow().isoformat() + "Z"
            }
            
            response = requests.patch(url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            
            logger.info(f"Completed run {self.run_id}")
            
        except Exception as e:
            logger.error(f"Failed to complete run: {e}")
    
    @contextmanager
    def track(self, run_name: Optional[str] = None):
        """
        Context manager for tracking a code block.
        
        Usage:
            with tracker.track("training-run"):
                train_model()
        """
        self.start(run_name)
        try:
            yield self
        finally:
            self.stop()
