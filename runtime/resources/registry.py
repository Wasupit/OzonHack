"""Registry that owns resource lifecycle."""

from __future__ import annotations

from runtime.contracts.errors import InvariantViolation
from runtime.resources.resource import Resource, ResourceState


class ResourceRegistry:
    """Single owner for all resource state."""

    _ALLOWED_TRANSITIONS: dict[ResourceState, set[ResourceState]] = {
        ResourceState.IDLE: {ResourceState.RESERVED, ResourceState.BUSY, ResourceState.BLOCKED, ResourceState.FAILED},
        ResourceState.RESERVED: {ResourceState.BUSY, ResourceState.IDLE, ResourceState.FAILED},
        ResourceState.BUSY: {ResourceState.IDLE, ResourceState.BLOCKED, ResourceState.FAILED},
        ResourceState.BLOCKED: {ResourceState.IDLE, ResourceState.FAILED},
        ResourceState.FAILED: {ResourceState.REPAIR},
        ResourceState.REPAIR: {ResourceState.IDLE},
    }

    def __init__(self) -> None:
        self._resources: dict[str, Resource] = {}

    def register(self, resource: Resource) -> None:
        if resource.resource_id in self._resources:
            raise InvariantViolation(f"duplicate resource id: {resource.resource_id}")
        self._resources[resource.resource_id] = resource

    def get(self, resource_id: str) -> Resource:
        try:
            return self._resources[resource_id]
        except KeyError as exc:
            raise InvariantViolation(f"resource not found: {resource_id}") from exc

    def exists(self, resource_id: str) -> bool:
        return resource_id in self._resources

    def transition(self, resource_id: str, state: ResourceState) -> Resource:
        resource = self.get(resource_id)
        if state != resource.state and state not in self._ALLOWED_TRANSITIONS[resource.state]:
            raise InvariantViolation(f"invalid resource transition: {resource.state} -> {state}")
        updated = resource.with_state(state)
        self._resources[resource_id] = updated
        return updated

    def set_occupied_capacity(self, resource_id: str, occupied_capacity: int) -> Resource:
        resource = self.get(resource_id)
        updated = resource.with_state(resource.state, occupied_capacity=occupied_capacity)
        self._resources[resource_id] = updated
        return updated

    def resources(self) -> tuple[Resource, ...]:
        return tuple(self._resources.values())

    def clear(self) -> None:
        self._resources.clear()
