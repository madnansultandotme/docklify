"""Secret Management for Docker deployments."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
import base64
import json
import os


@dataclass
class Secret:
    """Represents a secret."""
    name: str
    value: str = ""
    encrypted: bool = False
    provider: str = "local"
    metadata: dict[str, Any] = field(default_factory=dict)


class SecretVault:
    """Manages secrets for Docker deployments."""
    
    SUPPORTED_PROVIDERS = [
        "local",
        "aws_secrets_manager",
        "hashicorp_vault",
        "azure_keyvault",
        "gcp_secret_manager",
        "env_file",
    ]
    
    def __init__(self, provider: str = "local", **kwargs: Any):
        if provider not in self.SUPPORTED_PROVIDERS:
            raise ValueError(f"Unsupported provider: {provider}")
        
        self.provider = provider
        self.config = kwargs
        self._secrets: dict[str, Secret] = {}
        self._local_path = Path(kwargs.get("path", ".docklify/secrets"))
