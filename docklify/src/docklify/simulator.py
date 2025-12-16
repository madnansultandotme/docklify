"""Local Development Simulator."""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class SimulatorConfig:
    """Configuration for local simulator."""
    replicas: int = 1
    load_balancer: bool = False
    network_isolation: bool = False
    resource_limits: bool = True


class LocalSimulator:
    """Simulates production environment locally."""
    
    def __init__(self):
        self.config: Optional[SimulatorConfig] = None
        self._running = False
    
    def setup(
        self,
        replicas: int = 1,
        load_balancer: bool = False,
        network_isolation: bool = False,
        resource_limits: bool = True,
    ) -> "LocalSimulator":
        """Setup local simulation environment."""
        self.config = SimulatorConfig(
            replicas=replicas,
            load_balancer=load_balancer,
            network_isolation=network_isolation,
            resource_limits=resource_limits,
        )
        return self

    def generate_compose(self) -> str:
        """Generate docker-compose for simulation."""
        if not self.config:
            self.setup()
        
        services = {}
        
        # Main app service
        app_service = {
            "build": ".",
            "ports": ["8000:8000"],
        }
        
        if self.config.replicas > 1:
            app_service["deploy"] = {"replicas": self.config.replicas}
        
        if self.config.resource_limits:
            app_service["deploy"] = app_service.get("deploy", {})
            app_service["deploy"]["resources"] = {
                "limits": {"cpus": "0.5", "memory": "512M"}
            }
        
        services["app"] = app_service
        
        # Add load balancer if requested
        if self.config.load_balancer:
            services["nginx"] = {
                "image": "nginx:alpine",
                "ports": ["80:80"],
                "depends_on": ["app"],
                "volumes": ["./nginx.conf:/etc/nginx/nginx.conf:ro"],
            }
        
        compose = {
            "version": "3.9",
            "services": services,
        }
        
        if self.config.network_isolation:
            compose["networks"] = {
                "frontend": {"driver": "bridge"},
                "backend": {"driver": "bridge", "internal": True},
            }
        
        import yaml
        return yaml.dump(compose, default_flow_style=False)
    
    def start(self) -> bool:
        """Start the simulation."""
        self._running = True
        return True
    
    def stop(self) -> bool:
        """Stop the simulation."""
        self._running = False
        return True
    
    def status(self) -> dict:
        """Get simulation status."""
        return {
            "running": self._running,
            "config": {
                "replicas": self.config.replicas if self.config else 0,
                "load_balancer": self.config.load_balancer if self.config else False,
            },
        }
    
    def generate_nginx_config(self) -> str:
        """Generate nginx config for load balancing."""
        if not self.config:
            self.setup()
        
        upstreams = "\n".join(
            f"        server app:{8000 + i};"
            for i in range(self.config.replicas)
        )
        
        return f'''
events {{
    worker_connections 1024;
}}

http {{
    upstream app_servers {{
{upstreams}
    }}

    server {{
        listen 80;
        
        location / {{
            proxy_pass http://app_servers;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }}
        
        location /health {{
            return 200 'OK';
        }}
    }}
}}
'''
