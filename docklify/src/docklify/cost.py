"""Cost Advisor for cloud deployments."""

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class CostEstimate:
    """Cost estimation result."""
    provider: str
    monthly_cost: float
    currency: str = "USD"
    breakdown: dict[str, float] = None
    
    def __post_init__(self):
        if self.breakdown is None:
            self.breakdown = {}


@dataclass
class SavingsRecommendation:
    """Cost savings recommendation."""
    current_cost: float
    recommended_cost: float
    savings_percent: float
    recommendation: str
    changes: list[str] = None
    
    def __post_init__(self):
        if self.changes is None:
            self.changes = []


class CostAdvisor:
    """Analyzes and optimizes cloud deployment costs."""
    
    PRICING = {
        "aws_ec2_small": {"hourly": 0.023, "monthly": 16.56},
        "aws_ec2_medium": {"hourly": 0.046, "monthly": 33.12},
        "aws_ec2_large": {"hourly": 0.092, "monthly": 66.24},
        "aws_fargate": {"hourly": 0.04, "monthly": 28.80},
        "aws_fargate_spot": {"hourly": 0.012, "monthly": 8.64},
        "gcp_cloud_run": {"hourly": 0.024, "monthly": 17.28},
    }

    def __init__(self):
        self._current_setup: Optional[str] = None
        self._analysis: dict[str, Any] = {}
    
    def estimate(
        self,
        provider: str,
        cpu: float = 1.0,
        memory_gb: float = 1.0,
        replicas: int = 1,
        hours_per_month: int = 720,
    ) -> CostEstimate:
        """Estimate monthly cost for a deployment."""
        base_price = self.PRICING.get(provider, {}).get("hourly", 0.05)
        
        # Adjust for resources
        resource_multiplier = (cpu / 1.0) * (memory_gb / 1.0)
        hourly_cost = base_price * resource_multiplier * replicas
        monthly_cost = hourly_cost * hours_per_month
        
        return CostEstimate(
            provider=provider,
            monthly_cost=round(monthly_cost, 2),
            breakdown={
                "compute": round(monthly_cost * 0.7, 2),
                "network": round(monthly_cost * 0.2, 2),
                "storage": round(monthly_cost * 0.1, 2),
            },
        )
    
    def analyze(
        self,
        current_setup: str,
        suggestion: Optional[str] = None,
    ) -> SavingsRecommendation:
        """Analyze current setup and suggest cost savings."""
        current_pricing = self.PRICING.get(current_setup, {})
        current_monthly = current_pricing.get("monthly", 100)
        
        # Find cheaper alternatives
        alternatives = []
        for provider, pricing in self.PRICING.items():
            if pricing["monthly"] < current_monthly:
                alternatives.append((provider, pricing["monthly"]))
        
        if suggestion and suggestion in self.PRICING:
            recommended = suggestion
            recommended_cost = self.PRICING[suggestion]["monthly"]
        elif alternatives:
            alternatives.sort(key=lambda x: x[1])
            recommended, recommended_cost = alternatives[0]
        else:
            recommended = current_setup
            recommended_cost = current_monthly
        
        savings = ((current_monthly - recommended_cost) / current_monthly) * 100
        
        changes = []
        if "spot" in recommended:
            changes.append("Switch to spot/preemptible instances")
        if "fargate" in recommended:
            changes.append("Use serverless containers")
        if recommended != current_setup:
            changes.append(f"Migrate from {current_setup} to {recommended}")
        
        return SavingsRecommendation(
            current_cost=current_monthly,
            recommended_cost=recommended_cost,
            savings_percent=round(savings, 1),
            recommendation=f"Switch to {recommended}" if savings > 0 else "Current setup is optimal",
            changes=changes,
        )
    
    def compare_providers(
        self,
        cpu: float = 1.0,
        memory_gb: float = 1.0,
        replicas: int = 1,
    ) -> list[CostEstimate]:
        """Compare costs across all providers."""
        estimates = []
        for provider in self.PRICING:
            estimate = self.estimate(provider, cpu, memory_gb, replicas)
            estimates.append(estimate)
        
        estimates.sort(key=lambda x: x.monthly_cost)
        return estimates
