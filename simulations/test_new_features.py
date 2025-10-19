#!/usr/bin/env python3
"""
Test script to demonstrate new simulation features:
- Rolling updates
- Version management
- Secrets rotation
- Region outages
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from datetime import datetime
import logging

# Import the new classes
from simulations.demo_simulation import (
    VersionManager,
    RollingUpdateSimulator,
    ConfigChangeGenerator,
    CloudEventGenerator
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_version_management():
    """Test version management features."""
    print("\n" + "="*60)
    print("Testing Version Management")
    print("="*60)
    
    vm = VersionManager()
    
    # Register services
    services = ["api-gateway", "user-service", "payment-service"]
    for service in services:
        vm.register_service(service, "1.0.0")
        print(f"✅ Registered {service} v1.0.0")
    
    # Update versions
    vm.update_version("api-gateway", "1.1.0")
    vm.update_version("user-service", "1.2.0")
    vm.update_version("payment-service", "2.0.0")
    
    # Check compatibility
    print(f"\n🔍 Compatibility checks:")
    print(f"  api-gateway ↔ user-service: {vm.check_compatibility('api-gateway', 'user-service')}")
    print(f"  api-gateway ↔ payment-service: {vm.check_compatibility('api-gateway', 'payment-service')}")
    
    # Show version history
    print(f"\n📜 Version history for api-gateway:")
    for version_info in vm.version_history["api-gateway"]:
        if 'version' in version_info:
            print(f"  - v{version_info['version']} deployed at {version_info['deployed_at']}")
        else:
            print(f"  - {version_info['old_version']} → {version_info['new_version']} deployed at {version_info['deployed_at']}")


def test_rolling_updates():
    """Test rolling update simulation."""
    print("\n" + "="*60)
    print("Testing Rolling Updates")
    print("="*60)
    
    vm = VersionManager()
    vm.register_service("order-service", "1.0.0")
    
    rus = RollingUpdateSimulator(vm)
    
    # Test rolling update
    print("\n🔄 Starting rolling update...")
    rollout = rus.start_rolling_update(
        service="order-service",
        new_version="1.1.0",
        strategy="rolling",
        batch_size=1,
        total_instances=3
    )
    
    print(f"  Rollout ID: {rollout['rollout_id']}")
    print(f"  Strategy: {rollout['strategy']}")
    print(f"  Total instances: {rollout['total_instances']}")
    
    # Progress through batches
    print("\n📊 Progressing rollout:")
    while rollout["status"] == "in_progress":
        rollout = rus.progress_rollout(rollout)
        print(f"  Batch {rollout['current_batch']}: {rollout['instances_updated']}/{rollout['total_instances']} updated, "
              f"{rollout['instances_healthy']} healthy")
    
    print(f"\n✅ Final status: {rollout['status']}")
    print(f"📦 Current version: {vm.get_version('order-service')}")
    
    # Test canary deployment
    print("\n🐤 Starting canary deployment...")
    canary_rollout = rus.start_rolling_update(
        service="order-service",
        new_version="1.2.0",
        strategy="canary",
        batch_size=1,
        total_instances=5
    )
    
    for _ in range(5):
        rus.progress_rollout(canary_rollout)
    
    print(f"✅ Canary deployment: {canary_rollout['status']}")


def test_secrets_rotation():
    """Test secrets rotation."""
    print("\n" + "="*60)
    print("Testing Secrets Rotation")
    print("="*60)
    
    config_gen = ConfigChangeGenerator()
    
    services = ["database", "api-gateway", "payment-service"]
    
    print("\n🔐 Rotating secrets:")
    for service in services:
        rotation = config_gen.rotate_secret(service)
        print(f"\n  Service: {rotation['service']}")
        print(f"  Secret type: {rotation['secret_type']}")
        print(f"  Old version: {rotation['old_version']}")
        print(f"  New version: {rotation['new_version']}")
        print(f"  Next rotation: {rotation['next_rotation']}")
        print(f"  Status: {rotation['status']}")


def test_region_outages():
    """Test region outage simulation."""
    print("\n" + "="*60)
    print("Testing Region Outages")
    print("="*60)
    
    cloud_gen = CloudEventGenerator()
    
    # Test partial outage
    print("\n⚠️  Simulating partial region outage:")
    outage1 = cloud_gen.simulate_region_outage("us-west-1", duration=60, partial=True)
    print(f"  Region: {outage1['region']}")
    print(f"  Affected AZs: {outage1['affected_azs']}")
    print(f"  Severity: {outage1['severity']}")
    print(f"  Duration: {outage1['duration_seconds']}s")
    print(f"  Region health: {cloud_gen.get_region_health('us-west-1'):.2%}")
    
    # Test full outage
    print("\n🚨 Simulating full region outage:")
    outage2 = cloud_gen.simulate_region_outage("eu-west-1", duration=120, partial=False)
    print(f"  Region: {outage2['region']}")
    print(f"  Affected AZs: {outage2['affected_azs']}")
    print(f"  Severity: {outage2['severity']}")
    print(f"  Duration: {outage2['duration_seconds']}s")
    print(f"  Region health: {cloud_gen.get_region_health('eu-west-1'):.2%}")
    
    # Recover outages
    print("\n✅ Recovering outages:")
    cloud_gen.recover_outage(outage1)
    print(f"  us-west-1 health: {cloud_gen.get_region_health('us-west-1'):.2%}")
    
    cloud_gen.recover_outage(outage2)
    print(f"  eu-west-1 health: {cloud_gen.get_region_health('eu-west-1'):.2%}")
    
    # Show all region health
    print("\n🌍 All regions health:")
    for region in cloud_gen.regions:
        health = cloud_gen.get_region_health(region)
        status = "🟢" if health == 1.0 else "🟡" if health > 0.5 else "🔴"
        print(f"  {status} {region}: {health:.2%}")


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("DOS Simulation - New Features Test")
    print("="*60)
    
    try:
        test_version_management()
        test_rolling_updates()
        test_secrets_rotation()
        test_region_outages()
        
        print("\n" + "="*60)
        print("✅ All tests completed successfully!")
        print("="*60 + "\n")
        
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
