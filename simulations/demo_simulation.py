"""
Dependency Ops Sentinel - Simulation Demo

This script simulates a microservices environment and demonstrates how DOS would detect
and respond to various types of incidents.
"""

import asyncio
import random
import time
from datetime import datetime, timedelta
import numpy as np
from typing import Dict, List, Any, Optional
import json

# Mock data generators
class ServiceGenerator:
    """Generate realistic service metrics with dependency awareness."""
    
    def __init__(self, service_name: str, baseline_cpu: float = 0.3, baseline_memory: float = 0.4):
        self.service_name = service_name
        self.baseline_cpu = baseline_cpu
        self.baseline_memory = baseline_memory
        self.request_rate = 100  # requests per second
        self.error_rate = 0.01  # 1% error rate
        self.latency_ms = 50  # average latency in ms
        self.last_metrics = {}
        self.dependencies = self._init_dependencies()
        self.dependency_health = {dep: 1.0 for dep in self.dependencies}  # 1.0 = fully healthy
        
    def _init_dependencies(self) -> List[str]:
        """Define service dependencies."""
        deps = {
            "api-gateway": ["user-service", "product-service", "order-service"],
            "user-service": ["database"],
            "product-service": ["database", "cache"],
            "order-service": ["payment-service", "inventory-service"],
            "payment-service": ["payment-processor"],
            "inventory-service": ["database", "cache"]
        }
        return deps.get(self.service_name, [])
        
    def update_dependency_health(self, dependency: str, health: float):
        """Update the health status of a dependency.
        
        Args:
            dependency: Name of the dependent service
            health: Health score between 0.0 (unhealthy) and 1.0 (healthy)
        """
        if dependency in self.dependencies:
            self.dependency_health[dependency] = max(0.0, min(1.0, health))
    
    def _calculate_dependency_impact(self) -> float:
        """Calculate the overall impact of dependencies on this service."""
        if not self.dependencies:
            return 1.0  # No dependencies = no impact
            
        # Use the health of the worst-performing dependency
        return min(self.dependency_health.values())
        
    def generate_metrics(self, timestamp: datetime) -> Dict[str, Any]:
        """Generate metrics for this service with dependency awareness."""
        # Calculate dependency impact (1.0 = no impact, 0.0 = critical impact)
        dep_impact = self._calculate_dependency_impact()
        
        # Add some random variation, scaled by dependency health
        cpu_variation = random.uniform(-0.1, 0.1) * dep_impact
        memory_variation = random.uniform(-0.05, 0.05) * (0.5 + 0.5 * dep_impact)
        
        cpu = max(0.1, min(0.95, self.baseline_cpu + cpu_variation))
        memory = max(0.2, min(0.9, self.baseline_memory + memory_variation))
        
        # Simulate daily pattern with weekend/weekday variation
        hour = timestamp.hour
        is_weekend = timestamp.weekday() >= 5
        daily_factor = 1.0 + 0.3 * np.sin(2 * np.pi * (hour / 24))
        if is_weekend:
            daily_factor *= 0.7  # Lower traffic on weekends
            
        # Calculate metrics with dependency impact
        metrics = {
            "timestamp": timestamp.isoformat(),
            "service": self.service_name,
            "cpu_usage": min(0.99, cpu * daily_factor * (1.2 - 0.2 * dep_impact)),
            "memory_usage": memory,
            "request_rate": max(1, self.request_rate * daily_factor * dep_impact),
            "error_rate": min(0.99, self.error_rate * (2.0 - dep_impact)),
            "latency_ms": max(10, self.latency_ms * (1.5 - 0.5 * dep_impact)),
            "pod_count": 3,
            "healthy": dep_impact > 0.5,
            "dependencies": self.dependencies,
            "dependency_health": self.dependency_health.copy(),
            "dependency_impact": dep_impact
        }
        
        self.last_metrics = metrics
        return metrics

class ConfigChangeGenerator:
    """Generate configuration changes and feature flags."""
    
    def __init__(self):
        self.config_versions = {}
        self.feature_flags = {}
        self.change_history = []
        
    def generate_config_change(self, service: str) -> Dict:
        """Generate a random configuration change."""
        change_types = [
            "database_connection_pool",
            "timeout_settings",
            "cache_config",
            "rate_limiting",
            "security_policies"
        ]
        change = {
            "type": "config_update",
            "service": service,
            "config_key": random.choice(change_types),
            "old_value": random.randint(1, 100),
            "new_value": random.randint(1, 100),
            "timestamp": datetime.utcnow().isoformat(),
            "source": "git" if random.random() > 0.5 else "kubernetes"
        }
        self.change_history.append(change)
        return change
        
    def toggle_feature_flag(self, service: str) -> Dict:
        """Toggle a feature flag for a service."""
        flag_name = f"feature_{random.choice(['dark_mode', 'new_checkout', 'ab_test'])}"
        current = self.feature_flags.get((service, flag_name), False)
        self.feature_flags[(service, flag_name)] = not current
        return {
            "type": "feature_flag",
            "service": service,
            "flag": flag_name,
            "enabled": not current,
            "timestamp": datetime.utcnow().isoformat()
        }

class CloudEventGenerator:
    """Generate cloud provider events."""
    
    def __init__(self):
        self.regions = ["us-west-1", "us-east-1", "eu-west-1", "ap-southeast-1"]
        self.event_types = [
            "instance_termination",
            "scheduled_maintenance",
            "network_connectivity",
            "capacity_change",
            "credential_rotation"
        ]
        
    def generate_cloud_event(self) -> Dict:
        """Generate a random cloud provider event."""
        event_type = random.choice(self.event_types)
        return {
            "type": "cloud_event",
            "event_type": event_type,
            "region": random.choice(self.regions),
            "severity": random.choice(["info", "warning", "critical"]),
            "timestamp": datetime.utcnow().isoformat(),
            "description": f"Cloud event: {event_type} in {random.choice(self.regions)}"
        }

class IncidentSimulator:
    """Simulate different types of incidents."""
    
    def __init__(self):
        self.incident_types = [
            self._simulate_cpu_spike,
            self._simulate_memory_leak,
            self._simulate_network_latency,
            self._simulate_error_rate_increase,
            self._simulate_cascading_failure,
            self._simulate_deployment_issue,
            self._simulate_config_mismatch
        ]
        self.current_incident = None
        self.incident_end_time = None
        self.config_generator = ConfigChangeGenerator()
        self.cloud_generator = CloudEventGenerator()
    
    def trigger_incident(self, services: List[str]) -> Dict:
        """Trigger a random incident."""
        if self.current_incident:
            return self.current_incident
            
        incident_type = random.choice(self.incident_types)
        affected_service = random.choice(services)
        duration = random.randint(60, 300)  # 1-5 minutes
        
        self.current_incident = incident_type(affected_service, duration)
        self.incident_end_time = datetime.utcnow() + timedelta(seconds=duration)
        
        return self.current_incident
    
    def update_incident(self, metrics: Dict) -> Dict:
        """Update metrics based on current incident."""
        if not self.current_incident:
            return metrics
            
        if datetime.utcnow() >= self.incident_end_time:
            # Incident is over
            self.current_incident = None
            self.incident_end_time = None
            return metrics
            
        # Apply incident effects
        incident_type = self.current_incident["type"]
        affected_service = self.current_incident["service"]
        
        if metrics["service"] == affected_service:
            if incident_type == "cpu_spike":
                metrics["cpu_usage"] = min(0.95, metrics["cpu_usage"] * 3)
                metrics["latency_ms"] = metrics["latency_ms"] * 2
                
            elif incident_type == "memory_leak":
                metrics["memory_usage"] = min(0.9, metrics["memory_usage"] * 1.5)
                if metrics["memory_usage"] > 0.85:
                    metrics["pod_count"] = max(1, metrics["pod_count"] - 1)
                    
            elif incident_type == "network_latency":
                metrics["latency_ms"] = metrics["latency_ms"] * 5
                
            elif incident_type == "error_rate_increase":
                metrics["error_rate"] = min(0.5, metrics["error_rate"] * 10)
                
            elif incident_type == "cascading_failure":
                metrics["cpu_usage"] = min(0.98, metrics["cpu_usage"] * 2)
                metrics["error_rate"] = min(0.7, metrics["error_rate"] * 5)
                metrics["latency_ms"] = metrics["latency_ms"] * 3
                
                # Simulate cascading effect
                if random.random() < 0.3:  # 30% chance to affect dependent services
                    metrics["error_rate"] = min(0.3, metrics["error_rate"] * 2)
                    metrics["latency_ms"] = metrics["latency_ms"] * 1.5
        
        return metrics
    
    def _simulate_cpu_spike(self, service: str, duration: int) -> Dict:
        return {
            "type": "cpu_spike",
            "service": service,
            "severity": "high",
            "description": f"CPU spike detected in {service}",
            "start_time": datetime.utcnow().isoformat(),
            "duration_seconds": duration
        }
    
    def _simulate_memory_leak(self, service: str, duration: int) -> Dict:
        return {
            "type": "memory_leak",
            "service": service,
            "severity": "critical",
            "description": f"Memory leak detected in {service}",
            "start_time": datetime.utcnow().isoformat(),
            "duration_seconds": duration
        }
    
    def _simulate_network_latency(self, service: str, duration: int) -> Dict:
        return {
            "type": "network_latency",
            "service": service,
            "severity": "medium",
            "description": f"Network latency increased for {service}",
            "start_time": datetime.utcnow().isoformat(),
            "duration_seconds": duration
        }
    
    def _simulate_error_rate_increase(self, service: str, duration: int) -> Dict:
        return {
            "type": "error_rate_increase",
            "service": service,
            "severity": "high",
            "description": f"Error rate increased for {service}",
            "start_time": datetime.utcnow().isoformat(),
            "duration_seconds": duration
        }
    
    def _simulate_cascading_failure(self, service: str, duration: int) -> Dict:
        return {
            "type": "cascading_failure",
            "service": service,
            "severity": "critical",
            "description": f"Cascading failure starting from {service}",
            "start_time": datetime.utcnow().isoformat(),
            "duration_seconds": duration
        }
        
    def _simulate_deployment_issue(self, service: str, duration: int) -> Dict:
        return {
            "type": "deployment_issue",
            "service": service,
            "severity": "high",
            "description": f"Deployment issue in {service}: {random.choice(['ImagePullBackOff', 'CrashLoopBackOff', 'ImageNotFound'])}",
            "start_time": datetime.utcnow().isoformat(),
            "duration_seconds": duration
        }
        
    def _simulate_config_mismatch(self, service: str, duration: int) -> Dict:
        return {
            "type": "config_mismatch",
            "service": service,
            "severity": "medium",
            "description": f"Configuration mismatch in {service}: {random.choice(['Environment variables', 'Secrets', 'Resource limits'])} not synchronized",
            "start_time": datetime.utcnow().isoformat(),
            "duration_seconds": duration
        }

class DOSSimulation:
    """Main simulation class for DOS demonstration with dependency awareness."""
    
    def __init__(self):
        # Define services in dependency order (most dependent last)
        self.services = [
            "database",  # Core dependencies first
            "cache",
            "payment-processor",
            "user-service",
            "product-service",
            "inventory-service",
            "order-service",
            "payment-service",
            "api-gateway",
            "notification-service",
            "analytics-service"
        ]
        
        # Initialize service generators with appropriate baselines
        self.service_generators = {
            "api-gateway": ServiceGenerator("api-gateway", 0.4, 0.3),
            "user-service": ServiceGenerator("user-service", 0.3, 0.4),
            "product-service": ServiceGenerator("product-service", 0.3, 0.5),
            "order-service": ServiceGenerator("order-service", 0.35, 0.45),
            "payment-service": ServiceGenerator("payment-service", 0.4, 0.35),
            "inventory-service": ServiceGenerator("inventory-service", 0.3, 0.6),
            "notification-service": ServiceGenerator("notification-service", 0.2, 0.3),
            "analytics-service": ServiceGenerator("analytics-service", 0.5, 0.7),
            "database": ServiceGenerator("database", 0.6, 0.8),
            "cache": ServiceGenerator("cache", 0.4, 0.9),
            "payment-processor": ServiceGenerator("payment-processor", 0.5, 0.4)
        }
        
        self.incident_simulator = IncidentSimulator()
        self.incident_probability = 0.1  # 10% chance of an incident per cycle
        self.config_change_probability = 0.05
        self.feature_flag_probability = 0.03
        self.cloud_event_probability = 0.02
        self.current_incident = None
        self.last_config_change = {}
        self.active_feature_flags = {}
        self.cloud_events = []
        self.metrics_history = {service: [] for service in self.services}

    async def _update_dependency_health(self):
        """Update health status of all service dependencies."""
        for service_name, generator in self.service_generators.items():
            # Get current health of this service
            current_health = 1.0  # Default to healthy
            
            if self.metrics_history[service_name]:
                latest_metrics = self.metrics_history[service_name][-1]
                # Calculate health score (1.0 = healthy, 0.0 = unhealthy)
                error_health = 1.0 - min(1.0, latest_metrics['error_rate'] * 2)  # 50% error rate = 0 health
                cpu_health = 1.0 if latest_metrics['cpu_usage'] < 0.9 else 0.5
                memory_health = 1.0 if latest_metrics['memory_usage'] < 0.9 else 0.5
                current_health = (error_health + cpu_health + memory_health) / 3
            
            # Update all services that depend on this one
            for dependent_name, dependent in self.service_generators.items():
                if service_name in dependent.dependencies:
                    dependent.update_dependency_health(service_name, current_health)

    async def _simulation_cycle(self):
        """Run one cycle of the simulation."""
        timestamp = datetime.utcnow()
        all_metrics = {}
        
        # Update dependency health first
        await self._update_dependency_health()
        
        # Generate metrics for all services in dependency order
        for service_name in self.services:
            generator = self.service_generators[service_name]
            metrics = generator.generate_metrics(timestamp)
            
            # Apply any active incident effects
            if self.incident_simulator.current_incident:
                if service_name == self.incident_simulator.current_incident["service"]:
                    metrics = self.incident_simulator.update_metrics(metrics)
            
            all_metrics[service_name] = metrics
            self.metrics_history[service_name].append(metrics)
            
            # Keep history size manageable
            if len(self.metrics_history[service_name]) > 100:
                self.metrics_history[service_name].pop(0)
        
        # Handle config changes, feature flags, and cloud events
        await self._handle_system_events()
        
        # Update the display
        self._update_display(all_metrics, timestamp)
        
        # Check for new incidents
        if (random.random() < self.incident_probability and 
            not self.incident_simulator.current_incident):
            incident = self.incident_simulator.trigger_incident(self.services)
            self._print_incident_alert(incident)
        
        # Small delay to prevent UI flicker
        await asyncio.sleep(2)

    def _update_display(self, all_metrics, timestamp):
        """Update the console display with current status."""
        # Clear screen and move cursor to top
        print("\033[H\033[J", end="")
        
        # Print header
        print(f"🕒 {timestamp.strftime('%Y-%m-%d %H:%M:%S')} | ", end="")
        if self.incident_simulator.current_incident:
            incident = self.incident_simulator.current_incident
            time_left = (self.incident_simulator.incident_end_time - datetime.utcnow()).total_seconds()
            print(f"🚨 ACTIVE INCIDENT: {incident['description']} (ends in {int(time_left)}s)")
        else:
            print("✅ All systems normal")
        
        print("-" * 100)
        print("SERVICE           | CPU   | MEM   | LATENCY | ERR RATE | PODS | STATUS | DEPENDENCIES")
        print("-" * 100)
        
        # Print status for each service
        for service_name in self.services:
            metrics = all_metrics[service_name]
            self._print_service_status(metrics)
        
        print("\n" + "=" * 100)
        print("LEGEND: ", end="")
        print("🟢 Healthy  ", end="")
        print("🟡 Warning  ", end="")
        print("🔴 Critical  ", end="")
        print("⚪ Not Responding")
        print("=" * 100)

    def _print_service_status(self, metrics: Dict):
        """Print the status of a service with color coding and dependency info."""
        service = metrics["service"].ljust(15)
        cpu = f"{metrics['cpu_usage']*100:.1f}%".rjust(5)
        mem = f"{metrics['memory_usage']*100:.1f}%".rjust(5)
        latency = f"{metrics['latency_ms']:.0f}ms".rjust(7)
        error_rate = f"{metrics['error_rate']*100:.1f}%".rjust(7)
        pods = str(metrics['pod_count']).rjust(4)
        
        # Format dependencies
        deps = ", ".join(metrics.get('dependencies', []))
        if len(deps) > 20:
            deps = deps[:17] + "..."
        
        # Determine status and color
        if metrics['error_rate'] > 0.3 or metrics.get('dependency_impact', 1.0) < 0.3:
            status = "🔴"  # Critical
        elif (metrics['error_rate'] > 0.1 or 
              metrics['cpu_usage'] > 0.8 or 
              metrics['memory_usage'] > 0.8 or
              metrics.get('dependency_impact', 1.0) < 0.7):
            status = "🟠"  # Warning
        elif metrics['latency_ms'] > 200:
            status = "🟡"  # Latency warning
        else:
            status = "🟢"  # Healthy
        
        print(f"{service} | {cpu} | {mem} | {latency} | {error_rate} | {pods}  | {status}    | {deps}")

    async def _handle_system_events(self):
        """Handle config changes, feature flags, and cloud events."""
        # Simulate config changes
        if random.random() < self.config_change_probability:
            service = random.choice(self.services)
            change = self.incident_simulator.config_generator.generate_config_change(service)
            self.last_config_change[service] = change
            self._print_event("config", 
                           f"{service}: {change['config_key']} changed from {change['old_value']} to {change['new_value']}", 
                           "yellow")
        
        # Simulate feature flag changes
        if random.random() < self.feature_flag_probability:
            service = random.choice(self.services)
            flag_change = self.incident_simulator.config_generator.toggle_feature_flag(service)
            self.active_feature_flags[(service, flag_change['flag'])] = flag_change['enabled']
            status = "enabled" if flag_change['enabled'] else "disabled"
            self._print_event("feature", 
                           f"{service}: {flag_change['flag']} {status}", 
                           "blue")
        
        # Simulate cloud events
        if random.random() < self.cloud_event_probability:
            cloud_event = self.incident_simulator.cloud_generator.generate_cloud_event()
            self.cloud_events.append(cloud_event)
            self._print_event("cloud", 
                           f"{cloud_event['event_type']} in {cloud_event['region']} ({cloud_event['severity']})", 
                           "red" if cloud_event['severity'] == 'critical' else "yellow")

    def _print_event(self, event_type: str, message: str, color: str = "white"):
        """Print an event message with color coding."""
        colors = {
            "red": "\033[91m",
            "green": "\033[92m",
            "yellow": "\033[93m",
            "blue": "\033[94m",
            "reset": "\033[0m"
        }
        timestamp = datetime.utcnow().strftime("%H:%M:%S")
        print(f"{colors.get(color, '')}[{timestamp}] {event_type.upper()}: {message}{colors['reset']}")

    def _print_incident_alert(self, incident: Dict):
        """Print an alert for a new incident."""
        print("\n" + "!" * 60)
        print(f"🚨 INCIDENT DETECTED: {incident['description']}")
        print(f"   Type: {incident['type']}")
        print(f"   Severity: {incident['severity'].upper()}")
        print(f"   Service: {incident['service']}")
        print(f"   Duration: {incident['duration_seconds']} seconds")
        print("!" * 60 + "\n")

# Add the update_metrics method to IncidentSimulator
setattr(IncidentSimulator, 'update_metrics', IncidentSimulator.update_incident)

async def main():
    """Run the simulation."""
    simulation = DOSSimulation()
    await simulation.run_simulation(duration_minutes=15)  # Run for 15 minutes

class TestScenarios:
    """Predefined test scenarios for the simulation with dependency awareness."""
    
    @staticmethod
    async def rolling_update_scenario(simulation):
        """Simulate a rolling update with potential issues."""
        print("🔄 Starting Rolling Update Scenario")
        print("1. Deploying new version of order-service...")
        
        # Get the order service and its dependencies
        order_service = simulation.service_generators["order-service"]
        dependencies = order_service.dependencies
        
        # Simulate deployment start
        for dep in dependencies:
            simulation.service_generators[dep].update_dependency_health("order-service", 0.5)  # Partial degradation
        
        await asyncio.sleep(5)
        print("2. New version deployed, monitoring...")
        
        # Simulate potential issues
        if random.random() > 0.3:  # 70% success rate
            print("✅ Update successful")
            for dep in dependencies:
                simulation.service_generators[dep].update_dependency_health("order-service", 1.0)
        else:
            print("❌ Update failed, rolling back...")
            # Simulate rollback impact
            for dep in dependencies:
                simulation.service_generators[dep].update_dependency_health("order-service", 0.3)
            await asyncio.sleep(3)
            print("✅ Rollback complete")
        
        print("📊 Final status:")
        for dep in dependencies:
            dep_health = simulation.service_generators[dep].dependency_health.get("order-service", 1.0)
            print(f"   - {dep}: {'✅' if dep_health > 0.8 else '⚠️' if dep_health > 0.5 else '❌'}")
    
    @staticmethod
    async def feature_rollout_scenario(simulation):
        """Simulate a feature flag rollout with monitoring."""
        print("🚩 Starting Feature Rollout Scenario")
        target_service = "payment-service"
        print(f"1. Enabling new payment processing in {target_service}...")
        
        # Get the service and its dependencies
        service = simulation.service_generators[target_service]
        
        # Simulate canary deployment
        print("2. Starting canary deployment (10% traffic)...")
        service.update_dependency_health("feature-rollout", 0.9)  # 10% error rate for canary
        
        await asyncio.sleep(5)
        print("3. Monitoring metrics...")
        
        # Check metrics to decide full rollout
        metrics = service.last_metrics
        if metrics and metrics.get('error_rate', 0) < 0.05:  # Less than 5% error rate
            print("✅ Canary successful, rolling out to 100%")
            service.update_dependency_health("feature-rollout", 1.0)
        else:
            print("⚠️ Issues detected, rolling back canary")
            service.update_dependency_health("feature-rollout", 0.0)  # Disable feature
            await asyncio.sleep(2)
            print("✅ Rollback complete")
    
    @staticmethod
    async def cloud_outage_scenario(simulation):
        """Simulate a cloud region outage and failover."""
        print("☁️ Starting Cloud Outage Scenario")
        affected_region = "us-east-1"
        print(f"1. Simulating network partition in {affected_region}...")
        
        # Find services in the affected region
        affected_services = [
            "api-gateway",
            "user-service",
            "order-service"
        ]
        
        # Simulate outage impact
        for svc in affected_services:
            if svc in simulation.service_generators:
                # Severely degrade dependent services
                simulation.service_generators[svc].update_dependency_health("region-outage", 0.1)
        
        await asyncio.sleep(5)
        print("2. Failover in progress...")
        
        # Simulate failover to another region
        for svc in affected_services:
            if svc in simulation.service_generators:
                # Gradually recover
                simulation.service_generators[svc].update_dependency_health("region-outage", 0.5)
        
        await asyncio.sleep(5)
        print("3. us-east-1 region restored")
        
        # Restore full health
        for svc in affected_services:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("region-outage", 1.0)
        
        print("✅ Cloud Outage Scenario Complete")
        print("   Affected services:", ", ".join(affected_services))
    
    @staticmethod
    async def cascading_failure_scenario(simulation):
        """Simulate a cascading failure scenario."""
        print("🌊 Starting Cascading Failure Scenario")
        print("1. Database performance degradation detected...")
        
        # Start with database issues
        db = simulation.service_generators.get("database")
        if db:
            db.update_dependency_health("performance-issue", 0.3)  # 70% degradation
        
        await asyncio.sleep(3)
        print("2. Impact spreading to dependent services...")
        
        # Impact direct dependents
        for svc in ["user-service", "product-service", "inventory-service"]:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("database", 0.4)
        
        await asyncio.sleep(3)
        print("3. Cascading to higher-level services...")
        
        # Impact services that depend on the first level
        for svc in ["api-gateway", "order-service"]:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("downstream", 0.5)
        
        await asyncio.sleep(3)
        print("4. Recovery process initiated...")
        
        # Simulate recovery
        if db:
            db.update_dependency_health("performance-issue", 1.0)  # Fix database
        
        await asyncio.sleep(2)
        print("5. Services recovering...")
        
        # Recover services
        for svc in simulation.service_generators.values():
            for dep in ["performance-issue", "database", "downstream"]:
                if dep in svc.dependency_health:
                    svc.update_dependency_health(dep, 1.0)
        
        print("✅ Cascading Failure Scenario Complete")
        print("   Recovery process completed successfully")

async def run_scenario(scenario_name: str):
    """Run a specific test scenario."""
    simulation = DOSSimulation()
    scenario = getattr(TestScenarios, f"{scenario_name}_scenario", None)
    
    if not scenario:
        print(f"Scenario '{scenario_name}' not found!")
        return
        
    print(f"\n{'='*50}")
    print(f"🚀 RUNNING SCENARIO: {scenario_name.replace('_', ' ').title()}")
    print(f"{'='*50}\n")
    
    await scenario(simulation)

def main():
    """Run the simulation."""
    parser = argparse.ArgumentParser(description='Run DOS Simulation')
    parser.add_argument('--scenario', type=str, help='Name of the scenario to run',
                      choices=['rolling_update', 'feature_rollout', 'cloud_outage', 'all'])
    args = parser.parse_args()
    
    if args.scenario == 'all':
        scenarios = ['rolling_update', 'feature_rollout', 'cloud_outage']
        for scenario in scenarios:
            asyncio.run(run_scenario(scenario))
    elif args.scenario:
        asyncio.run(run_scenario(args.scenario))
    else:
        # Default to normal simulation mode
        simulation = DOSSimulation()
        asyncio.run(simulation.run_simulation())

if __name__ == "__main__":
    import argparse
    asyncio.run(main())
