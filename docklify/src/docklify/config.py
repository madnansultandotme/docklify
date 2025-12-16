"""Configuration management for Docklify."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
import yaml


@dataclass
class ResourceConfig:
    """Resource configuration for containers."""
    cpu: str = "0.5"
    memory: str = "512M"


@dataclass
class AutoScaleConfig:
    """Auto-scaling configuration."""
    min_replicas: int = 1
    max_replicas: int = 10
    cpu_threshold: int = 70


@dataclass
class EnvironmentConfig:
    """Environment-specific configuration."""
    replicas: int = 1
    resources: ResourceConfig = field(default_factory=ResourceConfig)
    volumes: list[str] = field(default_factory=list)
    auto_scale: Optional[AutoScaleConfig] = None


@dataclass
class DockerConfig:
    """Docker-specific configuration."""
    base_image: str = "python:3.11-slim"
    multi_stage: bool = True
    user: str = "appuser"


@dataclass
class MonitoringConfig:
    """Monitoring configuration."""
    health_check: str = "/health"
    metrics: str = "prometheus"
    alerts: list[str] = field(default_factory=lambda: ["high_cpu", "container_restarts"])


@dataclass
class ProviderConfig:
    """Cloud provider configuration."""
    name: str = ""
    region: str = ""
    cluster: Optional[str] = None


@dataclass
class DeploymentConfig:
    """Deployment configuration."""
    providers: list[ProviderConfig] = field(default_factory=list)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)


@dataclass
class ProjectConfig:
    """Main project configuration."""
    name: str = "app"
    type: str = "python"
    port: int = 8000
    docker: DockerConfig = field(default_factory=DockerConfig)
    environments: dict[str, EnvironmentConfig] = field(default_factory=dict)
    deployment: DeploymentConfig = field(default_factory=DeploymentConfig)


class ConfigManager:
    """Manages Docklify configuration."""
    
    DEFAULT_CONFIG_FILE = "docklify.yaml"
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path(self.DEFAULT_CONFIG_FILE)
        self._config: Optional[ProjectConfig] = None
    
    def load(self) -> ProjectConfig:
        """Load configuration from file."""
        if not self.config_path.exists():
            return ProjectConfig()
        
        with open(self.config_path) as f:
            data = yaml.safe_load(f) or {}
        
        return self._parse_config(data)
    
    def save(self, config: ProjectConfig) -> None:
        """Save configuration to file."""
        data = self._serialize_config(config)
        with open(self.config_path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)
    
    def _parse_config(self, data: dict[str, Any]) -> ProjectConfig:
        """Parse raw config data into ProjectConfig."""
        project_data = data.get("project", {})
        docker_data = data.get("docker", {})
        envs_data = data.get("environments", {})
        deploy_data = data.get("deployment", {})
        
        docker_config = DockerConfig(
            base_image=docker_data.get("base_image", "python:3.11-slim"),
            multi_stage=docker_data.get("multi_stage", True),
            user=docker_data.get("user", "appuser"),
        )
        
        environments = {}
        for env_name, env_data in envs_data.items():
            res_data = env_data.get("resources", {})
            resources = ResourceConfig(
                cpu=str(res_data.get("cpu", "0.5")),
                memory=res_data.get("memory", "512M"),
            )
            
            auto_scale = None
            if "auto_scale" in env_data:
                as_data = env_data["auto_scale"]
                auto_scale = AutoScaleConfig(
                    min_replicas=as_data.get("min", 1),
                    max_replicas=as_data.get("max", 10),
                    cpu_threshold=as_data.get("cpu_threshold", 70),
                )
            
            environments[env_name] = EnvironmentConfig(
                replicas=env_data.get("replicas", 1),
                resources=resources,
                volumes=env_data.get("volumes", []),
                auto_scale=auto_scale,
            )
        
        providers = []
        for prov_data in deploy_data.get("providers", []):
            providers.append(ProviderConfig(
                name=prov_data.get("name", ""),
                region=prov_data.get("region", ""),
                cluster=prov_data.get("cluster"),
            ))
        
        mon_data = deploy_data.get("monitoring", {})
        monitoring = MonitoringConfig(
            health_check=mon_data.get("health_check", "/health"),
            metrics=mon_data.get("metrics", "prometheus"),
            alerts=mon_data.get("alerts", ["high_cpu", "container_restarts"]),
        )
        
        return ProjectConfig(
            name=project_data.get("name", "app"),
            type=project_data.get("type", "python"),
            port=project_data.get("port", 8000),
            docker=docker_config,
            environments=environments,
            deployment=DeploymentConfig(providers=providers, monitoring=monitoring),
        )
    
    def _serialize_config(self, config: ProjectConfig) -> dict[str, Any]:
        """Serialize ProjectConfig to dict for YAML output."""
        envs = {}
        for env_name, env_config in config.environments.items():
            env_dict: dict[str, Any] = {
                "replicas": env_config.replicas,
                "resources": {
                    "cpu": env_config.resources.cpu,
                    "memory": env_config.resources.memory,
                },
            }
            if env_config.volumes:
                env_dict["volumes"] = env_config.volumes
            if env_config.auto_scale:
                env_dict["auto_scale"] = {
                    "min": env_config.auto_scale.min_replicas,
                    "max": env_config.auto_scale.max_replicas,
                    "cpu_threshold": env_config.auto_scale.cpu_threshold,
                }
            envs[env_name] = env_dict
        
        providers = []
        for prov in config.deployment.providers:
            prov_dict: dict[str, Any] = {"name": prov.name, "region": prov.region}
            if prov.cluster:
                prov_dict["cluster"] = prov.cluster
            providers.append(prov_dict)
        
        return {
            "project": {
                "name": config.name,
                "type": config.type,
                "port": config.port,
            },
            "docker": {
                "base_image": config.docker.base_image,
                "multi_stage": config.docker.multi_stage,
                "user": config.docker.user,
            },
            "environments": envs,
            "deployment": {
                "providers": providers,
                "monitoring": {
                    "health_check": config.deployment.monitoring.health_check,
                    "metrics": config.deployment.monitoring.metrics,
                    "alerts": config.deployment.monitoring.alerts,
                },
            },
        }
