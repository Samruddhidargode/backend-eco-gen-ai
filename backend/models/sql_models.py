"""
SQLAlchemy ORM models for relational data (Postgres).

Tables: organizations, projects, api_keys, runs, emissions, calibration_profiles
"""
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, Text, 
    ForeignKey, DateTime, JSON
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from backend.database import Base


class Organization(Base):
    """
    Business units or departments within Allianz.
    """
    __tablename__ = "organizations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    region = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    projects = relationship("Project", back_populates="organization", cascade="all, delete-orphan")
    users = relationship("User", back_populates="organization")
    
    def __repr__(self):
        return f"<Organization(id={self.id}, name={self.name})>"


class Project(Base):
    """
    AI projects/applications that generate carbon emissions.
    
    Each project belongs to an organization and has API keys for authentication.
    """
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    name = Column(String(255), nullable=False)
    description = Column(Text)
    business_unit = Column(String(255))
    zone = Column(String(10), default="DE")  # ElectricityMap zone
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    organization = relationship("Organization", back_populates="projects")
    api_keys = relationship("APIKey", back_populates="project", cascade="all, delete-orphan")
    runs = relationship("Run", back_populates="project", cascade="all, delete-orphan")
    limits = relationship("ProjectLimit", back_populates="project", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Project(id={self.id}, name={self.name})>"


class APIKey(Base):
    """
    API keys for authenticating SDK requests.
    
    Keys are hashed for security. Only the prefix is stored in plaintext for display.
    """
    __tablename__ = "api_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"))
    key_hash = Column(String(255), nullable=False, unique=True)
    key_prefix = Column(String(20), nullable=False)  # e.g., "sk_live_abc"
    name = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_used_at = Column(DateTime(timezone=True))
    
    # Relationships
    project = relationship("Project", back_populates="api_keys")
    
    def __repr__(self):
        return f"<APIKey(id={self.id}, prefix={self.key_prefix})>"


class Run(Base):
    """
    Execution session of an AI workload.
    
    A run represents a single execution of an AI model/application, 
    from start to completion.
    """
    __tablename__ = "runs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"))
    host_id = Column(UUID(as_uuid=True))  # Machine identifier
    name = Column(String(255))
    status = Column(String(50), default="running")  # running, completed, failed
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True))
    run_metadata = Column("metadata", JSONB)  # Flexible metadata storage (column name in DB is 'metadata')
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    project = relationship("Project", back_populates="runs")
    emission = relationship("Emission", back_populates="run", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Run(id={self.id}, name={self.name}, status={self.status})>"


class Emission(Base):
    """
    Computed carbon emissions for a run.
    
    Contains energy breakdown by component (CPU/GPU/RAM), 
    total emissions, carbon intensity used, and confidence scores.
    """
    __tablename__ = "emissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id", ondelete="CASCADE"), unique=True)
    
    # Energy breakdown (kWh)
    energy_cpu_kwh = Column(Float, default=0.0)
    energy_gpu_kwh = Column(Float, default=0.0)
    energy_ram_kwh = Column(Float, default=0.0)
    energy_total_kwh = Column(Float, default=0.0)
    
    # Emissions breakdown (gCO2)
    emissions_cpu_g = Column(Float, default=0.0)
    emissions_gpu_g = Column(Float, default=0.0)
    emissions_ram_g = Column(Float, default=0.0)
    emissions_total_g = Column(Float, default=0.0)
    
    # Carbon intensity used
    carbon_intensity_g_per_kwh = Column(Float)
    carbon_source = Column(String(100))  # 'electricitymap', 'static', 'estimated'
    zone = Column(String(10))
    
    # Confidence metrics (0.0 to 1.0)
    confidence_score = Column(Float)  # Overall confidence
    confidence_cpu = Column(Float)
    confidence_gpu = Column(Float)
    confidence_ram = Column(Float)
    
    # Metadata
    model_version = Column(String(50), default="v1.0")
    computation_method = Column(String(100))
    computed_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    run = relationship("Run", back_populates="emission")
    
    def __repr__(self):
        return f"<Emission(run_id={self.run_id}, total_g={self.emissions_total_g})>"


class CalibrationProfile(Base):
    """
    Hardware-specific calibration data.
    
    Stores correction factors (alpha, beta) for different hardware configurations
    to improve measurement accuracy.
    """
    __tablename__ = "calibration_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hardware_signature = Column(String(255), nullable=False, unique=True)
    
    # CPU calibration
    cpu_model = Column(String(255))
    cpu_alpha = Column(Float, default=1.0)  # Corrected = alpha * measured + beta
    cpu_beta = Column(Float, default=0.0)
    cpu_confidence = Column(Float, default=0.7)
    
    # GPU calibration
    gpu_model = Column(String(255))
    gpu_alpha = Column(Float, default=1.0)
    gpu_beta = Column(Float, default=0.0)
    gpu_confidence = Column(Float, default=0.8)
    
    # Validation metadata
    sample_count = Column(Integer, default=0)
    last_validated_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<CalibrationProfile(signature={self.hardware_signature})>"


class CarbonIntensityStatic(Base):
    """
    Static carbon intensity data for fallback.
    
    Used when ElectricityMap API is unavailable or for historical data.
    """
    __tablename__ = "carbon_intensity_static"
    
    zone = Column(String(10), primary_key=True)
    country_name = Column(String(100))
    avg_carbon_intensity_g_per_kwh = Column(Float, nullable=False)
    renewable_percentage = Column(Float)
    data_source = Column(String(255))
    last_updated = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<CarbonIntensityStatic(zone={self.zone}, intensity={self.avg_carbon_intensity_g_per_kwh})>"
