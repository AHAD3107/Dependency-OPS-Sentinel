#!/usr/bin/env python3
"""
Quick test script to verify all critical fixes are working.
"""

import sys
import asyncio

def test_impact_analyzer():
    """Test that ImpactAnalyzer can be imported and used."""
    print("Testing ImpactAnalyzer...")
    try:
        from dos.core.analyzer import ImpactAnalyzer
        import numpy as np
        
        analyzer = ImpactAnalyzer()
        result = analyzer.analyze_impact(
            anomaly_scores=np.array([0.95]),
            root_cause_probs=np.array([0.9]),
            metadata={'component': 'test-service'}
        )
        
        assert result['severity'] == 'critical'
        assert result['anomaly_score'] == 0.95
        assert len(result['recommendations']) > 0
        
        print("✅ ImpactAnalyzer working correctly")
        return True
    except Exception as e:
        print(f"❌ ImpactAnalyzer test failed: {e}")
        return False

def test_simulation_imports():
    """Test that simulation can be imported with all dependencies."""
    print("\nTesting simulation imports...")
    try:
        # Import the simulation module
        import sys
        sys.path.insert(0, 'simulations')
        
        # These should not raise ImportError
        import demo_simulation
        
        # Check that logger exists
        assert hasattr(demo_simulation, 'logger')
        
        # Check that classes exist
        assert hasattr(demo_simulation, 'DOSSimulation')
        assert hasattr(demo_simulation, 'LoadTestScenario')
        assert hasattr(demo_simulation, 'ChaosExperiment')
        assert hasattr(demo_simulation, 'ConfigManager')
        
        print("✅ All simulation imports working correctly")
        return True
    except Exception as e:
        print(f"❌ Simulation import test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_load_test_scenario():
    """Test LoadTestScenario methods."""
    print("\nTesting LoadTestScenario...")
    try:
        import sys
        sys.path.insert(0, 'simulations')
        from demo_simulation import LoadTestScenario
        
        scenario = LoadTestScenario("http://localhost:8000")
        
        # Check that all methods exist
        assert hasattr(scenario, '_get_products')
        assert hasattr(scenario, '_view_product')
        assert hasattr(scenario, '_add_to_cart')
        assert hasattr(scenario, '_checkout')
        assert hasattr(scenario, 'close')
        
        print("✅ LoadTestScenario methods exist")
        return True
    except Exception as e:
        print(f"❌ LoadTestScenario test failed: {e}")
        return False

def test_chaos_experiment():
    """Test ChaosExperiment with simulated mode."""
    print("\nTesting ChaosExperiment...")
    try:
        import sys
        sys.path.insert(0, 'simulations')
        from demo_simulation import ChaosExperiment
        
        # Test with no k8s_client (simulated mode)
        chaos = ChaosExperiment()
        assert chaos.simulated_mode == True
        
        # Test with mock k8s_client
        class MockK8sClient:
            pass
        
        chaos_real = ChaosExperiment(MockK8sClient())
        assert chaos_real.simulated_mode == False
        
        print("✅ ChaosExperiment working correctly")
        return True
    except Exception as e:
        print(f"❌ ChaosExperiment test failed: {e}")
        return False

async def test_simulation_run():
    """Test that DOSSimulation has run_simulation method."""
    print("\nTesting DOSSimulation.run_simulation()...")
    try:
        import sys
        sys.path.insert(0, 'simulations')
        from demo_simulation import DOSSimulation
        
        simulation = DOSSimulation()
        
        # Check that run_simulation method exists
        assert hasattr(simulation, 'run_simulation')
        assert callable(simulation.run_simulation)
        
        print("✅ DOSSimulation.run_simulation() method exists")
        return True
    except Exception as e:
        print(f"❌ DOSSimulation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("=" * 60)
    print("CRITICAL FIXES VERIFICATION")
    print("=" * 60)
    
    results = []
    
    # Run synchronous tests
    results.append(test_impact_analyzer())
    results.append(test_simulation_imports())
    results.append(test_load_test_scenario())
    results.append(test_chaos_experiment())
    
    # Run async test
    results.append(asyncio.run(test_simulation_run()))
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("✅ All critical fixes verified successfully!")
        return 0
    else:
        print(f"❌ {total - passed} test(s) failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
