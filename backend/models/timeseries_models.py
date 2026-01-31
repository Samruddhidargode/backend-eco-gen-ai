"""
TimescaleDB model for time-series telemetry data.

This table is optimized for high-frequency writes and time-range queries.
"""
from sqlalchemy import Column, Float, String, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from backend.database import Base


class RawMetric(Base):
    """
    Raw telemetry metrics from SDK.
    
    This is a TimescaleDB hypertable optimized for time-series data.
    Stores hardware power measurements at regular intervals.
    
    DO NOT compute emissions here - this is raw measurement data only.
    """
    __tablename__ = "raw_metrics"
    
    timestamp = Column(DateTime(timezone=True), nullable=False, primary_key=True)
    run_id = Column(UUID(as_uuid=True), nullable=False, primary_key=True)
    
    # CPU metrics
    cpu_power_w = Column(Float)
    cpu_utilization = Column(Float)
    cpu_method = Column(String(50))  # 'rapl', 'tdp', 'heuristic'
    
    # GPU metrics
    gpu_power_w = Column(Float)
    gpu_utilization = Column(Float)
    gpu_method = Column(String(50))  # 'nvml', 'heuristic'
    gpu_memory_used_mb = Column(Float)
    
    # RAM metrics
    ram_power_w = Column(Float)
    ram_memory_gb = Column(Float)
    
    # System info
    host_id = Column(UUID(as_uuid=True))
    
    # Metadata
    sdk_version = Column(String(50))
    ingested_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Indexes are created in SQL setup file
    __table_args__ = (
        Index('idx_raw_metrics_run_id', 'run_id', 'timestamp'),
        Index('idx_raw_metrics_host_id', 'host_id', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<RawMetric(timestamp={self.timestamp}, run_id={self.run_id})>"
