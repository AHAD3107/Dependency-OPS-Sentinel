"""Smoke test for the simulation that drives the live dashboard (used by scripts/run_dashboard.py)."""

import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simulations.web_simulation import WebEnabledSimulation  # noqa: E402


def test_web_simulation_runs_incident_lifecycle(monkeypatch):
    """Incidents are triggered, resolved and broadcast without errors."""
    sim = WebEnabledSimulation(api_url="http://127.0.0.1:9")  # nothing listening
    sim.duration_minutes = 0.1  # ~6 seconds, 3 cycles
    sim.incident_probability = 1.0

    sent = []

    async def capture(message):
        sent.append(message)

    monkeypatch.setattr(sim, "broadcast_metrics", capture)

    original = sim.incident_simulator.trigger_incident

    def short_incident(services):
        incident = original(services)
        sim.incident_simulator.incident_end_time = datetime.utcnow() + timedelta(seconds=1)
        return incident

    monkeypatch.setattr(sim.incident_simulator, "trigger_incident", short_incident)

    asyncio.run(sim.run_with_broadcast())

    types = [m["type"] for m in sent]
    assert "metrics" in types
    assert "incident" in types
    incident = next(m["incident"] for m in sent if m["type"] == "incident")
    assert "duration" in incident  # read by the dashboard
    assert any(m["type"] == "log" and "RESOLVED" in m["message"] for m in sent)
