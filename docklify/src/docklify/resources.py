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

    def analyze(
        self,
        app_type: str = "web_api",
        expected_rps: int = 100,
        memory_profile: bool = False,
    ) -> ResourceRecommendation:
        """Analyze and recommend optimal resources."""
        if app_type not in self.APP_PROFILES:
            app_type = "web_api"
        
        profile = self.APP_PROFILES[app_type]
        
        # Calculate CPU
        cpu = profile["base_cpu"] + (expected_rps * profile["per_rps_cpu"])
        cpu = max(0.25, min(cpu, 4.0))  # Clamp between 0.25 and 4 cores
        
        # Calculate memory
        memory = profile["base_memory"] + (expected_rps * profile["per_rps_memory"])
        memory = max(256, min(memory, 8192))  # Clamp between 256MB and 8GB
        
        # Calculate replicas
        if expected_rps <= 100:
            replicas = 1
        elif expected_rps <= 500:
            replicas = 2
        elif expected_rps <= 1000:
            replicas = 3
        else:
            replicas = min(10, expected_rps // 300)
        
        # Format memory string
        if memory >= 1024:
            memory_str = f"{memory / 1024:.1f}G"
        else:
            memory_str = f"{int(memory)}M"
        
        reasoning = (
            f"Based on {app_type} profile with {expected_rps} RPS: "
            f"CPU scaled from base {profile['base_cpu']}, "
            f"memory from base {profile['base_memory']}MB"
        )
        
        return ResourceRecommendation(
            cpu=str(cpu),
            memory=memory_str,
            replicas=replicas,
            reasoning=reasoning,
        )
    
    def calculate_for_load(
        self,
        current_cpu: float,
        current_memory: int,
        target_rps: int,
        current_rps: int = 100,
    ) -> ResourceRecommendation:
        """Calculate resources needed for target load."""
        scale_factor = target_rps / max(current_rps, 1)
        
        new_cpu = current_cpu * scale_factor
        new_memory = current_memory * scale_factor
        
        # Determine if scaling out is better
        if new_cpu > 4 or new_memory > 8192:
            replicas = max(2, int(scale_factor))
            new_cpu = current_cpu
            new_memory = current_memory
        else:
            replicas = 1
        
        memory_str = f"{new_memory / 1024:.1f}G" if new_memory >= 1024 else f"{int(new_memory)}M"
        
        return ResourceRecommendation(
            cpu=f"{new_cpu:.2f}",
            memory=memory_str,
            replicas=replicas,
            reasoning=f"Scaled {scale_factor:.1f}x from current load",
        )
    
    def optimize_for_cost(
        self,
        current: ResourceRecommendation,
        utilization_percent: float = 50,
    ) -> ResourceRecommendation:
        """Optimize resources based on actual utilization."""
        if utilization_percent < 30:
            # Under-utilized, can reduce
            scale = 0.7
            reasoning = "Resources under-utilized, recommending reduction"
        elif utilization_percent > 80:
            # Over-utilized, need more
            scale = 1.3
            reasoning = "Resources over-utilized, recommending increase"
        else:
            scale = 1.0
            reasoning = "Resource utilization is optimal"
        
        cpu = float(current.cpu) * scale
        
        # Parse memory
        mem_str = current.memory
        if mem_str.endswith("G"):
            memory = float(mem_str[:-1]) * 1024
        else:
            memory = float(mem_str[:-1])
        memory *= scale
        
        memory_str = f"{memory / 1024:.1f}G" if memory >= 1024 else f"{int(memory)}M"
        
        return ResourceRecommendation(
            cpu=f"{cpu:.2f}",
            memory=memory_str,
            replicas=current.replicas,
            reasoning=reasoning,
        )
