"""Runtime exceptions used by the deterministic kernel."""


class SimulationRuntimeError(Exception):
    """Base class for runtime failures that must stop execution."""


class RuntimeConfigurationError(SimulationRuntimeError):
    """Raised when the runtime is configured with missing or invalid contracts."""


class InvariantViolation(SimulationRuntimeError):
    """Raised when a runtime invariant is violated."""
