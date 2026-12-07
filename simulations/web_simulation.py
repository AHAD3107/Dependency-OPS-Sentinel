#!/usr/bin/env python3
"""
Web-enabled simulation that broadcasts metrics to the live dashboard.
Run this alongside the API server to see real-time monitoring.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
from datetime import datetime

import aiohttp

from simulations.demo_simulation import DOSSimulation

# Send the API key if the server has authentication enabled (same variable as the server)
API_HEADERS = {"X-API-Key": os.environ["AUTH_API_KEY"]} if os.environ.get("AUTH_API_KEY") else {}
_warned_unauthorized = False


def _warn_if_unauthorized(status: int) -> None:
    """Print a one-time hint when the API rejects our key."""
    global _warned_unauthorized
    if status == 401 and not _warned_unauthorized:
        _warned_unauthorized = True
        print("⚠️  API rejected the request (401). Set AUTH_API_KEY to the server's API key.")


class WebEnabledSimulation(DOSSimulation):
    """Enhanced simulation that broadcasts to web dashboard."""

    def __init__(self, api_url="http://localhost:8000"):
        super().__init__()
        self.api_url = api_url
        self.ws_connections = []
        self.duration_minutes = 5
        self.incident_probability = 0.1

    async def broadcast_metrics(self, metrics_data):
        """Broadcast metrics to all connected WebSocket clients."""
        try:
            async with aiohttp.ClientSession() as session:
                # Try to broadcast via HTTP endpoint (fallback)
                async with session.post(
                    f"{self.api_url}/broadcast",
                    json=metrics_data,
                    headers=API_HEADERS,
                    timeout=aiohttp.ClientTimeout(total=1),
                ) as response:
                    _warn_if_unauthorized(response.status)
        except Exception as e:
            # Silently fail if API is not available
            pass

    async def run_with_broadcast(self):
        """Run simulation with web broadcasting."""
        print(f"\n{'='*80}")
        print(f"🚀 DEPENDENCY OPS SENTINEL (DOS) - WEB MONITORING MODE")
        print(f"{'='*80}")
        print(f"Duration: {self.duration_minutes} minutes")
        print(f"Services: {len(self.services)}")
        print(f"Incident Probability: {self.incident_probability * 100}%")
        print(f"Dashboard: {self.api_url}")
        print(f"{'='*80}\n")

        start_time = asyncio.get_event_loop().time()
        end_time = start_time + (self.duration_minutes * 60)

        cycle_count = 0

        while asyncio.get_event_loop().time() < end_time:
            cycle_count += 1
            timestamp = datetime.utcnow()

            # Update dependency health
            await self._update_dependency_health()

            # Generate metrics for all services
            all_metrics = {}
            for service_name in self.services:
                generator = self.service_generators[service_name]
                metrics = generator.generate_metrics(timestamp)

                # Apply incident effects if active
                # (only while active, so the resolution below is detected and logged)
                if self._check_incident_status() == "active":
                    if service_name == self.incident_simulator.current_incident["service"]:
                        metrics = self.incident_simulator.update_metrics(metrics)

                all_metrics[service_name] = metrics
                self.metrics_history[service_name].append(metrics)
                self.dependency_graph.update_metrics(service_name, metrics)

            # Broadcast to web dashboard
            await self.broadcast_metrics(
                {
                    "type": "metrics",
                    "timestamp": timestamp.isoformat(),
                    "services": all_metrics,
                    "cycle": cycle_count,
                }
            )

            # Check for incidents
            incident_status = self._check_incident_status()

            if incident_status == "resolved":
                incident = self.incident_simulator.current_incident
                self.incident_simulator.current_incident = None
                self.incident_simulator.incident_end_time = None
                log_msg = f"✅ INCIDENT RESOLVED: {incident['type']} in {incident['service']}"
                print(f"\n{log_msg}")

                await self.broadcast_metrics(
                    {
                        "type": "log",
                        "message": log_msg,
                        "level": "success",
                        "timestamp": timestamp.isoformat(),
                    }
                )

            elif not self.incident_simulator.current_incident:
                # Try to trigger new incident
                import random

                if random.random() < self.incident_probability:
                    incident = self.incident_simulator.trigger_incident(self.services)
                    # The dashboard reads incident["duration"]
                    incident["duration"] = incident.get("duration_seconds", 0)
                    log_msg = f"🚨 INCIDENT: {incident['type']} in {incident['service']} (Duration: {incident['duration']}s)"
                    print(f"\n{log_msg}")

                    await self.broadcast_metrics(
                        {
                            "type": "incident",
                            "incident": incident,
                            "timestamp": timestamp.isoformat(),
                        }
                    )

                    await self.broadcast_metrics(
                        {
                            "type": "log",
                            "message": log_msg,
                            "level": "incident",
                            "timestamp": timestamp.isoformat(),
                        }
                    )

            # Display current status
            self._display_status(all_metrics, timestamp, cycle_count)

            await asyncio.sleep(2)

        print(f"\n{'='*80}")
        print(f"✅ Simulation completed!")
        print(f"Total cycles: {cycle_count}")
        print(f"{'='*80}\n")

    def _check_incident_status(self):
        """Return "resolved" when the current incident has run its course, "active", or None."""
        if not self.incident_simulator.current_incident:
            return None
        end_time = self.incident_simulator.incident_end_time
        if end_time is not None and datetime.utcnow() >= end_time:
            return "resolved"
        return "active"

    def _display_status(self, all_metrics, timestamp, cycle):
        """Display current status in terminal."""
        # Clear previous lines (simple version)
        print(f"\r[Cycle {cycle}] {timestamp.strftime('%H:%M:%S')} | ", end="")

        # Show incident status
        if self.incident_simulator.current_incident:
            incident = self.incident_simulator.current_incident
            end_time = self.incident_simulator.incident_end_time
            remaining = (end_time - datetime.utcnow()).total_seconds() if end_time else 0
            print(
                f"🚨 ACTIVE: {incident['type']} in {incident['service']} ({int(remaining)}s left)",
                end="",
            )
        else:
            # Show summary of service health
            healthy = sum(
                1 for m in all_metrics.values() if m["cpu_usage"] < 70 and m["error_rate"] < 2
            )
            print(f"✅ {healthy}/{len(all_metrics)} services healthy", end="")

        print("", flush=True)


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="DOS Web-Enabled Simulation")
    parser.add_argument("--duration", type=int, default=5, help="Simulation duration in minutes")
    parser.add_argument(
        "--incident-probability", type=float, default=0.1, help="Probability of incident per cycle"
    )
    parser.add_argument(
        "--api-url", type=str, default="http://localhost:8000", help="API server URL"
    )

    args = parser.parse_args()

    # Check if API is running
    try:
        import aiohttp

        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{args.api_url}/health", timeout=aiohttp.ClientTimeout(total=2)
            ) as response:
                if response.status == 200:
                    print(f"✅ Connected to API server at {args.api_url}")
                else:
                    print(f"⚠️  API server responded with status {response.status}")
    except Exception as e:
        print(f"⚠️  Could not connect to API server at {args.api_url}")
        print(f"   Make sure to start the API server first:")
        print(f"   python -m uvicorn dos_sentinel.api.app:app --reload")
        print(f"\n   Continuing anyway (metrics won't be broadcast)...\n")

    # Run simulation
    sim = WebEnabledSimulation(api_url=args.api_url)
    sim.duration_minutes = args.duration
    sim.incident_probability = args.incident_probability

    await sim.run_with_broadcast()


if __name__ == "__main__":
    asyncio.run(main())
