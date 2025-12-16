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
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            
            for rule in self.OPTIMIZATION_RULES:
                if re.match(rule["pattern"], line, re.IGNORECASE):
                    analysis.issues.append(BuildIssue(
                        severity="warning",
                        category=rule["category"],
                        message=rule["message"],
                        line_number=i,
                        suggestion=rule["suggestion"],
                        auto_fixable=rule.get("auto_fixable", False),
                    ))
        
        # Count layers
        analysis.layer_count = sum(
            1 for line in lines 
            if line.strip().upper().startswith(("RUN", "COPY", "ADD"))
        )
        
        # Check for multi-stage build
        from_count = sum(1 for line in lines if line.strip().upper().startswith("FROM"))
        if from_count == 1 and analysis.layer_count > 5:
            analysis.issues.append(BuildIssue(
                severity="info",
                category="size",
                message="Consider using multi-stage build to reduce image size",
                suggestion="Separate build dependencies from runtime",
            ))
        
        # Calculate cache efficiency estimate
        copy_before_run = False
        for line in lines:
            if line.strip().upper().startswith("COPY ."):
                copy_before_run = True
            if copy_before_run and line.strip().upper().startswith("RUN"):
                analysis.cache_efficiency = 0.3
                break
        else:
            analysis.cache_efficiency = 0.8
        
        self.analysis = analysis
        return analysis
    
    def suggest_improvements(self) -> list[dict[str, Any]]:
        """Get list of suggested improvements."""
        if not self.analysis:
            self.analyze_dockerfile()
        
        suggestions = []
        for issue in self.analysis.issues:
            suggestions.append({
                "category": issue.category,
                "severity": issue.severity,
                "issue": issue.message,
                "fix": issue.suggestion,
                "line": issue.line_number,
                "auto_fixable": issue.auto_fixable,
            })
        
        return suggestions
    
    def auto_fix(self) -> str:
        """Apply automatic fixes to Dockerfile."""
        if not self.dockerfile_content:
            self.load_dockerfile()
        
        content = self.dockerfile_content
        
        # Fix: Add --no-cache-dir to pip install
        content = re.sub(
            r"(RUN pip install)(?! --no-cache-dir)",
            r"\1 --no-cache-dir",
            content
        )
        
        # Fix: Combine apt-get update with install
        content = re.sub(
            r"RUN apt-get update\s*\n\s*RUN apt-get install",
            "RUN apt-get update && apt-get install",
            content
        )
        
        # Fix: Add cleanup after apt-get
        content = re.sub(
            r"(RUN apt-get.*install.*?)(\n(?!.*rm -rf))",
            r"\1 && rm -rf /var/lib/apt/lists/*\2",
            content
        )
        
        return content
    
    def estimate_image_size(self) -> dict[str, Any]:
        """Estimate final image size based on Dockerfile analysis."""
        if not self.dockerfile_content:
            self.load_dockerfile()
        
        base_sizes = {
            "python:3.11": 920,
            "python:3.11-slim": 130,
            "python:3.11-alpine": 50,
            "node:20": 1100,
            "node:20-slim": 200,
            "node:20-alpine": 130,
        }
        
        # Find base image
        match = re.search(r"FROM\s+(\S+)", self.dockerfile_content)
        base_image = match.group(1) if match else "unknown"
        
        base_size = base_sizes.get(base_image, 500)
        
        # Estimate additions
        pip_installs = len(re.findall(r"pip install", self.dockerfile_content))
        npm_installs = len(re.findall(r"npm install|npm ci", self.dockerfile_content))
        copy_commands = len(re.findall(r"^COPY", self.dockerfile_content, re.MULTILINE))
        
        estimated_deps = pip_installs * 50 + npm_installs * 100
        estimated_code = copy_commands * 10
        
        return {
            "base_image": base_image,
            "base_size_mb": base_size,
            "estimated_deps_mb": estimated_deps,
            "estimated_code_mb": estimated_code,
            "total_estimated_mb": base_size + estimated_deps + estimated_code,
        }
