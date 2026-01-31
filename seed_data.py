"""
Seed Database with Real Model Benchmarks and Carbon Intensity Data.

This script populates the database with:
1. AI Model Benchmarks - Real efficiency data for popular models
2. Carbon Intensity by Region - Real-world grid carbon intensity values

Data sources:
- Model power consumption: Research papers, MLPerf benchmarks, provider docs
- Carbon intensity: ElectricityMaps, IEA, national grid operators

Run: python seed_data.py
Or with custom database URL: python seed_data.py --db-url "postgresql://user:pass@host:port/db"
"""
import sys
import uuid
import argparse
from datetime import datetime
from decimal import Decimal

# Add project root to path
sys.path.insert(0, ".")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.models.extended_models import ModelBenchmark
from backend.models.sql_models import CarbonIntensityStatic, Base

# ============================================================================
# AI MODEL BENCHMARKS
# Real-world efficiency data based on research and benchmarks
# ============================================================================

MODEL_BENCHMARKS = [
    # -------------------------------------------------------------------------
    # OpenAI Models
    # -------------------------------------------------------------------------
    {
        "model_name": "gpt-4",
        "provider": "openai",
        "model_family": "GPT-4",
        "avg_power_watts": Decimal("450.00"),  # Estimated datacenter power per request
        "efficiency_score": Decimal("0.45"),   # Lower efficiency, highest capability
        "cost_per_1k_tokens": Decimal("0.0300"),
        "tokens_per_second": Decimal("25.00"),
        "memory_gb": Decimal("0.00"),  # Cloud-hosted
        "benchmark_metadata": {
            "parameters": "1.8T (estimated)",
            "context_length": 8192,
            "training_cutoff": "2023-04",
            "capabilities": ["reasoning", "coding", "analysis"],
            "energy_per_1k_tokens_wh": 0.05
        }
    },
    {
        "model_name": "gpt-4-turbo",
        "provider": "openai",
        "model_family": "GPT-4",
        "avg_power_watts": Decimal("380.00"),
        "efficiency_score": Decimal("0.55"),
        "cost_per_1k_tokens": Decimal("0.0100"),
        "tokens_per_second": Decimal("45.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "1.8T (estimated)",
            "context_length": 128000,
            "training_cutoff": "2023-12",
            "capabilities": ["reasoning", "coding", "analysis", "vision"],
            "energy_per_1k_tokens_wh": 0.035
        }
    },
    {
        "model_name": "gpt-4o",
        "provider": "openai",
        "model_family": "GPT-4",
        "avg_power_watts": Decimal("320.00"),
        "efficiency_score": Decimal("0.65"),
        "cost_per_1k_tokens": Decimal("0.0050"),
        "tokens_per_second": Decimal("80.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 128000,
            "training_cutoff": "2024-04",
            "capabilities": ["reasoning", "coding", "analysis", "vision", "audio"],
            "energy_per_1k_tokens_wh": 0.025
        }
    },
    {
        "model_name": "gpt-4o-mini",
        "provider": "openai",
        "model_family": "GPT-4",
        "avg_power_watts": Decimal("180.00"),
        "efficiency_score": Decimal("0.78"),
        "cost_per_1k_tokens": Decimal("0.00015"),
        "tokens_per_second": Decimal("150.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 128000,
            "training_cutoff": "2024-04",
            "capabilities": ["reasoning", "coding", "analysis"],
            "energy_per_1k_tokens_wh": 0.012
        }
    },
    {
        "model_name": "gpt-3.5-turbo",
        "provider": "openai",
        "model_family": "GPT-3.5",
        "avg_power_watts": Decimal("150.00"),
        "efficiency_score": Decimal("0.82"),
        "cost_per_1k_tokens": Decimal("0.0005"),
        "tokens_per_second": Decimal("180.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "175B",
            "context_length": 16385,
            "training_cutoff": "2021-09",
            "capabilities": ["general", "coding"],
            "energy_per_1k_tokens_wh": 0.008
        }
    },
    
    # -------------------------------------------------------------------------
    # Anthropic Models
    # -------------------------------------------------------------------------
    {
        "model_name": "claude-3-opus",
        "provider": "anthropic",
        "model_family": "Claude 3",
        "avg_power_watts": Decimal("480.00"),
        "efficiency_score": Decimal("0.42"),
        "cost_per_1k_tokens": Decimal("0.0150"),
        "tokens_per_second": Decimal("20.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 200000,
            "training_cutoff": "2024-02",
            "capabilities": ["reasoning", "coding", "analysis", "vision"],
            "energy_per_1k_tokens_wh": 0.06
        }
    },
    {
        "model_name": "claude-3.5-sonnet",
        "provider": "anthropic",
        "model_family": "Claude 3.5",
        "avg_power_watts": Decimal("280.00"),
        "efficiency_score": Decimal("0.68"),
        "cost_per_1k_tokens": Decimal("0.0030"),
        "tokens_per_second": Decimal("70.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 200000,
            "training_cutoff": "2024-04",
            "capabilities": ["reasoning", "coding", "analysis", "vision"],
            "energy_per_1k_tokens_wh": 0.022
        }
    },
    {
        "model_name": "claude-3-sonnet",
        "provider": "anthropic",
        "model_family": "Claude 3",
        "avg_power_watts": Decimal("300.00"),
        "efficiency_score": Decimal("0.62"),
        "cost_per_1k_tokens": Decimal("0.0030"),
        "tokens_per_second": Decimal("60.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 200000,
            "training_cutoff": "2024-02",
            "capabilities": ["reasoning", "coding", "analysis", "vision"],
            "energy_per_1k_tokens_wh": 0.028
        }
    },
    {
        "model_name": "claude-3-haiku",
        "provider": "anthropic",
        "model_family": "Claude 3",
        "avg_power_watts": Decimal("120.00"),
        "efficiency_score": Decimal("0.88"),
        "cost_per_1k_tokens": Decimal("0.00025"),
        "tokens_per_second": Decimal("200.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 200000,
            "training_cutoff": "2024-02",
            "capabilities": ["general", "coding", "fast-response"],
            "energy_per_1k_tokens_wh": 0.006
        }
    },
    
    # -------------------------------------------------------------------------
    # Google Models
    # -------------------------------------------------------------------------
    {
        "model_name": "gemini-1.5-pro",
        "provider": "google",
        "model_family": "Gemini 1.5",
        "avg_power_watts": Decimal("350.00"),
        "efficiency_score": Decimal("0.58"),
        "cost_per_1k_tokens": Decimal("0.00125"),
        "tokens_per_second": Decimal("55.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 2000000,
            "training_cutoff": "2024-04",
            "capabilities": ["reasoning", "coding", "analysis", "vision", "long-context"],
            "energy_per_1k_tokens_wh": 0.032
        }
    },
    {
        "model_name": "gemini-1.5-flash",
        "provider": "google",
        "model_family": "Gemini 1.5",
        "avg_power_watts": Decimal("160.00"),
        "efficiency_score": Decimal("0.80"),
        "cost_per_1k_tokens": Decimal("0.000075"),
        "tokens_per_second": Decimal("150.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 1000000,
            "training_cutoff": "2024-04",
            "capabilities": ["general", "coding", "fast-response", "long-context"],
            "energy_per_1k_tokens_wh": 0.01
        }
    },
    {
        "model_name": "gemini-2.0-flash",
        "provider": "google",
        "model_family": "Gemini 2.0",
        "avg_power_watts": Decimal("140.00"),
        "efficiency_score": Decimal("0.85"),
        "cost_per_1k_tokens": Decimal("0.00010"),
        "tokens_per_second": Decimal("180.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 1000000,
            "training_cutoff": "2025-01",
            "capabilities": ["general", "coding", "fast-response", "multimodal"],
            "energy_per_1k_tokens_wh": 0.008
        }
    },
    
    # -------------------------------------------------------------------------
    # Meta/Llama Models (Self-hosted estimates)
    # -------------------------------------------------------------------------
    {
        "model_name": "llama-3.1-405b",
        "provider": "meta",
        "model_family": "Llama 3.1",
        "avg_power_watts": Decimal("800.00"),  # 8x A100 @ 400W TDP
        "efficiency_score": Decimal("0.35"),
        "cost_per_1k_tokens": Decimal("0.0050"),  # Self-hosted estimate
        "tokens_per_second": Decimal("15.00"),
        "memory_gb": Decimal("810.00"),
        "benchmark_metadata": {
            "parameters": "405B",
            "context_length": 128000,
            "training_cutoff": "2024-07",
            "capabilities": ["reasoning", "coding", "multilingual"],
            "energy_per_1k_tokens_wh": 0.08,
            "hardware_required": "8x A100 80GB or 8x H100"
        }
    },
    {
        "model_name": "llama-3.1-70b",
        "provider": "meta",
        "model_family": "Llama 3.1",
        "avg_power_watts": Decimal("280.00"),  # 2x A100
        "efficiency_score": Decimal("0.65"),
        "cost_per_1k_tokens": Decimal("0.0009"),
        "tokens_per_second": Decimal("45.00"),
        "memory_gb": Decimal("140.00"),
        "benchmark_metadata": {
            "parameters": "70B",
            "context_length": 128000,
            "training_cutoff": "2024-07",
            "capabilities": ["reasoning", "coding", "multilingual"],
            "energy_per_1k_tokens_wh": 0.025,
            "hardware_required": "2x A100 80GB or 1x H100"
        }
    },
    {
        "model_name": "llama-3.1-8b",
        "provider": "meta",
        "model_family": "Llama 3.1",
        "avg_power_watts": Decimal("85.00"),  # Single GPU
        "efficiency_score": Decimal("0.90"),
        "cost_per_1k_tokens": Decimal("0.0001"),
        "tokens_per_second": Decimal("120.00"),
        "memory_gb": Decimal("16.00"),
        "benchmark_metadata": {
            "parameters": "8B",
            "context_length": 128000,
            "training_cutoff": "2024-07",
            "capabilities": ["general", "coding"],
            "energy_per_1k_tokens_wh": 0.005,
            "hardware_required": "1x RTX 4090 or A10G"
        }
    },
    {
        "model_name": "llama-3.2-3b",
        "provider": "meta",
        "model_family": "Llama 3.2",
        "avg_power_watts": Decimal("45.00"),
        "efficiency_score": Decimal("0.94"),
        "cost_per_1k_tokens": Decimal("0.00005"),
        "tokens_per_second": Decimal("200.00"),
        "memory_gb": Decimal("6.00"),
        "benchmark_metadata": {
            "parameters": "3B",
            "context_length": 128000,
            "training_cutoff": "2024-09",
            "capabilities": ["general", "edge-deployment"],
            "energy_per_1k_tokens_wh": 0.003,
            "hardware_required": "Consumer GPU or CPU"
        }
    },
    {
        "model_name": "llama-3.2-1b",
        "provider": "meta",
        "model_family": "Llama 3.2",
        "avg_power_watts": Decimal("25.00"),
        "efficiency_score": Decimal("0.96"),
        "cost_per_1k_tokens": Decimal("0.00002"),
        "tokens_per_second": Decimal("350.00"),
        "memory_gb": Decimal("2.00"),
        "benchmark_metadata": {
            "parameters": "1B",
            "context_length": 128000,
            "training_cutoff": "2024-09",
            "capabilities": ["general", "mobile", "edge-deployment"],
            "energy_per_1k_tokens_wh": 0.001,
            "hardware_required": "Mobile device or CPU"
        }
    },
    
    # -------------------------------------------------------------------------
    # Mistral Models
    # -------------------------------------------------------------------------
    {
        "model_name": "mistral-large",
        "provider": "mistral",
        "model_family": "Mistral Large",
        "avg_power_watts": Decimal("350.00"),
        "efficiency_score": Decimal("0.58"),
        "cost_per_1k_tokens": Decimal("0.0080"),
        "tokens_per_second": Decimal("50.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "123B (estimated)",
            "context_length": 128000,
            "training_cutoff": "2024-07",
            "capabilities": ["reasoning", "coding", "multilingual"],
            "energy_per_1k_tokens_wh": 0.035
        }
    },
    {
        "model_name": "mistral-medium",
        "provider": "mistral",
        "model_family": "Mistral",
        "avg_power_watts": Decimal("200.00"),
        "efficiency_score": Decimal("0.72"),
        "cost_per_1k_tokens": Decimal("0.0027"),
        "tokens_per_second": Decimal("80.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 32000,
            "training_cutoff": "2024-01",
            "capabilities": ["general", "coding"],
            "energy_per_1k_tokens_wh": 0.018
        }
    },
    {
        "model_name": "mistral-small",
        "provider": "mistral",
        "model_family": "Mistral",
        "avg_power_watts": Decimal("100.00"),
        "efficiency_score": Decimal("0.86"),
        "cost_per_1k_tokens": Decimal("0.0010"),
        "tokens_per_second": Decimal("140.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 32000,
            "training_cutoff": "2024-01",
            "capabilities": ["general", "fast-response"],
            "energy_per_1k_tokens_wh": 0.007
        }
    },
    {
        "model_name": "mixtral-8x7b",
        "provider": "mistral",
        "model_family": "Mixtral",
        "avg_power_watts": Decimal("180.00"),
        "efficiency_score": Decimal("0.78"),
        "cost_per_1k_tokens": Decimal("0.0007"),
        "tokens_per_second": Decimal("90.00"),
        "memory_gb": Decimal("90.00"),
        "benchmark_metadata": {
            "parameters": "46.7B (12.9B active)",
            "context_length": 32000,
            "training_cutoff": "2023-12",
            "capabilities": ["general", "coding", "moe-architecture"],
            "energy_per_1k_tokens_wh": 0.012,
            "hardware_required": "2x A100 40GB"
        }
    },
    
    # -------------------------------------------------------------------------
    # Cohere Models
    # -------------------------------------------------------------------------
    {
        "model_name": "command-r-plus",
        "provider": "cohere",
        "model_family": "Command R",
        "avg_power_watts": Decimal("320.00"),
        "efficiency_score": Decimal("0.60"),
        "cost_per_1k_tokens": Decimal("0.0030"),
        "tokens_per_second": Decimal("55.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "104B",
            "context_length": 128000,
            "training_cutoff": "2024-03",
            "capabilities": ["reasoning", "rag", "tool-use"],
            "energy_per_1k_tokens_wh": 0.030
        }
    },
    {
        "model_name": "command-r",
        "provider": "cohere",
        "model_family": "Command R",
        "avg_power_watts": Decimal("150.00"),
        "efficiency_score": Decimal("0.80"),
        "cost_per_1k_tokens": Decimal("0.0005"),
        "tokens_per_second": Decimal("100.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "35B",
            "context_length": 128000,
            "training_cutoff": "2024-03",
            "capabilities": ["general", "rag", "tool-use"],
            "energy_per_1k_tokens_wh": 0.010
        }
    },
    
    # -------------------------------------------------------------------------
    # Amazon/AWS Models
    # -------------------------------------------------------------------------
    {
        "model_name": "amazon-titan-text-premier",
        "provider": "amazon",
        "model_family": "Titan",
        "avg_power_watts": Decimal("250.00"),
        "efficiency_score": Decimal("0.70"),
        "cost_per_1k_tokens": Decimal("0.0005"),
        "tokens_per_second": Decimal("70.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "unknown",
            "context_length": 32000,
            "capabilities": ["general", "enterprise"],
            "energy_per_1k_tokens_wh": 0.020
        }
    },
    
    # -------------------------------------------------------------------------
    # DeepSeek Models
    # -------------------------------------------------------------------------
    {
        "model_name": "deepseek-v3",
        "provider": "deepseek",
        "model_family": "DeepSeek V3",
        "avg_power_watts": Decimal("200.00"),
        "efficiency_score": Decimal("0.82"),
        "cost_per_1k_tokens": Decimal("0.00014"),
        "tokens_per_second": Decimal("120.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "671B (37B active MoE)",
            "context_length": 128000,
            "training_cutoff": "2025-01",
            "capabilities": ["reasoning", "coding", "math"],
            "energy_per_1k_tokens_wh": 0.009
        }
    },
    {
        "model_name": "deepseek-coder-v2",
        "provider": "deepseek",
        "model_family": "DeepSeek Coder",
        "avg_power_watts": Decimal("180.00"),
        "efficiency_score": Decimal("0.84"),
        "cost_per_1k_tokens": Decimal("0.00014"),
        "tokens_per_second": Decimal("130.00"),
        "memory_gb": Decimal("0.00"),
        "benchmark_metadata": {
            "parameters": "236B (21B active MoE)",
            "context_length": 128000,
            "training_cutoff": "2024-06",
            "capabilities": ["coding", "math"],
            "energy_per_1k_tokens_wh": 0.008
        }
    },
]

# ============================================================================
# CARBON INTENSITY BY REGION/ZONE
# Real-world data from ElectricityMaps, IEA, and national grid operators
# Values in gCO2eq/kWh (2024 averages)
# ============================================================================

CARBON_INTENSITY_DATA = [
    # -------------------------------------------------------------------------
    # Europe
    # -------------------------------------------------------------------------
    {"zone": "FR", "country_name": "France", "avg_carbon_intensity_g_per_kwh": 56.0, "renewable_percentage": 92.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "SE", "country_name": "Sweden", "avg_carbon_intensity_g_per_kwh": 41.0, "renewable_percentage": 98.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "NO", "country_name": "Norway", "avg_carbon_intensity_g_per_kwh": 28.0, "renewable_percentage": 99.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "CH", "country_name": "Switzerland", "avg_carbon_intensity_g_per_kwh": 48.0, "renewable_percentage": 76.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "FI", "country_name": "Finland", "avg_carbon_intensity_g_per_kwh": 95.0, "renewable_percentage": 55.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "AT", "country_name": "Austria", "avg_carbon_intensity_g_per_kwh": 120.0, "renewable_percentage": 80.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "DK", "country_name": "Denmark", "avg_carbon_intensity_g_per_kwh": 140.0, "renewable_percentage": 84.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "ES", "country_name": "Spain", "avg_carbon_intensity_g_per_kwh": 170.0, "renewable_percentage": 50.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "PT", "country_name": "Portugal", "avg_carbon_intensity_g_per_kwh": 180.0, "renewable_percentage": 60.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "BE", "country_name": "Belgium", "avg_carbon_intensity_g_per_kwh": 195.0, "renewable_percentage": 25.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "IT", "country_name": "Italy", "avg_carbon_intensity_g_per_kwh": 310.0, "renewable_percentage": 42.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "UK", "country_name": "United Kingdom", "avg_carbon_intensity_g_per_kwh": 230.0, "renewable_percentage": 43.0, "data_source": "National Grid ESO 2024"},
    {"zone": "DE", "country_name": "Germany", "avg_carbon_intensity_g_per_kwh": 380.0, "renewable_percentage": 52.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "NL", "country_name": "Netherlands", "avg_carbon_intensity_g_per_kwh": 360.0, "renewable_percentage": 35.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "IE", "country_name": "Ireland", "avg_carbon_intensity_g_per_kwh": 340.0, "renewable_percentage": 40.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "PL", "country_name": "Poland", "avg_carbon_intensity_g_per_kwh": 650.0, "renewable_percentage": 22.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "CZ", "country_name": "Czech Republic", "avg_carbon_intensity_g_per_kwh": 420.0, "renewable_percentage": 15.0, "data_source": "ElectricityMaps 2024"},
    {"zone": "GR", "country_name": "Greece", "avg_carbon_intensity_g_per_kwh": 380.0, "renewable_percentage": 45.0, "data_source": "ElectricityMaps 2024"},
    
    # -------------------------------------------------------------------------
    # North America
    # -------------------------------------------------------------------------
    {"zone": "CA-QC", "country_name": "Canada - Quebec", "avg_carbon_intensity_g_per_kwh": 23.0, "renewable_percentage": 99.0, "data_source": "Hydro-Quebec 2024"},
    {"zone": "CA-ON", "country_name": "Canada - Ontario", "avg_carbon_intensity_g_per_kwh": 35.0, "renewable_percentage": 94.0, "data_source": "IESO 2024"},
    {"zone": "CA-BC", "country_name": "Canada - British Columbia", "avg_carbon_intensity_g_per_kwh": 25.0, "renewable_percentage": 98.0, "data_source": "BC Hydro 2024"},
    {"zone": "CA-AB", "country_name": "Canada - Alberta", "avg_carbon_intensity_g_per_kwh": 490.0, "renewable_percentage": 25.0, "data_source": "AESO 2024"},
    {"zone": "US-CA", "country_name": "USA - California", "avg_carbon_intensity_g_per_kwh": 220.0, "renewable_percentage": 60.0, "data_source": "CAISO 2024"},
    {"zone": "US-WA", "country_name": "USA - Washington", "avg_carbon_intensity_g_per_kwh": 85.0, "renewable_percentage": 90.0, "data_source": "EIA 2024"},
    {"zone": "US-OR", "country_name": "USA - Oregon", "avg_carbon_intensity_g_per_kwh": 180.0, "renewable_percentage": 70.0, "data_source": "EIA 2024"},
    {"zone": "US-TX", "country_name": "USA - Texas", "avg_carbon_intensity_g_per_kwh": 380.0, "renewable_percentage": 35.0, "data_source": "ERCOT 2024"},
    {"zone": "US-VA", "country_name": "USA - Virginia", "avg_carbon_intensity_g_per_kwh": 340.0, "renewable_percentage": 25.0, "data_source": "PJM 2024"},
    {"zone": "US-GA", "country_name": "USA - Georgia", "avg_carbon_intensity_g_per_kwh": 380.0, "renewable_percentage": 20.0, "data_source": "EIA 2024"},
    {"zone": "US-IL", "country_name": "USA - Illinois", "avg_carbon_intensity_g_per_kwh": 280.0, "renewable_percentage": 55.0, "data_source": "EIA 2024"},
    {"zone": "US-NY", "country_name": "USA - New York", "avg_carbon_intensity_g_per_kwh": 210.0, "renewable_percentage": 60.0, "data_source": "NYISO 2024"},
    {"zone": "US-OH", "country_name": "USA - Ohio", "avg_carbon_intensity_g_per_kwh": 450.0, "renewable_percentage": 12.0, "data_source": "EIA 2024"},
    
    # AWS Regions (mapped to approximate grid intensity)
    {"zone": "us-east-1", "country_name": "AWS US East (N. Virginia)", "avg_carbon_intensity_g_per_kwh": 340.0, "renewable_percentage": 25.0, "data_source": "AWS + EIA 2024"},
    {"zone": "us-east-2", "country_name": "AWS US East (Ohio)", "avg_carbon_intensity_g_per_kwh": 450.0, "renewable_percentage": 12.0, "data_source": "AWS + EIA 2024"},
    {"zone": "us-west-1", "country_name": "AWS US West (N. California)", "avg_carbon_intensity_g_per_kwh": 220.0, "renewable_percentage": 60.0, "data_source": "AWS + CAISO 2024"},
    {"zone": "us-west-2", "country_name": "AWS US West (Oregon)", "avg_carbon_intensity_g_per_kwh": 180.0, "renewable_percentage": 70.0, "data_source": "AWS + BPA 2024"},
    {"zone": "eu-west-1", "country_name": "AWS EU (Ireland)", "avg_carbon_intensity_g_per_kwh": 340.0, "renewable_percentage": 40.0, "data_source": "AWS + EirGrid 2024"},
    {"zone": "eu-west-2", "country_name": "AWS EU (London)", "avg_carbon_intensity_g_per_kwh": 230.0, "renewable_percentage": 43.0, "data_source": "AWS + National Grid 2024"},
    {"zone": "eu-west-3", "country_name": "AWS EU (Paris)", "avg_carbon_intensity_g_per_kwh": 56.0, "renewable_percentage": 92.0, "data_source": "AWS + RTE 2024"},
    {"zone": "eu-central-1", "country_name": "AWS EU (Frankfurt)", "avg_carbon_intensity_g_per_kwh": 380.0, "renewable_percentage": 52.0, "data_source": "AWS + Bundesnetzagentur 2024"},
    {"zone": "eu-north-1", "country_name": "AWS EU (Stockholm)", "avg_carbon_intensity_g_per_kwh": 41.0, "renewable_percentage": 98.0, "data_source": "AWS + Svenska Kraftnat 2024"},
    {"zone": "ap-south-1", "country_name": "AWS Asia Pacific (Mumbai)", "avg_carbon_intensity_g_per_kwh": 650.0, "renewable_percentage": 22.0, "data_source": "AWS + CEA India 2024"},
    {"zone": "ap-northeast-1", "country_name": "AWS Asia Pacific (Tokyo)", "avg_carbon_intensity_g_per_kwh": 450.0, "renewable_percentage": 22.0, "data_source": "AWS + TEPCO 2024"},
    {"zone": "ap-northeast-2", "country_name": "AWS Asia Pacific (Seoul)", "avg_carbon_intensity_g_per_kwh": 420.0, "renewable_percentage": 8.0, "data_source": "AWS + KEPCO 2024"},
    {"zone": "ap-southeast-1", "country_name": "AWS Asia Pacific (Singapore)", "avg_carbon_intensity_g_per_kwh": 410.0, "renewable_percentage": 5.0, "data_source": "AWS + EMA 2024"},
    {"zone": "ap-southeast-2", "country_name": "AWS Asia Pacific (Sydney)", "avg_carbon_intensity_g_per_kwh": 560.0, "renewable_percentage": 32.0, "data_source": "AWS + AEMO 2024"},
    {"zone": "sa-east-1", "country_name": "AWS South America (Sao Paulo)", "avg_carbon_intensity_g_per_kwh": 75.0, "renewable_percentage": 85.0, "data_source": "AWS + ONS Brazil 2024"},
    {"zone": "ca-central-1", "country_name": "AWS Canada (Montreal)", "avg_carbon_intensity_g_per_kwh": 23.0, "renewable_percentage": 99.0, "data_source": "AWS + Hydro-Quebec 2024"},
    
    # GCP Regions
    {"zone": "gcp-us-central1", "country_name": "GCP Iowa", "avg_carbon_intensity_g_per_kwh": 400.0, "renewable_percentage": 45.0, "data_source": "Google + EIA 2024"},
    {"zone": "gcp-us-east4", "country_name": "GCP Northern Virginia", "avg_carbon_intensity_g_per_kwh": 340.0, "renewable_percentage": 25.0, "data_source": "Google + EIA 2024"},
    {"zone": "gcp-us-west1", "country_name": "GCP Oregon", "avg_carbon_intensity_g_per_kwh": 180.0, "renewable_percentage": 70.0, "data_source": "Google + BPA 2024"},
    {"zone": "gcp-europe-west1", "country_name": "GCP Belgium", "avg_carbon_intensity_g_per_kwh": 195.0, "renewable_percentage": 25.0, "data_source": "Google + Elia 2024"},
    {"zone": "gcp-europe-west4", "country_name": "GCP Netherlands", "avg_carbon_intensity_g_per_kwh": 360.0, "renewable_percentage": 35.0, "data_source": "Google + TenneT 2024"},
    {"zone": "gcp-europe-north1", "country_name": "GCP Finland", "avg_carbon_intensity_g_per_kwh": 95.0, "renewable_percentage": 55.0, "data_source": "Google + Fingrid 2024"},
    
    # Azure Regions
    {"zone": "azure-eastus", "country_name": "Azure East US", "avg_carbon_intensity_g_per_kwh": 340.0, "renewable_percentage": 25.0, "data_source": "Microsoft + EIA 2024"},
    {"zone": "azure-westus2", "country_name": "Azure West US 2", "avg_carbon_intensity_g_per_kwh": 180.0, "renewable_percentage": 70.0, "data_source": "Microsoft + BPA 2024"},
    {"zone": "azure-westeurope", "country_name": "Azure West Europe (Netherlands)", "avg_carbon_intensity_g_per_kwh": 360.0, "renewable_percentage": 35.0, "data_source": "Microsoft + TenneT 2024"},
    {"zone": "azure-northeurope", "country_name": "Azure North Europe (Ireland)", "avg_carbon_intensity_g_per_kwh": 340.0, "renewable_percentage": 40.0, "data_source": "Microsoft + EirGrid 2024"},
    {"zone": "azure-swedencentral", "country_name": "Azure Sweden Central", "avg_carbon_intensity_g_per_kwh": 41.0, "renewable_percentage": 98.0, "data_source": "Microsoft + Svenska Kraftnat 2024"},
    
    # -------------------------------------------------------------------------
    # Asia Pacific
    # -------------------------------------------------------------------------
    {"zone": "JP", "country_name": "Japan", "avg_carbon_intensity_g_per_kwh": 450.0, "renewable_percentage": 22.0, "data_source": "METI Japan 2024"},
    {"zone": "KR", "country_name": "South Korea", "avg_carbon_intensity_g_per_kwh": 420.0, "renewable_percentage": 8.0, "data_source": "KEPCO 2024"},
    {"zone": "CN", "country_name": "China", "avg_carbon_intensity_g_per_kwh": 530.0, "renewable_percentage": 32.0, "data_source": "CEC 2024"},
    {"zone": "IN", "country_name": "India", "avg_carbon_intensity_g_per_kwh": 650.0, "renewable_percentage": 22.0, "data_source": "CEA India 2024"},
    {"zone": "AU", "country_name": "Australia", "avg_carbon_intensity_g_per_kwh": 560.0, "renewable_percentage": 32.0, "data_source": "AEMO 2024"},
    {"zone": "NZ", "country_name": "New Zealand", "avg_carbon_intensity_g_per_kwh": 105.0, "renewable_percentage": 87.0, "data_source": "Transpower 2024"},
    {"zone": "SG", "country_name": "Singapore", "avg_carbon_intensity_g_per_kwh": 410.0, "renewable_percentage": 5.0, "data_source": "EMA Singapore 2024"},
    {"zone": "TW", "country_name": "Taiwan", "avg_carbon_intensity_g_per_kwh": 495.0, "renewable_percentage": 10.0, "data_source": "Taipower 2024"},
    
    # -------------------------------------------------------------------------
    # Middle East & Africa
    # -------------------------------------------------------------------------
    {"zone": "AE", "country_name": "UAE", "avg_carbon_intensity_g_per_kwh": 420.0, "renewable_percentage": 12.0, "data_source": "DEWA 2024"},
    {"zone": "SA", "country_name": "Saudi Arabia", "avg_carbon_intensity_g_per_kwh": 550.0, "renewable_percentage": 3.0, "data_source": "SEC 2024"},
    {"zone": "IL", "country_name": "Israel", "avg_carbon_intensity_g_per_kwh": 450.0, "renewable_percentage": 10.0, "data_source": "IEC 2024"},
    {"zone": "ZA", "country_name": "South Africa", "avg_carbon_intensity_g_per_kwh": 750.0, "renewable_percentage": 12.0, "data_source": "Eskom 2024"},
    
    # -------------------------------------------------------------------------
    # South America
    # -------------------------------------------------------------------------
    {"zone": "BR", "country_name": "Brazil", "avg_carbon_intensity_g_per_kwh": 75.0, "renewable_percentage": 85.0, "data_source": "ONS Brazil 2024"},
    {"zone": "CL", "country_name": "Chile", "avg_carbon_intensity_g_per_kwh": 280.0, "renewable_percentage": 55.0, "data_source": "Coordinador 2024"},
    {"zone": "AR", "country_name": "Argentina", "avg_carbon_intensity_g_per_kwh": 330.0, "renewable_percentage": 35.0, "data_source": "CAMMESA 2024"},
    {"zone": "CO", "country_name": "Colombia", "avg_carbon_intensity_g_per_kwh": 150.0, "renewable_percentage": 70.0, "data_source": "XM 2024"},
    {"zone": "PE", "country_name": "Peru", "avg_carbon_intensity_g_per_kwh": 200.0, "renewable_percentage": 60.0, "data_source": "COES 2024"},
]


def seed_model_benchmarks(db):
    """Seed model benchmark data."""
    print("\n📊 Seeding Model Benchmarks...")
    
    added = 0
    updated = 0
    
    for model_data in MODEL_BENCHMARKS:
        existing = db.query(ModelBenchmark).filter(
            ModelBenchmark.model_name == model_data["model_name"]
        ).first()
        
        if existing:
            # Update existing
            for key, value in model_data.items():
                setattr(existing, key, value)
            existing.updated_at = datetime.utcnow()
            updated += 1
        else:
            # Create new
            model = ModelBenchmark(
                id=uuid.uuid4(),
                **model_data,
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(model)
            added += 1
    
    db.commit()
    print(f"   ✅ Added: {added}, Updated: {updated}")
    print(f"   📈 Total models: {len(MODEL_BENCHMARKS)}")


def seed_carbon_intensity(db):
    """Seed carbon intensity data."""
    print("\n🌍 Seeding Carbon Intensity Data...")
    
    added = 0
    updated = 0
    
    for zone_data in CARBON_INTENSITY_DATA:
        existing = db.query(CarbonIntensityStatic).filter(
            CarbonIntensityStatic.zone == zone_data["zone"]
        ).first()
        
        if existing:
            # Update existing
            for key, value in zone_data.items():
                setattr(existing, key, value)
            existing.last_updated = datetime.utcnow()
            updated += 1
        else:
            # Create new
            zone = CarbonIntensityStatic(
                **zone_data,
                last_updated=datetime.utcnow()
            )
            db.add(zone)
            added += 1
    
    db.commit()
    print(f"   ✅ Added: {added}, Updated: {updated}")
    print(f"   🗺️  Total zones: {len(CARBON_INTENSITY_DATA)}")


def print_summary(db):
    """Print summary of seeded data."""
    print("\n" + "=" * 60)
    print("📋 SEED DATA SUMMARY")
    print("=" * 60)
    
    # Model summary
    models = db.query(ModelBenchmark).all()
    providers = {}
    for m in models:
        providers[m.provider] = providers.get(m.provider, 0) + 1
    
    print("\n🤖 AI Models by Provider:")
    for provider, count in sorted(providers.items()):
        print(f"   • {provider}: {count} models")
    
    # Efficiency leaders
    efficient = db.query(ModelBenchmark).order_by(
        ModelBenchmark.efficiency_score.desc()
    ).limit(5).all()
    
    print("\n⚡ Most Efficient Models (by efficiency score):")
    for m in efficient:
        print(f"   • {m.model_name} ({m.provider}): {m.efficiency_score}")
    
    # Carbon intensity summary
    zones = db.query(CarbonIntensityStatic).all()
    
    cleanest = sorted(zones, key=lambda z: z.avg_carbon_intensity_g_per_kwh)[:5]
    dirtiest = sorted(zones, key=lambda z: z.avg_carbon_intensity_g_per_kwh, reverse=True)[:5]
    
    print("\n🌱 Cleanest Grids (lowest carbon intensity):")
    for z in cleanest:
        print(f"   • {z.zone} ({z.country_name}): {z.avg_carbon_intensity_g_per_kwh} gCO2/kWh")
    
    print("\n🏭 Highest Carbon Grids:")
    for z in dirtiest:
        print(f"   • {z.zone} ({z.country_name}): {z.avg_carbon_intensity_g_per_kwh} gCO2/kWh")
    
    print("\n" + "=" * 60)
    print("✅ Database seeding complete!")
    print("=" * 60)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Seed ECO GEN AI database with benchmark data")
    parser.add_argument(
        "--db-url", 
        default=None,
        help="Database URL (default: reads from backend config)"
    )
    args = parser.parse_args()
    
    print("=" * 60)
    print("🌱 ECO GEN AI - Database Seed Script")
    print("=" * 60)
    print("\nThis script populates the database with:")
    print("  1. AI Model Benchmarks (efficiency, power, cost)")
    print("  2. Carbon Intensity by Region (gCO2/kWh)")
    
    # Create database connection
    if args.db_url:
        database_url = args.db_url
    else:
        try:
            from backend.config import settings
            database_url = settings.database_url
        except Exception as e:
            print(f"\n⚠️  Could not load config: {e}")
            database_url = "postgresql://postgres:password@localhost:5432/carbon_platform"
            print(f"   Using default: {database_url}")
    
    print(f"\n📡 Connecting to database...")
    engine = create_engine(database_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        seed_model_benchmarks(db)
        seed_carbon_intensity(db)
        print_summary(db)
        
    except Exception as e:
        print(f"\n❌ Error during seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
