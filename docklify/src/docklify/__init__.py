"""
Docklify - Docker Deployment Automation

Simplify Docker workflows with intelligent defaults and automation.
"""

__version__ = "0.1.0"
__author__ = "Docklify Team"

from docklify.generator import DockerGenerator
from docklify.environment import EnvironmentBuilder
from docklify.optimizer import BuildOptimizer
from docklify.deploy import DeployManager
from docklify.secrets import SecretVault
from docklify.resources import ResourceCalculator
from docklify.migration import MigrationAssistant
from docklify.simulator import LocalSimulator
from docklify.cost import CostAdvisor

__all__ = [
    "DockerGenerator",
    "EnvironmentBuilder",
    "BuildOptimizer",
    "DeployManager",
    "SecretVault",
    "ResourceCalculator",
    "MigrationAssistant",
    "LocalSimulator",
    "CostAdvisor",
]
