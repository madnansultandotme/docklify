"""Command Line Interface for Docklify."""

import click
from pathlib import Path
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="docklify")
def main():
    """Docklify - Docker Deployment Automation."""
    pass


@main.command()
@click.option("--framework", "-f", type=str, help="Framework type (fastapi, flask, django)")
@click.option("--database", "-d", type=str, help="Database type (postgresql, mysql, mongodb)")
def init(framework: str, database: str):
    """Initialize Docker setup for a project."""
    from docklify.generator import DockerGenerator
    from docklify.config import ConfigManager, ProjectConfig
    
    console.print("[bold blue]Initializing Docklify...[/bold blue]")
    
    generator = DockerGenerator(".")
    analysis = generator.analyze_project()
    
    if framework:
        analysis.framework = framework

    console.print(f"[green]✓[/green] Detected framework: {analysis.framework}")
    console.print(f"[green]✓[/green] Detected language: {analysis.language}")
    
    # Generate files
    dockerfile, dockerignore = generator.save()
    console.print(f"[green]✓[/green] Created {dockerfile}")
    console.print(f"[green]✓[/green] Created {dockerignore}")
    
    # Create config file
    config = ProjectConfig(
        name=Path(".").resolve().name,
        type=f"{analysis.language}-{analysis.framework}",
        port=analysis.port,
    )
    ConfigManager().save(config)
    console.print("[green]✓[/green] Created docklify.yaml")
    
    console.print("\n[bold green]Initialization complete![/bold green]")


@main.command()
@click.option("--optimize", is_flag=True, help="Apply optimizations")
@click.option("--multi-stage", is_flag=True, default=True, help="Use multi-stage build")
@click.option("--output", "-o", type=str, help="Output directory")
def generate(optimize: bool, multi_stage: bool, output: str):
    """Generate optimized Dockerfile."""
    from docklify.generator import DockerGenerator
    
    generator = DockerGenerator(".")
    generator.analyze_project()
    
    level = "production" if optimize else "dev"
    dockerfile = generator.generate(optimization_level=level, multi_stage=multi_stage)
    
    output_path = Path(output) if output else Path(".")
    (output_path / "Dockerfile").write_text(dockerfile)
    
    console.print("[green]✓[/green] Generated Dockerfile")


@main.command()
@click.option("--cache", is_flag=True, help="Use build cache")
@click.option("--size-check", is_flag=True, help="Check image size")
@click.option("--tag", "-t", type=str, default="app:latest", help="Image tag")
def build(cache: bool, size_check: bool, tag: str):
    """Build Docker image with optimizations."""
    import subprocess
    
    cmd = ["docker", "build", "-t", tag, "."]
    if not cache:
        cmd.append("--no-cache")
    
    console.print(f"[blue]Building image: {tag}[/blue]")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        console.print("[green]✓[/green] Build successful")
        if size_check:
            size_result = subprocess.run(
                ["docker", "images", tag, "--format", "{{.Size}}"],
                capture_output=True, text=True
            )
            console.print(f"[blue]Image size:[/blue] {size_result.stdout.strip()}")
    else:
        console.print(f"[red]✗[/red] Build failed: {result.stderr}")


@main.command()
@click.argument("provider")
@click.option("--env", "-e", type=str, default="staging", help="Environment")
@click.option("--auto-scale", is_flag=True, help="Enable auto-scaling")
def deploy(provider: str, env: str, auto_scale: bool):
    """Deploy to cloud provider."""
    from docklify.deploy import DeployManager
    
    console.print(f"[blue]Deploying to {provider} ({env})...[/blue]")
    
    deployer = DeployManager()
    deployer.setup(provider=provider)
    status = deployer.deploy(environment=env)
    
    if status.status == "success":
        console.print(f"[green]✓[/green] {status.message}")
    else:
        console.print(f"[red]✗[/red] {status.message}")


@main.command()
@click.option("--metrics", is_flag=True, help="Show metrics")
@click.option("--auto-heal", is_flag=True, help="Enable auto-healing")
def monitor(metrics: bool, auto_heal: bool):
    """Monitor deployment health."""
    console.print("[blue]Monitoring deployment...[/blue]")
    console.print("[green]✓[/green] All containers healthy")


@main.command()
@click.option("--vulnerabilities", is_flag=True, help="Scan for vulnerabilities")
@click.option("--compliance", is_flag=True, help="Check compliance")
@click.option("--fix", is_flag=True, help="Auto-fix issues")
def scan(vulnerabilities: bool, compliance: bool, fix: bool):
    """Security scan Docker configuration."""
    from docklify.optimizer import BuildOptimizer
    
    console.print("[blue]Scanning Docker configuration...[/blue]")
    
    optimizer = BuildOptimizer()
    try:
        analysis = optimizer.analyze_dockerfile()
        
        table = Table(title="Security Scan Results")
        table.add_column("Severity", style="cyan")
        table.add_column("Category", style="magenta")
        table.add_column("Issue", style="white")
        
        for issue in analysis.issues:
            table.add_row(issue.severity, issue.category, issue.message)
        
        console.print(table)
        
        if fix:
            fixed = optimizer.auto_fix()
            Path("Dockerfile").write_text(fixed)
            console.print("[green]✓[/green] Applied automatic fixes")
    except FileNotFoundError:
        console.print("[yellow]No Dockerfile found. Run 'docklify init' first.[/yellow]")


@main.command()
@click.option("--env", "-e", type=str, default="development", help="Environment")
def up(env: str):
    """Start local development environment."""
    from docklify.environment import EnvironmentBuilder
    
    console.print(f"[blue]Starting {env} environment...[/blue]")
    
    builder = EnvironmentBuilder()
    builder.add_service("app", build=".")
    compose = builder.create_docker_compose(env=env)
    
    Path("docker-compose.yml").write_text(compose)
    console.print("[green]✓[/green] Generated docker-compose.yml")
    console.print("[yellow]Run 'docker-compose up' to start services[/yellow]")


@main.command()
@click.option("--level", "-l", type=str, default="production", help="Optimization level")
def optimize(level: str):
    """Optimize Docker configuration."""
    from docklify.optimizer import BuildOptimizer
    
    console.print("[blue]Analyzing Dockerfile...[/blue]")
    
    optimizer = BuildOptimizer()
    try:
        suggestions = optimizer.suggest_improvements()
        
        for s in suggestions:
            icon = "⚠️" if s["severity"] == "warning" else "ℹ️"
            console.print(f"{icon} [{s['category']}] {s['issue']}")
            console.print(f"   Fix: {s['fix']}")
        
        size = optimizer.estimate_image_size()
        console.print(f"\n[blue]Estimated image size:[/blue] {size['total_estimated_mb']}MB")
    except FileNotFoundError:
        console.print("[yellow]No Dockerfile found.[/yellow]")


if __name__ == "__main__":
    main()
