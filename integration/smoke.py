"""Smoke simulation entry point for P4.5 validation."""

from __future__ import annotations

from integration.bootstrap import SimulationBootstrap
from integration.engine import SimulationRunResult


def run_smoke_simulation(*, seed: int = 20260707, inbound_pallets: int = 2) -> SimulationRunResult:
    """Execute the minimal operational Baseline_100k smoke scenario."""

    return SimulationBootstrap(seed=seed, inbound_pallets=inbound_pallets).build().run()
