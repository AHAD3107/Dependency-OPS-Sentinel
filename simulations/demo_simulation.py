"""
Dependency Ops Sentinel - Simulation Demo

This script simulates a microservices environment and demonstrates how DOS would detect
and respond to various types of incidents.
"""

import asyncio
import random
import time
import logging
import uuid
import os
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, DefaultDict
from collections import defaultdict
import json

# Machine learning and graph dependencies
import numpy as np
import networkx as nx
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.data import Data
from torch_geometric.nn import GATv2Conv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DependencyGraph:
    """Manages service dependencies and metrics in a directed graph structure.
    
    This class provides functionality to track service dependencies, collect metrics,
    and convert the dependency graph into a format suitable for graph neural networks.
    """
    
    def __init__(self):
        """Initialize the dependency graph with empty data structures."""
        self.graph = nx.DiGraph()  # Directed graph to represent service dependencies
        self.service_indices = {}  # Mapping from service names to node indices
        self.edge_weights = {}     # Weights for edges (dependencies)
        self.metrics_history = defaultdict(list)  # Historical metrics for each service
        
    def add_service(self, service_name: str) -> int:
        """Add a service node to the graph if it doesn't exist.
        
        Args:
            service_name: Name of the service to add
            
        Returns:
            int: The index assigned to the service
        """
        if service_name not in self.service_indices:
            idx = len(self.service_indices)
            self.service_indices[service_name] = idx
            self.graph.add_node(service_name)
        return self.service_indices[service_name]
    
    def add_dependency(self, source: str, target: str, weight: float = 1.0) -> Tuple[int, int]:
        """Add a dependency edge between services with a weight.
        
        Args:
            source: Name of the source service
            target: Name of the target service
            weight: Strength of the dependency (default: 1.0)
            
        Returns:
            Tuple[int, int]: Indices of the source and target nodes
        """
        src_idx = self.add_service(source)
        tgt_idx = self.add_service(target)
        self.graph.add_edge(source, target, weight=weight)
        self.edge_weights[(source, target)] = weight
        return src_idx, tgt_idx
    
    def get_service_metrics(self, service: str, window: int = 10) -> np.ndarray:
        """Get recent metrics for a service as a numpy array.
        
        Args:
            service: Name of the service
            window: Number of recent metrics to consider (default: 10)
            
        Returns:
            np.ndarray: Averaged metrics [cpu, memory, latency, error_rate]
        """
        metrics = self.metrics_history.get(service, [])
        if not metrics:
            return np.zeros(4)  # cpu, memory, latency, error_rate
        
        # Get last 'window' metrics or all if fewer exist
        recent = metrics[-window:]
        # Average each metric type
        return np.mean([m for m in recent], axis=0)
    
    def update_metrics(self, service: str, metrics: Dict[str, float]):
        """Update metrics for a service.
        
        Args:
            service: Name of the service
            metrics: Dictionary containing metric values
        """
        # Convert metrics dict to numpy array in consistent order
        metric_values = [
            metrics.get('cpu', 0),
            metrics.get('memory', 0),
            metrics.get('latency_ms', 0),
            metrics.get('error_rate', 0)
        ]
        self.metrics_history[service].append(np.array(metric_values))
        
    def get_graph_data(self) -> Data:
        """Convert the dependency graph to PyTorch Geometric Data object.
        
        Returns:
            Data: PyTorch Geometric Data object with node features and edge indices
        """
        # Get node features (recent metrics)
        node_features = []
        for service in sorted(self.service_indices.keys()):
            features = self.get_service_metrics(service)
            node_features.append(features)
        
        # Get edge indices and weights
        edge_index = []
        edge_weights = []
        for src, tgt in self.graph.edges():
            edge_index.append([self.service_indices[src], self.service_indices[tgt]])
            edge_weights.append(self.edge_weights.get((src, tgt), 1.0))
        
        return Data(
            x=torch.tensor(node_features, dtype=torch.float),
            edge_index=torch.tensor(edge_index, dtype=torch.long).t().contiguous(),
            edge_attr=torch.tensor(edge_weights, dtype=torch.float).view(-1, 1)
        )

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
        self.secrets = {}  # Track secrets and their rotation
        self.secret_rotation_schedule = {}  # When secrets should rotate
        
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
    
    def rotate_secret(self, service: str) -> Dict:
        """Simulate secret rotation for a service."""
        secret_types = ["database_password", "api_key", "jwt_secret", "encryption_key", "oauth_client_secret"]
        secret_type = random.choice(secret_types)
        
        old_secret = self.secrets.get((service, secret_type), "secret_v1")
        new_secret = f"secret_v{random.randint(2, 100)}"
        
        self.secrets[(service, secret_type)] = new_secret
        self.secret_rotation_schedule[(service, secret_type)] = datetime.utcnow() + timedelta(days=90)
        
        return {
            "type": "secret_rotation",
            "service": service,
            "secret_type": secret_type,
            "old_version": old_secret,
            "new_version": new_secret,
            "rotation_time": datetime.utcnow().isoformat(),
            "next_rotation": (datetime.utcnow() + timedelta(days=90)).isoformat(),
            "status": "completed"
        }

class CloudEventGenerator:
    """Generate cloud provider events and simulate region outages."""
    
    def __init__(self):
        self.regions = ["us-west-1", "us-east-1", "eu-west-1", "ap-southeast-1"]
        self.availability_zones = {
            "us-west-1": ["us-west-1a", "us-west-1b", "us-west-1c"],
            "us-east-1": ["us-east-1a", "us-east-1b", "us-east-1c"],
            "eu-west-1": ["eu-west-1a", "eu-west-1b", "eu-west-1c"],
            "ap-southeast-1": ["ap-southeast-1a", "ap-southeast-1b", "ap-southeast-1c"]
        }
        self.event_types = [
            "instance_termination",
            "scheduled_maintenance",
            "network_connectivity",
            "capacity_change",
            "credential_rotation",
            "region_outage",
            "az_outage"
        ]
        self.region_health = {region: 1.0 for region in self.regions}
        self.az_health = {}
        for region, azs in self.availability_zones.items():
            for az in azs:
                self.az_health[az] = 1.0
        self.active_outages = []
        
    def generate_cloud_event(self) -> Dict:
        """Generate a random cloud provider event."""
        event_type = random.choice(self.event_types)
        region = random.choice(self.regions)
        return {
            "type": "cloud_event",
            "event_type": event_type,
            "region": region,
            "severity": random.choice(["info", "warning", "critical"]),
            "timestamp": datetime.utcnow().isoformat(),
            "description": f"Cloud event: {event_type} in {region}"
        }
    
    def simulate_region_outage(self, region: str, duration: int, partial: bool = False) -> Dict:
        """Simulate a region outage affecting services."""
        outage_id = str(uuid.uuid4())
        affected_azs = []
        
        if partial:
            num_azs = random.randint(1, 2)
            affected_azs = random.sample(self.availability_zones[region], num_azs)
            for az in affected_azs:
                self.az_health[az] = 0.0
            self.region_health[region] = 1.0 - (len(affected_azs) / len(self.availability_zones[region]))
        else:
            affected_azs = self.availability_zones[region]
            self.region_health[region] = 0.0
            for az in affected_azs:
                self.az_health[az] = 0.0
        
        outage = {
            "type": "region_outage",
            "outage_id": outage_id,
            "region": region,
            "affected_azs": affected_azs,
            "partial": partial,
            "severity": "warning" if partial else "critical",
            "start_time": datetime.utcnow().isoformat(),
            "duration_seconds": duration,
            "end_time": (datetime.utcnow() + timedelta(seconds=duration)).isoformat(),
            "impact": f"{'Partial' if partial else 'Full'} outage in {region}"
        }
        
        self.active_outages.append(outage)
        logger.info(f"🌩️  REGION OUTAGE: {outage['impact']} - Duration: {duration}s")
        return outage
    
    def recover_outage(self, outage: Dict):
        """Recover from a region outage."""
        region = outage["region"]
        affected_azs = outage["affected_azs"]
        
        if outage["partial"]:
            for az in affected_azs:
                self.az_health[az] = 1.0
            self.region_health[region] = 1.0
        else:
            self.region_health[region] = 1.0
            for az in affected_azs:
                self.az_health[az] = 1.0
        
        if outage in self.active_outages:
            self.active_outages.remove(outage)
        logger.info(f"✅ Region outage recovered: {region}")
    
    def get_region_health(self, region: str) -> float:
        """Get current health of a region (0.0 = down, 1.0 = healthy)."""
        return self.region_health.get(region, 1.0)


class NetworkPartitionSimulator:
    """Simulate network partitions between services."""
    
    def __init__(self):
        self.active_partitions = set()
        self.network_health = {}  # Tracks health of network paths
        
    def create_partition(self, services: List[str], duration: int):
        """Create a network partition between services.
        
        Args:
            services: List of service names in the partition
            duration: How long the partition should last (seconds)
        """
        partition_id = str(uuid.uuid4())
        self.active_partitions.add(partition_id)
        
        # Initialize network health for these services if not exists
        for service in services:
            if service not in self.network_health:
                self.network_health[service] = {}
            
        # Block communication between all pairs of services in the partition
        for i, src in enumerate(services):
            for dst in services[i+1:]:
                # Two-way partition
                self.network_health[src][dst] = 0.0  # 0.0 = completely blocked
                self.network_health[dst][src] = 0.0
        
        # Schedule recovery
        asyncio.get_event_loop().call_later(
            duration, 
            lambda: self._heal_partition(partition_id, services)
        )
        
        return partition_id
        
    def _heal_partition(self, partition_id: str, services: List[str]):
        """Heal a network partition."""
        if partition_id not in self.active_partitions:
            return
            
        # Restore network health between services
        for i, src in enumerate(services):
            for dst in services[i+1:]:
                if src in self.network_health and dst in self.network_health[src]:
                    self.network_health[src][dst] = 1.0  # 1.0 = fully connected
                    self.network_health[dst][src] = 1.0
        
        self.active_partitions.remove(partition_id)
    
    def get_network_health(self, src: str, dst: str) -> float:
        """Get the health of the network path between two services.
        
        Returns:
            float: 0.0 (completely blocked) to 1.0 (fully connected)
        """
        if src not in self.network_health or dst not in self.network_health[src]:
            return 1.0  # Default to healthy if no partition exists
        return self.network_health[src].get(dst, 1.0)
    
    def cleanup_expired_partitions(self):
        """
        Manual cleanup of expired partitions.
        
        Note: This class uses automatic cleanup via asyncio.get_event_loop().call_later(),
        so this method is primarily for compatibility with test scenarios.
        """
        # Since we use automatic cleanup, this is a no-op
        # Partitions are automatically removed by _heal_partition()
        pass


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
    
    def _get_dependent_services(self, service: str) -> List[str]:
        """
        Get list of services that depend on the given service.
        
        Args:
            service: Name of the service
            
        Returns:
            List of dependent service names
        """
        # Define service dependency graph
        # In a real implementation, this would be loaded from configuration or discovered dynamically
        dependencies = {
            "database": ["user-service", "product-service", "order-service", "inventory-service"],
            "cache": ["api-gateway", "user-service", "product-service"],
            "payment-processor": ["payment-service"],
            "user-service": ["order-service", "api-gateway"],
            "product-service": ["order-service", "inventory-service", "api-gateway"],
            "inventory-service": ["order-service"],
            "order-service": ["api-gateway", "notification-service"],
            "payment-service": ["order-service", "notification-service"],
            "api-gateway": ["notification-service", "analytics-service"],
            "notification-service": [],
            "analytics-service": []
        }
        
        return dependencies.get(service, [])
    
    def _degrade_service(self, service: str, severity: float):
        """
        Degrade a service's performance.
        
        Args:
            service: Name of the service to degrade
            severity: Severity of degradation (0.0 to 1.0)
        """
        # In a real implementation, this would update the service's metrics
        # For simulation purposes, we'll just log the degradation
        logger.debug(f"Degrading service {service} with severity {severity:.2f}")
        
        # This could be extended to:
        # - Update service health metrics
        # - Trigger alerts
        # - Update dependency graph
        # - Simulate cascading effects
    
    def _degrade_dependent_services(self, service: str, duration: int):
        """Simulate degradation of dependent services over time."""
        affected_services = self._get_dependent_services(service)
        end_time = datetime.utcnow() + timedelta(seconds=duration)
        
        while datetime.utcnow() < end_time:
            for affected in affected_services:
                # Degrade based on distance from root cause
                severity = 1.0 / (affected_services.index(affected) + 1)
                self._degrade_service(affected, severity)
            time.sleep(1)  # Update every second

    def _simulate_cascading_failure(self, service: str, duration: int) -> Dict:
        # Start the cascading degradation in a separate thread
        import threading
        degradation_thread = threading.Thread(
            target=self._degrade_dependent_services,
            args=(service, duration)
        )
        degradation_thread.daemon = True
        degradation_thread.start()
        
        # Return the incident details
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


class VersionManager:
    """Manage service versions and compatibility."""
    
    def __init__(self):
        self.service_versions = {}  # Current version of each service
        self.version_history = defaultdict(list)  # History of versions
        self.compatibility_matrix = {}  # Which versions are compatible
        
    def register_service(self, service: str, initial_version: str = "1.0.0"):
        """Register a service with an initial version."""
        self.service_versions[service] = initial_version
        self.version_history[service].append({
            "version": initial_version,
            "deployed_at": datetime.utcnow().isoformat(),
            "status": "active"
        })
        
    def update_version(self, service: str, new_version: str) -> Dict:
        """Update a service to a new version."""
        old_version = self.service_versions.get(service, "unknown")
        self.service_versions[service] = new_version
        
        version_info = {
            "service": service,
            "old_version": old_version,
            "new_version": new_version,
            "deployed_at": datetime.utcnow().isoformat(),
            "status": "active"
        }
        
        self.version_history[service].append(version_info)
        logger.info(f"📦 Version update: {service} {old_version} → {new_version}")
        return version_info
    
    def check_compatibility(self, service1: str, service2: str) -> bool:
        """Check if two service versions are compatible."""
        v1 = self.service_versions.get(service1)
        v2 = self.service_versions.get(service2)
        
        if not v1 or not v2:
            return True  # Assume compatible if version unknown
        
        # Simple compatibility check: major versions must match
        major1 = int(v1.split('.')[0])
        major2 = int(v2.split('.')[0])
        
        return major1 == major2
    
    def get_version(self, service: str) -> str:
        """Get current version of a service."""
        return self.service_versions.get(service, "unknown")


class RollingUpdateSimulator:
    """Simulate rolling updates and deployment strategies."""
    
    def __init__(self, version_manager: VersionManager):
        self.version_manager = version_manager
        self.active_rollouts = []
        
    def start_rolling_update(
        self,
        service: str,
        new_version: str,
        strategy: str = "rolling",
        batch_size: int = 1,
        total_instances: int = 3
    ) -> Dict:
        """Start a rolling update for a service.
        
        Args:
            service: Service name
            new_version: New version to deploy
            strategy: Deployment strategy (rolling, canary, blue_green)
            batch_size: Number of instances to update at once
            total_instances: Total number of service instances
            
        Returns:
            Dict describing the rollout
        """
        old_version = self.version_manager.get_version(service)
        
        rollout = {
            "rollout_id": str(uuid.uuid4()),
            "service": service,
            "old_version": old_version,
            "new_version": new_version,
            "strategy": strategy,
            "batch_size": batch_size,
            "total_instances": total_instances,
            "start_time": datetime.utcnow().isoformat(),
            "status": "in_progress",
            "current_batch": 0,
            "instances_updated": 0,
            "instances_healthy": 0
        }
        
        self.active_rollouts.append(rollout)
        logger.info(f"🔄 Starting {strategy} update: {service} {old_version} → {new_version}")
        
        return rollout
    
    def progress_rollout(self, rollout: Dict) -> Dict:
        """Progress a rollout to the next batch."""
        if rollout["status"] != "in_progress":
            return rollout
        
        # Update next batch
        remaining = rollout["total_instances"] - rollout["instances_updated"]
        batch_size = min(rollout["batch_size"], remaining)
        
        # Simulate health checks (90% success rate)
        healthy = sum(1 for _ in range(batch_size) if random.random() > 0.1)
        
        rollout["instances_updated"] += batch_size
        rollout["instances_healthy"] += healthy
        rollout["current_batch"] += 1
        
        # Check if rollout is complete
        if rollout["instances_updated"] >= rollout["total_instances"]:
            success_rate = rollout["instances_healthy"] / rollout["total_instances"]
            
            if success_rate >= 0.8:  # 80% threshold
                rollout["status"] = "completed"
                self.version_manager.update_version(rollout["service"], rollout["new_version"])
                logger.info(f"✅ Rollout completed: {rollout['service']} → {rollout['new_version']}")
            else:
                rollout["status"] = "failed"
                logger.error(f"❌ Rollout failed: {rollout['service']} (only {success_rate:.0%} healthy)")
        
        return rollout
    
    def rollback(self, rollout: Dict) -> Dict:
        """Rollback a deployment to the previous version."""
        rollout["status"] = "rolled_back"
        logger.warning(f"⏪ Rolling back: {rollout['service']} {rollout['new_version']} → {rollout['old_version']}")
        
        return {
            "type": "rollback",
            "service": rollout["service"],
            "from_version": rollout["new_version"],
            "to_version": rollout["old_version"],
            "timestamp": datetime.utcnow().isoformat(),
            "reason": "Health check failures"
        }


class LoadTestScenario:
    """Simulates load testing scenarios for e-commerce workflows."""
    
    def __init__(self, base_url: str):
        self.base_url = base_url
        # Note: aiohttp would need to be installed for real HTTP requests
        # For simulation purposes, we'll mock the responses
        self.session = None  # aiohttp.ClientSession() when available
        
    async def simulate_user_workflow(self, user_id: str):
        """Simulate a realistic user workflow."""
        try:
            # 1. Browse products
            products = await self._get_products()
            
            # 2. View product details
            if products:
                product_id = random.choice(products)['id']
                await self._view_product(product_id)
                
                # 3. Add to cart
                await self._add_to_cart(user_id, product_id)
                
                # 4. Checkout
                await self._checkout(user_id)
            
        except Exception as e:
            logger.error(f"Error in user workflow: {e}")
    
    async def _get_products(self) -> List[Dict]:
        """Get list of products from the product service.
        
        Returns:
            List of product dictionaries with id, name, and price
        """
        # Mock implementation - in production, this would make an HTTP request
        # async with self.session.get(f"{self.base_url}/api/products") as response:
        #     return await response.json()
        
        # Simulated product list
        products = [
            {"id": f"prod-{i}", "name": f"Product {i}", "price": random.uniform(10, 100)}
            for i in range(1, 11)
        ]
        
        # Simulate network latency
        await asyncio.sleep(random.uniform(0.05, 0.15))
        
        logger.debug(f"Retrieved {len(products)} products")
        return products
    
    async def _view_product(self, product_id: str):
        """View details of a specific product.
        
        Args:
            product_id: ID of the product to view
        """
        # Mock implementation - in production, this would make an HTTP request
        # async with self.session.get(f"{self.base_url}/api/products/{product_id}") as response:
        #     return await response.json()
        
        # Simulate network latency
        await asyncio.sleep(random.uniform(0.03, 0.1))
        
        logger.debug(f"Viewed product {product_id}")
    
    async def _add_to_cart(self, user_id: str, product_id: str):
        """Add a product to the user's cart.
        
        Args:
            user_id: ID of the user
            product_id: ID of the product to add
        """
        # Mock implementation - in production, this would make an HTTP POST request
        # async with self.session.post(
        #     f"{self.base_url}/api/cart",
        #     json={"user_id": user_id, "product_id": product_id}
        # ) as response:
        #     return await response.json()
        
        # Simulate network latency
        await asyncio.sleep(random.uniform(0.05, 0.2))
        
        logger.debug(f"Added product {product_id} to cart for user {user_id}")
    
    async def _checkout(self, user_id: str):
        """Process checkout for the user's cart.
        
        Args:
            user_id: ID of the user
        """
        # Mock implementation - in production, this would make an HTTP POST request
        # async with self.session.post(
        #     f"{self.base_url}/api/checkout",
        #     json={"user_id": user_id}
        # ) as response:
        #     return await response.json()
        
        # Simulate network latency (checkout is typically slower)
        await asyncio.sleep(random.uniform(0.2, 0.5))
        
        logger.debug(f"Completed checkout for user {user_id}")
    
    async def close(self):
        """Close the HTTP session."""
        if self.session:
            await self.session.close()

class ChaosExperiment:
    """Simulates chaos engineering experiments in Kubernetes."""
    
    def __init__(self, k8s_client=None):
        """Initialize chaos experiment runner.
        
        Args:
            k8s_client: Kubernetes client (optional). If not provided, operations will be simulated.
        """
        self.k8s_client = k8s_client
        self.simulated_mode = k8s_client is None
        
    async def run_pod_failure(self, namespace: str, label_selector: str, count: int):
        """Randomly terminate pods matching the label selector.
        
        Args:
            namespace: Kubernetes namespace
            label_selector: Label selector to filter pods (e.g., "app=my-service")
            count: Number of pods to terminate
        """
        if self.simulated_mode:
            # Simulated mode - just log what would happen
            logger.info(f"[SIMULATED] Would terminate {count} pods in namespace '{namespace}' with selector '{label_selector}'")
            
            # Simulate some pods being found and terminated
            simulated_pods = [f"pod-{i}-{uuid.uuid4().hex[:8]}" for i in range(count)]
            for pod_name in simulated_pods:
                await asyncio.sleep(random.uniform(0.1, 0.3))  # Simulate API call latency
                logger.info(f"[SIMULATED] Terminated pod {pod_name}")
            return
        
        # Real Kubernetes mode
        try:
            # List pods matching the selector
            pods = await self.k8s_client.list_namespaced_pod(
                namespace=namespace,
                label_selector=label_selector
            )
            
            if not pods.items:
                logger.warning(f"No pods found matching selector '{label_selector}' in namespace '{namespace}'")
                return
            
            # Select random pods to kill
            pods_to_kill = random.sample(pods.items, min(count, len(pods.items)))
            
            # Terminate selected pods
            for pod in pods_to_kill:
                await self.k8s_client.delete_namespaced_pod(
                    name=pod.metadata.name,
                    namespace=namespace
                )
                logger.info(f"Terminated pod {pod.metadata.name}")
                
        except Exception as e:
            logger.error(f"Error during chaos experiment: {e}", exc_info=True)
    
    async def run_network_delay(self, namespace: str, label_selector: str, delay_ms: int, duration_seconds: int):
        """Inject network delay into pods.
        
        Args:
            namespace: Kubernetes namespace
            label_selector: Label selector to filter pods
            delay_ms: Network delay in milliseconds
            duration_seconds: How long to apply the delay
        """
        if self.simulated_mode:
            logger.info(f"[SIMULATED] Would inject {delay_ms}ms network delay for {duration_seconds}s in namespace '{namespace}'")
            await asyncio.sleep(1)  # Simulate operation
            return
        
        logger.info(f"Injecting {delay_ms}ms network delay for {duration_seconds}s")
        # Real implementation would use tools like tc (traffic control) or chaos mesh
        # This is a placeholder for the actual implementation
    
    async def run_cpu_stress(self, namespace: str, label_selector: str, cpu_percent: int, duration_seconds: int):
        """Apply CPU stress to pods.
        
        Args:
            namespace: Kubernetes namespace
            label_selector: Label selector to filter pods
            cpu_percent: CPU utilization percentage to target
            duration_seconds: How long to apply the stress
        """
        if self.simulated_mode:
            logger.info(f"[SIMULATED] Would stress CPU to {cpu_percent}% for {duration_seconds}s in namespace '{namespace}'")
            await asyncio.sleep(1)  # Simulate operation
            return
        
        logger.info(f"Applying CPU stress ({cpu_percent}%) for {duration_seconds}s")
        # Real implementation would use stress-ng or similar tools
        # This is a placeholder for the actual implementation


class ConfigManager:
    """Manages service configurations with version control support."""
    
    def __init__(self, git_repo: str, working_dir: str = "/tmp/configs"):
        """Initialize the ConfigManager.
        
        Args:
            git_repo: URL of the git repository containing configurations
            working_dir: Local directory to clone the repository into
        """
        self.git_repo = git_repo
        self.working_dir = working_dir
        self.configs = {}  # service_name -> {version -> config}
        self.current_versions = {}  # service_name -> version
        
    async def sync_configs(self):
        """Sync configurations from git repository."""
        try:
            # Clone or pull the latest configs
            if not os.path.exists(self.working_dir):
                os.makedirs(self.working_dir, exist_ok=True)
                await self._run_command(f"git clone {self.git_repo} {self.working_dir}")
            else:
                await self._run_command(f"git -C {self.working_dir} pull")
                
            # Load all configs
            self._load_configs()
            
        except Exception as e:
            logger.error(f"Failed to sync configs: {str(e)}")
            raise
            
    async def rollback_config(self, service: str, version: str):
        """Rollback to a previous configuration version.
        
        Args:
            service: Name of the service to rollback
            version: Version to rollback to
        """
        if service not in self.configs:
            raise ValueError(f"Unknown service: {service}")
            
        if version not in self.configs[service]:
            raise ValueError(f"Version {version} not found for service {service}")
            
        # Update current version
        self.current_versions[service] = version
        logger.info(f"Rolled back {service} to config version {version}")
        
        # Apply the config (in a real implementation, this would trigger a service reload)
        await self._apply_config(service, self.configs[service][version])
        
    def _load_configs(self):
        """Load all configurations from the working directory."""
        config_dir = os.path.join(self.working_dir, "configs")
        if not os.path.exists(config_dir):
            return
            
        for service_name in os.listdir(config_dir):
            service_dir = os.path.join(config_dir, service_name)
            if os.path.isdir(service_dir):
                self._load_service_configs(service_name, service_dir)
    
    def _load_service_configs(self, service_name: str, service_dir: str):
        """Load all versions of config for a specific service."""
        if service_name not in self.configs:
            self.configs[service_name] = {}
            
        for version_file in os.listdir(service_dir):
            if version_file.endswith('.json'):
                version = version_file[:-5]  # Remove .json extension
                with open(os.path.join(service_dir, version_file)) as f:
                    self.configs[service_name][version] = json.load(f)
                    
                # Set the latest version as current if not set
                if service_name not in self.current_versions:
                    self.current_versions[service_name] = version
    
    async def _apply_config(self, service: str, config: dict):
        """Apply configuration to a service."""
        # In a real implementation, this would trigger a service reload
        # or configuration update mechanism
        logger.info(f"Applying config to {service}: {json.dumps(config, indent=2)}")
        
    async def _run_command(self, command: str) -> str:
        """Run a shell command and return its output."""
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
            raise RuntimeError(f"Command failed: {stderr.decode()}")
            
        return stdout.decode()


class MonitoringSystem:
    """Monitors service metrics and detects anomalies."""
    
    def __init__(self, alert_threshold: float = 0.9):
        """Initialize the MonitoringSystem.
        
        Args:
            alert_threshold: Threshold for triggering alerts (0.0 to 1.0)
        """
        self.alerts = []
        self.metrics_history = []
        self.alert_threshold = alert_threshold
        self.metric_baselines = {}
        
    async def process_metrics(self, metrics: Dict):
        """Process and analyze metrics.
        
        Args:
            metrics: Dictionary containing service metrics
        """
        self.metrics_history.append(metrics)
        
        # Update baselines
        self._update_baselines(metrics)
        
        # Check for anomalies
        if self._detect_anomaly(metrics):
            alert = self._create_alert(metrics)
            self.alerts.append(alert)
            await self._notify_team(alert)
    
    def _update_baselines(self, metrics: Dict):
        """Update baseline metrics for anomaly detection."""
        service = metrics.get('service')
        if not service:
            return
            
        if service not in self.metric_baselines:
            self.metric_baselines[service] = {
                'cpu': metrics.get('cpu', 0.0),
                'memory': metrics.get('memory', 0.0),
                'latency': metrics.get('latency_ms', 0.0),
                'error_rate': metrics.get('error_rate', 0.0),
                'sample_count': 1
            }
        else:
            baseline = self.metric_baselines[service]
            # Simple moving average
            alpha = 0.1  # Learning rate
            baseline['cpu'] = (1 - alpha) * baseline['cpu'] + alpha * metrics.get('cpu', 0.0)
            baseline['memory'] = (1 - alpha) * baseline['memory'] + alpha * metrics.get('memory', 0.0)
            baseline['latency'] = (1 - alpha) * baseline['latency'] + alpha * metrics.get('latency_ms', 0.0)
            baseline['error_rate'] = (1 - alpha) * baseline['error_rate'] + alpha * metrics.get('error_rate', 0.0)
            baseline['sample_count'] += 1
    
    def _detect_anomaly(self, metrics: Dict) -> bool:
        """Detect anomalies in metrics.
        
        Returns:
            bool: True if an anomaly is detected, False otherwise
        """
        service = metrics.get('service')
        if not service or service not in self.metric_baselines:
            return False
            
        baseline = self.metric_baselines[service]
        
        # Check for anomalies in different metrics
        cpu_anomaly = (metrics.get('cpu', 0) / max(baseline['cpu'], 0.01)) > 2.0  # 2x CPU
        mem_anomaly = (metrics.get('memory', 0) / max(baseline['memory'], 0.01)) > 1.5  # 1.5x memory
        error_anomaly = metrics.get('error_rate', 0) > (baseline['error_rate'] * 3)  # 3x error rate
        
        return cpu_anomaly or mem_anomaly or error_anomaly
    
    def _create_alert(self, metrics: Dict) -> Dict:
        """Create an alert from anomalous metrics."""
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'service': metrics.get('service', 'unknown'),
            'severity': 'high',
            'message': 'Anomaly detected in service metrics',
            'metrics': metrics,
            'status': 'open'
        }
    
    async def _notify_team(self, alert: Dict):
        """Notify the team about an alert."""
        # In a real implementation, this would send a notification via email, Slack, etc.
        logger.warning(f"ALERT: {alert['message']} for {alert['service']}")
        logger.debug(f"Alert details: {json.dumps(alert, indent=2)}")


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
        self.secret_rotation_probability = 0.01
        self.rolling_update_probability = 0.02
        self.region_outage_probability = 0.005
        self.current_incident = None
        self.last_config_change = {}
        self.active_feature_flags = {}
        self.cloud_events = []
        self.metrics_history = {service: [] for service in self.services}
        
        # Initialize new simulators
        self.config_generator = ConfigChangeGenerator()
        self.cloud_generator = CloudEventGenerator()
        self.version_manager = VersionManager()
        self.rolling_update_simulator = RollingUpdateSimulator(self.version_manager)
        
        # Register all services with initial versions
        for service in self.services:
            self.version_manager.register_service(service, "1.0.0")
        
        # Initialize GNN components
        self.dependency_graph = DependencyGraph()
        self.model = DOSGNN(
            input_dim=4,  # cpu, memory, latency, error_rate
            hidden_dim=64,
            output_dim=1
        )
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
        self.criterion = nn.BCELoss()
        
        # Initialize service dependencies
        self._initialize_dependencies()

    def _initialize_dependencies(self):
        """Initialize the service dependency graph."""
        # Example dependencies - adjust based on your architecture
        dependencies = [
            ("api-gateway", "user-service"),
            ("api-gateway", "product-service"),
            ("api-gateway", "order-service"),
            ("order-service", "payment-service"),
            ("order-service", "inventory-service"),
            ("user-service", "database"),
            ("product-service", "database"),
            ("inventory-service", "database"),
            ("payment-service", "payment-processor")
        ]
        
        for src, tgt in dependencies:
            self.dependency_graph.add_dependency(src, tgt)
            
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
            
            # Update dependency graph with new metrics
            self.dependency_graph.update_metrics(service_name, metrics)
            
            # Keep history size manageable
            if len(self.metrics_history[service_name]) > 100:
                self.metrics_history[service_name].pop(0)
        
        # Train the model and detect anomalies
        await self._train_model()
        await self._detect_anomalies()
        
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
        
    async def _train_model(self):
        """Train the GNN model on the latest metrics."""
        try:
            # Get graph data
            graph_data = self.dependency_graph.get_graph_data()
            
            # Prepare temporal data (last 10 timesteps)
            temporal_data = []
            for service in self.services:
                metrics = self.dependency_graph.get_service_metrics(service, window=10)
                temporal_data.append(metrics)
            
            temporal_data = torch.tensor(np.array(temporal_data), dtype=torch.float32)
            temporal_data = temporal_data.unsqueeze(0)  # Add batch dimension
            
            # Forward pass
            self.model.train()
            self.optimizer.zero_grad()
            
            scores, _ = self.model(graph_data, temporal_data)
            
            # Simple binary classification (anomaly or not)
            # In a real implementation, you'd have labeled data
            # For now, we'll use a simple self-supervised approach
            loss = self.criterion(scores, torch.zeros_like(scores))
            
            # Backward pass
            loss.backward()
            self.optimizer.step()
            
            # Update adaptive threshold
            self.model.update_threshold(scores)
            
        except Exception as e:
            logger.error(f"Error training model: {str(e)}")
    
    async def _detect_anomalies(self):
        """Detect anomalies using the trained model."""
        try:
            self.model.eval()
            graph_data = self.dependency_graph.get_graph_data()
            
            # Prepare temporal data
            temporal_data = []
            for service in self.services:
                metrics = self.dependency_graph.get_service_metrics(service, window=10)
                temporal_data.append(metrics)
            
            temporal_data = torch.tensor(np.array(temporal_data), dtype=torch.float32)
            temporal_data = temporal_data.unsqueeze(0)  # Add batch dimension
            
            with torch.no_grad():
                scores, attn_weights = self.model(graph_data, temporal_data)
                
                # Check for anomalies
                for i, service in enumerate(self.services):
                    if self.model.is_anomaly(scores[i]):
                        logger.warning(f"Anomaly detected in {service}: score={scores[i].item():.4f}")
                        # Trigger alert or remediation
                        self._handle_anomaly(service, scores[i].item())
                        
        except Exception as e:
            logger.error(f"Error detecting anomalies: {str(e)}")
    
    def _handle_anomaly(self, service: str, score: float):
        """Handle a detected anomaly."""
        # Implement your alerting/remediation logic here
        print(f"🚨 ANOMALY DETECTED in {service} (score: {score:.4f})")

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
        """Handle config changes, feature flags, cloud events, secrets rotation, rolling updates, and region outages."""
        # Simulate config changes
        if random.random() < self.config_change_probability:
            service = random.choice(self.services)
            change = self.config_generator.generate_config_change(service)
            self.last_config_change[service] = change
            self._print_event("config", 
                           f"{service}: {change['config_key']} changed from {change['old_value']} to {change['new_value']}", 
                           "yellow")
        
        # Simulate feature flag changes
        if random.random() < self.feature_flag_probability:
            service = random.choice(self.services)
            flag_change = self.config_generator.toggle_feature_flag(service)
            self.active_feature_flags[(service, flag_change['flag'])] = flag_change['enabled']
            status = "enabled" if flag_change['enabled'] else "disabled"
            self._print_event("feature", 
                           f"{service}: {flag_change['flag']} {status}", 
                           "blue")
        
        # Simulate secrets rotation
        if random.random() < self.secret_rotation_probability:
            service = random.choice(self.services)
            rotation = self.config_generator.rotate_secret(service)
            self._print_event("secret", 
                           f"{service}: {rotation['secret_type']} rotated ({rotation['status']})", 
                           "green")
        
        # Simulate rolling updates
        if random.random() < self.rolling_update_probability:
            service = random.choice(self.services)
            current_version = self.version_manager.get_version(service)
            # Generate new version (increment minor version)
            parts = current_version.split('.')
            new_version = f"{parts[0]}.{int(parts[1]) + 1}.{parts[2]}"
            
            rollout = self.rolling_update_simulator.start_rolling_update(
                service, new_version, 
                strategy=random.choice(["rolling", "canary", "blue_green"]),
                batch_size=1,
                total_instances=3
            )
            # Progress the rollout immediately for simulation
            for _ in range(3):  # Complete in 3 batches
                self.rolling_update_simulator.progress_rollout(rollout)
        
        # Simulate region outages
        if random.random() < self.region_outage_probability:
            region = random.choice(self.cloud_generator.regions)
            partial = random.random() > 0.5  # 50% chance of partial outage
            duration = random.randint(30, 120)  # 30-120 seconds
            
            outage = self.cloud_generator.simulate_region_outage(region, duration, partial)
            
            # Schedule recovery
            async def recover_later():
                await asyncio.sleep(duration)
                self.cloud_generator.recover_outage(outage)
            
            asyncio.create_task(recover_later())
        
        # Simulate cloud events
        if random.random() < self.cloud_event_probability:
            cloud_event = self.cloud_generator.generate_cloud_event()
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
    
    async def run_simulation(self, duration_minutes: int = 15):
        """
        Run the simulation for a specified duration.
        
        Args:
            duration_minutes: How long to run the simulation (in minutes)
        """
        logger.info(f"Starting DOS simulation for {duration_minutes} minutes...")
        logger.info(f"Monitoring {len(self.services)} services")
        
        # Print initial banner
        print("\n" + "=" * 100)
        print("🚀 DEPENDENCY OPS SENTINEL (DOS) - SIMULATION MODE")
        print("=" * 100)
        print(f"Duration: {duration_minutes} minutes")
        print(f"Services: {len(self.services)}")
        print(f"Incident Probability: {self.incident_probability * 100:.1f}%")
        print("=" * 100 + "\n")
        
        start_time = datetime.utcnow()
        end_time = start_time + timedelta(minutes=duration_minutes)
        cycle_count = 0
        
        try:
            while datetime.utcnow() < end_time:
                cycle_count += 1
                await self._simulation_cycle()
                
                # Log progress every 30 cycles (approximately 1 minute)
                if cycle_count % 30 == 0:
                    elapsed = (datetime.utcnow() - start_time).total_seconds() / 60
                    remaining = duration_minutes - elapsed
                    logger.info(f"Simulation progress: {elapsed:.1f}/{duration_minutes} minutes elapsed, {remaining:.1f} minutes remaining")
                
        except KeyboardInterrupt:
            logger.info("Simulation interrupted by user")
        except Exception as e:
            logger.error(f"Simulation error: {str(e)}", exc_info=True)
        finally:
            # Print summary
            elapsed_time = (datetime.utcnow() - start_time).total_seconds() / 60
            print("\n" + "=" * 100)
            print("📊 SIMULATION SUMMARY")
            print("=" * 100)
            print(f"Total Runtime: {elapsed_time:.2f} minutes")
            print(f"Total Cycles: {cycle_count}")
            print(f"Services Monitored: {len(self.services)}")
            
            # Count incidents from history
            total_incidents = 0
            if hasattr(self.incident_simulator, 'current_incident') and self.incident_simulator.current_incident:
                total_incidents += 1
            
            print(f"Incidents Detected: {total_incidents}")
            print("=" * 100 + "\n")
            
            logger.info("Simulation completed successfully")

# Add the update_metrics method to IncidentSimulator
setattr(IncidentSimulator, 'update_metrics', IncidentSimulator.update_incident)

async def main():
    """Run the simulation."""
    simulation = DOSSimulation()
    await simulation.run_simulation(duration_minutes=15)  # Run for 15 minutes

class TestScenarios:
    """Predefined test scenarios for the simulation with dependency awareness."""
    
    def __init__(self):
        self.network_partition = NetworkPartitionSimulator()
    
    async def _run_with_network_partition(self, simulation, service_groups, duration=15):
        """Helper method to run a scenario with a network partition."""
        print(f"   • Creating network partition for {duration} seconds...")
        self.network_partition.create_partition(service_groups, duration)
        
        # Update health for all services in the partition
        all_services = [s for group in service_groups for s in group]
        for svc in all_services:
            if svc in simulation.service_generators:
                health = self.network_partition.update_service_health(svc)
                simulation.service_generators[svc].update_dependency_health("network-partition", health)
        
        # Wait for partition to be active
        await asyncio.sleep(5)
        
        # Clean up expired partitions
        self.network_partition.cleanup_expired_partitions()
        
        # Restore health after partition
        for svc in all_services:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("network-partition", 1.0)

    @staticmethod
    async def rolling_update_scenario(simulation):
        """Simulate a rolling update with potential issues."""
        print("\n" + "="*50)
        print("🔄 ROLLING UPDATE SCENARIO")
        print("="*50)
        print("1. Starting rolling update of order-service...")
        
        # Get the order service and its dependencies
        order_service = simulation.service_generators["order-service"]
        dependencies = order_service.dependencies
        
        # Simulate deployment in batches (33% at a time)
        batch_size = max(1, len(dependencies) // 3)
        for i in range(0, len(dependencies), batch_size):
            batch = dependencies[i:i+batch_size]
            print(f"   • Updating batch {i//batch_size + 1}: {', '.join(batch)}")
            for dep in batch:
                simulation.service_generators[dep].update_dependency_health("order-service-update", 0.7)
            await asyncio.sleep(3)
        
        # Simulate potential issues
        if random.random() > 0.3:  # 70% success rate
            print("✅ Update completed successfully")
            for dep in dependencies:
                simulation.service_generators[dep].update_dependency_health("order-service-update", 1.0)
        else:
            print("❌ Issues detected during update, initiating rollback...")
            for dep in reversed(dependencies):  # Rollback in reverse order
                simulation.service_generators[dep].update_dependency_health("order-service-rollback", 0.4)
                await asyncio.sleep(1)
            print("✅ Rollback completed")

    @staticmethod
    async def feature_rollout_scenario(simulation):
        """Simulate a feature flag rollout with monitoring."""
        print("\n" + "="*50)
        print("🚩 FEATURE ROLLOUT SCENARIO")
        print("="*50)
        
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
        print("\n" + "="*50)
        print("☁️ CLOUD OUTAGE SCENARIO")
        print("="*50)
        print("1. Simulating us-east-1 region failure...")
        
        # Find services in the affected region
        affected_services = [
            "api-gateway",
            "user-service",
            "order-service"
        ]
        
        # Simulate outage impact
        for svc in affected_services:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("region-outage", 0.1)
        
        await asyncio.sleep(5)
        print("2. Failover in progress...")
        
        # Simulate failover to another region
        for svc in affected_services:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("region-outage", 0.5)
        
        await asyncio.sleep(5)
        print("3. us-east-1 region restored")
        
        # Restore full health
        for svc in affected_services:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("region-outage", 1.0)
        
        print("✅ Cloud Outage Scenario Complete")

    async def network_partition_scenario(self, simulation):
        """Simulate a network partition between services."""
        print("\n" + "="*50)
        print("🔌 NETWORK PARTITION SCENARIO")
        print("="*50)
        
        # Create two partitions
        partition_a = ["api-gateway", "user-service"]
        partition_b = ["order-service", "payment-service"]
        
        print("1. Creating network partition between services...")
        print(f"   • Partition A: {', '.join(partition_a)}")
        print(f"   • Partition B: {', '.join(partition_b)}")
        
        # Create partition for 15 seconds
        await self._run_with_network_partition(
            simulation, 
            [partition_a, partition_b],
            duration=15
        )
        
        print("✅ Network partition scenario completed")

    @staticmethod
    async def cascading_failure_scenario(simulation):
        """Simulate a cascading failure scenario."""
        print("\n" + "="*50)
        print("🌊 CASCADING FAILURE SCENARIO")
        print("="*50)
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

    @staticmethod
    async def cloud_region_failure_scenario(simulation):
        """Simulate a complete cloud region failure."""
        print("\n" + "="*50)
        print("☁️ CLOUD REGION FAILURE SCENARIO")
        print("="*50)
        
        affected_services = [
            "api-gateway",
            "user-service",
            "order-service",
            "payment-service"
        ]
        
        print("1. Simulating us-east-1 region failure...")
        for svc in affected_services:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("region-outage", 0.0)  # Complete outage
        
        # Show impact
        await asyncio.sleep(5)
        print("2. Initiating failover to us-west-2...")
        
        # Simulate failover
        for svc in affected_services:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("region-failover", 0.6)  # Partial recovery
        
        # Complete recovery
        await asyncio.sleep(5)
        print("3. Services fully restored in us-west-2")
        for svc in affected_services:
            if svc in simulation.service_generators:
                simulation.service_generators[svc].update_dependency_health("region-failover", 1.0)
        
        print("✅ Cloud region failover completed successfully")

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


class GATv2Layer(nn.Module):
    """Graph Attention Network v2 layer with multi-head attention."""
    
    def __init__(self, in_features: int, out_features: int, heads: int = 4, 
                 concat: bool = True, dropout: float = 0.2):
        super().__init__()
        self.gat_conv = GATv2Conv(
            in_channels=in_features,
            out_channels=out_features // heads if concat else out_features,
            heads=heads,
            concat=concat,
            dropout=dropout,
            edge_dim=1  # Edge weights
        )
        self.dropout = nn.Dropout(dropout)
        
    def forward(self, x: torch.Tensor, edge_index: torch.Tensor, 
                edge_attr: torch.Tensor) -> torch.Tensor:
        """Forward pass with edge attributes."""
        x = self.gat_conv(x, edge_index, edge_attr=edge_attr)
        return F.elu(self.dropout(x))


class TemporalAttention(nn.Module):
    """Temporal attention layer for time-series data."""
    
    def __init__(self, input_dim: int, hidden_dim: int, num_heads: int = 4):
        super().__init__()
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_dim,
            num_heads=num_heads,
            dropout=0.2
        )
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.2,
            bidirectional=True
        )
        self.layer_norm = nn.LayerNorm(hidden_dim * 2)  # For bidirectional LSTM
        
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """x shape: (batch_size, seq_len, input_dim)"""
        lstm_out, _ = self.lstm(x)  # (batch_size, seq_len, hidden_dim*2)
        lstm_out = self.layer_norm(lstm_out)
        
        # Self-attention on the time dimension
        attn_out, attn_weights = self.attention(
            lstm_out.transpose(0, 1),  # (seq_len, batch_size, hidden_dim*2)
            lstm_out.transpose(0, 1),
            lstm_out.transpose(0, 1)
        )
        
        return attn_out.transpose(0, 1), attn_weights


class DOSGNN(nn.Module):
    """Dependency-Oriented GNN for anomaly detection."""
    
    def __init__(self, input_dim: int, hidden_dim: int = 64, output_dim: int = 1):
        super().__init__()
        # Graph attention layers
        self.gat1 = GATv2Layer(input_dim, hidden_dim, heads=4)
        self.gat2 = GATv2Layer(hidden_dim, hidden_dim, heads=4, concat=False)
        
        # Temporal attention
        self.temporal_attn = TemporalAttention(input_dim, hidden_dim // 2)
        
        # Output layers
        self.fc = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),  # *2 for bidirectional LSTM
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, output_dim)
        )
        
        # Adaptive thresholding
        self.register_buffer('threshold', torch.tensor(0.0))
        self.mad_estimator = MADEstimator()
        
    def forward(self, data: Data, temporal_data: torch.Tensor) -> torch.Tensor:
        # Graph processing
        x = F.elu(self.gat1(data.x, data.edge_index, data.edge_attr))
        x = F.dropout(x, p=0.2, training=self.training)
        x = self.gat2(x, data.edge_index, data.edge_attr)
        
        # Temporal processing
        # temporal_data shape: (batch_size, seq_len, input_dim)
        temp_out, attn_weights = self.temporal_attn(temporal_data)
        
        # Combine graph and temporal features
        # Use the last timestep's output
        combined = torch.cat([x, temp_out[:, -1, :x.size(1)]], dim=1)
        
        # Anomaly score
        score = torch.sigmoid(self.fc(combined))
        return score, attn_weights
    
    def update_threshold(self, scores: torch.Tensor):
        """Update the adaptive threshold using MAD."""
        scores_np = scores.detach().cpu().numpy()
        self.threshold = torch.tensor(
            self.mad_estimator.update(scores_np),
            device=scores.device
        )
    
    def is_anomaly(self, score: torch.Tensor) -> bool:
        """Check if a score is anomalous based on current threshold."""
        return (score > self.threshold).item()


class MADEstimator:
    """Median Absolute Deviation estimator for adaptive thresholding."""
    
    def __init__(self, window_size: int = 100, threshold: float = 3.0):
        self.window_size = window_size
        self.threshold = threshold
        self.scores = []
        
    def update(self, new_scores: np.ndarray) -> float:
        """Update the threshold using MAD."""
        self.scores.extend(new_scores.flatten())
        self.scores = self.scores[-self.window_size:]
        
        if len(self.scores) < 5:  # Need at least 5 samples
            return np.median(self.scores) + 3 * 1.4826 * np.median(np.abs(self.scores - np.median(self.scores)))
            
        median = np.median(self.scores)
        mad = 1.4826 * np.median(np.abs(self.scores - median))
        return median + self.threshold * mad


if __name__ == "__main__":
    import argparse
    asyncio.run(main())
