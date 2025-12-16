"""Resource Calculator for container optimization."""

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class ResourceRecommendation:
    """Resource recommendations for containers."""
    cpu: str
    memory: str
    replicas: int
    reasoning: str = ""


class ResourceCalculator:
    """Calculates optimal resource allocations for containers."""
    
    APP_PROFILES = {
        "web_api": {"base_cpu": 0.25, "base_memory": 256, "per_rps_cpu": 0.001, "per_rps_memory": 0.5},
        "worker": {"base_cpu": 0.5, "base_memory": 512, "per_rps_cpu": 0, "per_rps_memory": 0},
        "database": {"base_cpu": 1.0, "base_memory": 1024, "per_rps_cpu": 0.002, "per_rps_memory": 2},
        "cache": {"base_cpu": 0.25, "base_memory": 512, "per_rps_cpu": 0.0005, "per_rps_memory": 1},
    }
    
    def __init__(self):
        self._analysis_results: dict[str, Any] = {}
