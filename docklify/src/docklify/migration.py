"""Migration Assistant for Docker configurations."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
import re


@dataclass
class MigrationReport:
    """Report of migration analysis."""
    source_files: list[str] = field(default_factory=list)
    issues_found: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    estimated_size_reduction: float = 0.0


class MigrationAssistant:
    """Assists with migrating existing Docker setups to optimized versions."""
    
    def __init__(self):
        self.report: Optional[MigrationReport] = None
    
    def analyze(self, input_path: str) -> MigrationReport:
        """Analyze existing Docker setup."""
        path = Path(input_path)
        report = MigrationReport()
        
        if path.is_dir():
            for f in path.rglob("Dockerfile*"):
                report.source_files.append(str(f))
            for f in path.rglob(