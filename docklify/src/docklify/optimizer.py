"""Build Optimizer for Docker images."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
import re


@dataclass
class BuildIssue:
    """Represents a build optimization issue."""
    severity: str  # "warning", "error", "info"
    category: str  # "caching", "size", "security", "performance"
    message: str
    line_number: Optional[int] = None
    suggestion: str = ""
    auto_fixable: bool = False


@dataclass
class BuildAnalysis:
    """Results of build analysis."""
    issues: list[BuildIssue] = field(default_factory=list)
    estimated_size_mb: float = 0.0
    layer_count: int = 0
    cache_efficiency: float = 0.0
    security_score: int = 100


class BuildOptimizer:
    """Analyzes and optimizes Docker builds."""
    
    OPTIMIZATION_RULES = [
        {
            "pattern": r"^RUN apt-get update\s*$",
            "category": "caching",
            "message": "apt-get update should be combined with install",
            "suggestion": "Combine: RUN apt-get update && apt-get install -y <packages> && rm -rf /var/lib/apt/lists/*",
            "auto_fixable": True,
        },
        {
            "pattern": r"^COPY \. ",
            "category": "caching",
            "message": "Copying entire context early breaks cache",
            "suggestion": "Copy dependency files first, install deps, then copy source",
            "auto_fixable": False,
        },
        {
            "pattern": r"^RUN pip install (?!--no-cache-dir)",
            "category": "size",
            "message": "pip install without --no-cache-dir increases image size",
            "suggestion": "Use: RUN pip install --no-cache-dir <packages>",
            "auto_fixable": True,
        },
        {
            "pattern": r"^USER root",
            "category": "security",
            "message": "Running as root is a security risk",
            "suggestion": "Create and switch to non-root user",
            "auto_fixable": False,
        },
        {
            "pattern": r"ENV.*PASSWORD|SECRET|KEY.*=",
            "category": "security",
            "message": "Secrets should not be hardcoded in Dockerfile",
            "suggestion": "Use build args or runtime environment variables",
            "auto_fixable": False,
        },
        {
            "pattern": r"^FROM .+:latest",
            "category": "reliability",
            "message": "Using 'latest' tag can cause unpredictable builds",
            "suggestion": "Pin to specific version (e.g., python:3.11-slim)",
            "auto_fixable": False,
        },
    ]
    
    def __init__(self, dockerfile_path: Optional[Path] = None):
        self.dockerfile_path = dockerfile_path or Path("Dockerfile")
        self.dockerfile_content: str = ""
        self.analysis: Optional[BuildAnalysis] = None
    
    def load_dockerfile(self, content: Optional[str] = None) -> None:
        """Load Dockerfile content."""
        if content:
            self.dockerfile_content = content
        elif self.dockerfile_path.exists():
            self.dockerfile_content = self.dockerfile_path.read_text()
        else:
            raise FileNotFoundError(f"Dockerfile not found: {self.dockerfile_path}")
    
    def analyze_build_logs(self, logs: Optional[str] = None) -> BuildAnalysis:
        """Analyze build logs for optimization opportunities."""
        analysis = BuildAnalysis()
        
        if logs:
            # Parse build time per layer
            layer_times = re.findall(r"Step \d+/\d+ :.*?(\d+\.\d+)s", logs)
            if layer_times:
                slow_layers = [float(t) for t in layer_times if float(t) > 10]
                if slow_layers:
                    analysis.issues.append(BuildIssue(
                        severity="warning",
                        category="performance",
                        message=f"Found {len(slow_layers)} slow layers (>10s)",
                        suggestion="Consider combining commands or using build cache",
                    ))
        
        return analysis
    
    def analyze_dockerfile(self) -> BuildAnalysis:
        """Analyze Dockerfile for optimization opportunities."""
        if not self.dockerfile_content:
            self.load_dockerfile()
        
        analysis = BuildAnalysis()
        lines = self.dockerfile_content.splitlines()
        
        for i, line in 