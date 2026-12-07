#!/usr/bin/env python3
"""
Launcher script for DOS Live Monitoring Dashboard.
Starts both the API server and simulation in parallel.
"""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import requests

# Run everything from the repository root so relative paths resolve
REPO_ROOT = Path(__file__).resolve().parent.parent
os.chdir(REPO_ROOT)


def check_dependencies():
    """Check if required packages are installed."""
    try:
        import aiohttp
        import fastapi
        import uvicorn

        return True
    except ImportError:
        print("📦 Installing required packages...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "fastapi", "uvicorn", "aiohttp", "websockets"],
            check=True,
        )
        return True


def kill_port(port):
    """Kill any process using the specified port."""
    try:
        if sys.platform == "darwin" or sys.platform == "linux":
            subprocess.run(
                f"lsof -ti:{port} | xargs kill -9", shell=True, stderr=subprocess.DEVNULL
            )
    except:
        pass


def start_api_server():
    """Start the FastAPI server."""
    print("🌐 Starting API server on http://localhost:8000")

    # Kill any existing process on port 8000
    kill_port(8000)

    # Start uvicorn
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "dos_sentinel.api.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
            "--log-level",
            "warning",
        ],
        # Don't capture output into a pipe nobody reads: once the pipe buffer fills,
        # the server blocks. Warnings and errors still reach the terminal via stderr.
        stdout=subprocess.DEVNULL,
    )

    # Wait for server to start
    for i in range(10):
        try:
            response = requests.get("http://localhost:8000/health", timeout=1)
            if response.status_code == 200:
                print("✅ API server running")
                print("📊 Dashboard: http://localhost:8000")
                return process
        except:
            time.sleep(1)

    print("❌ Failed to start API server")
    process.kill()
    return None


def start_simulation(duration=10):
    """Start the simulation."""
    print(f"\n🎮 Starting simulation (duration: {duration} minutes)...")
    print("=" * 80)

    process = subprocess.Popen(
        [sys.executable, "simulations/web_simulation.py", "--duration", str(duration)],
        stdout=sys.stdout,
        stderr=sys.stderr,
    )

    return process


def main():
    """Main entry point."""
    print("\n" + "=" * 80)
    print("🚀 DEPENDENCY OPS SENTINEL - LIVE MONITORING DASHBOARD")
    print("=" * 80 + "\n")

    # Check dependencies
    if not check_dependencies():
        print("❌ Failed to install dependencies")
        return 1

    # Parse arguments
    duration = 10
    if len(sys.argv) > 1:
        try:
            duration = int(sys.argv[1])
        except ValueError:
            print(f"Invalid duration: {sys.argv[1]}")
            return 1

    api_process = None
    sim_process = None

    try:
        # Start API server
        api_process = start_api_server()
        if not api_process:
            return 1

        time.sleep(2)

        # Start simulation
        sim_process = start_simulation(duration)

        # Wait for simulation to complete
        sim_process.wait()

        print("\n" + "=" * 80)
        print("✅ Simulation completed!")
        print("=" * 80)

    except KeyboardInterrupt:
        print("\n\n🛑 Interrupted by user")

    finally:
        # Cleanup
        print("\n🧹 Cleaning up...")

        if sim_process:
            sim_process.terminate()
            try:
                sim_process.wait(timeout=5)
            except:
                sim_process.kill()

        if api_process:
            api_process.terminate()
            try:
                api_process.wait(timeout=5)
            except:
                api_process.kill()

        print("✅ Done!\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
