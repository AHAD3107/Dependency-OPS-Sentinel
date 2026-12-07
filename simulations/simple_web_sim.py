#!/usr/bin/env python3
"""
Simple web-enabled simulation that works with the existing demo_simulation.
"""

import asyncio
import os
import sys
from pathlib import Path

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


async def broadcast_metrics(api_url, data):
    """Broadcast metrics to the dashboard."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{api_url}/broadcast",
                json=data,
                headers=API_HEADERS,
                timeout=aiohttp.ClientTimeout(total=1),
            ) as response:
                _warn_if_unauthorized(response.status)
    except:
        pass  # Silently fail if API not available


async def run_with_monitoring(duration_minutes=5, api_url="http://localhost:8000"):
    """Run simulation with web monitoring."""
    print(f"\n{'='*80}")
    print(f"🚀 DEPENDENCY OPS SENTINEL - WEB MONITORING")
    print(f"{'='*80}")
    print(f"Duration: {duration_minutes} minutes")
    print(f"Dashboard: {api_url}")
    print("Open http://localhost:8000 in your browser to view live metrics")
    print(f"{'='*80}\n")

    # Create simulation
    sim = DOSSimulation()

    # Monkey-patch to intercept metrics
    original_display = sim._display_status if hasattr(sim, "_display_status") else None

    async def display_and_broadcast(all_metrics, timestamp, cycle):
        """Display status and broadcast to web."""
        # Broadcast metrics
        await broadcast_metrics(
            api_url,
            {
                "type": "metrics",
                "timestamp": timestamp.isoformat(),
                "services": all_metrics,
                "cycle": cycle,
            },
        )

        # Original display
        if original_display:
            original_display(all_metrics, timestamp, cycle)
        else:
            # Simple display
            print(f"\r[Cycle {cycle}] {timestamp.strftime('%H:%M:%S')} | ", end="", flush=True)

    # Replace display method
    sim._display_status = display_and_broadcast

    # Run simulation
    await sim.run_simulation(duration_minutes=duration_minutes)


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="DOS Web-Enabled Simulation")
    parser.add_argument("--duration", type=int, default=5, help="Duration in minutes")
    parser.add_argument("--api-url", type=str, default="http://localhost:8000", help="API URL")

    args = parser.parse_args()

    # Check API connection
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{args.api_url}/health", timeout=aiohttp.ClientTimeout(total=2)
            ) as response:
                if response.status == 200:
                    print(f"✅ Connected to API server")
                else:
                    print(f"⚠️  API server responded with status {response.status}")
    except Exception as e:
        print(f"⚠️  Could not connect to API server")
        print(f"   Make sure to run: python -m uvicorn dos_sentinel.api.app:app --reload")
        print(f"   Continuing anyway...\n")

    await run_with_monitoring(args.duration, args.api_url)


if __name__ == "__main__":
    asyncio.run(main())
