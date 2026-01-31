"""
SDK Configuration.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class SDKConfig:
    """Configuration for the Carbon SDK."""
    
    # Authentication
    api_key: str
    api_url: str = "http://localhost:8000"
    
    # Sampling configuration
    sampling_interval: float = 5.0  # seconds
    batch_size: int = 20
    
    # Feature flags
    enable_gpu: bool = True
    enable_cpu: bool = True
    enable_ram: bool = True
    
    # Network
    retry_attempts: int = 3
    timeout: float = 10.0
    
    # Offline mode
    offline_mode: bool = False
    cache_dir: Optional[str] = None
    
    # Logging
    log_level: str = "INFO"
    
    def validate(self):
        """Validate configuration."""
        if not self.api_key:
            raise ValueError("API key is required")
        
        if self.sampling_interval < 1.0:
            raise ValueError("Sampling interval must be >= 1.0 seconds")
        
        if self.batch_size < 1:
            raise ValueError("Batch size must be >= 1")
