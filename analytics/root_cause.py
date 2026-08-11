"""Root cause analysis runtime and dependency graph."""

from __future__ import annotations

from analytics.models import Bottleneck, EngineeringConstraint, RootCauseAnalysis, RootCauseNode


class RootCauseRuntime:
    """Explains why a bottleneck appeared using constraint evidence."""

    def analyze(
        self,
        bottlenecks: tuple[Bottleneck, ...],
        constraints: tuple[EngineeringConstraint, ...],
    ) -> tuple[RootCauseAnalysis, ...]:
        constraint_by_id = {constraint.constraint_id: constraint for constraint in constraints}
        analyses: list[RootCauseAnalysis] = []
        for bottleneck in bottlenecks:
            linked = [constraint_by_id[constraint_id] for constraint_id in bottleneck.constraints if constraint_id in constraint_by_id]
            root = self._tree_for(bottleneck, linked)
            analyses.append(
                RootCauseAnalysis(
                    bottleneck_id=bottleneck.bottleneck_id,
                    root=root,
                    propagation_depth=self._depth(root),
                    affected_resources=tuple(sorted({resource for constraint in linked for resource in constraint.affected_resources})),
                    affected_operations=tuple(sorted({process for constraint in linked for process in constraint.affected_processes})),
                    affected_buffers=tuple(sorted({constraint.source_id for constraint in linked if constraint.source_type == "buffer"})),
                    affected_kpi=bottleneck.affected_kpi,
                )
            )
        return tuple(analyses)

    def dependency_graph(self, constraints: tuple[EngineeringConstraint, ...]) -> dict[str, tuple[str, ...]]:
        graph: dict[str, set[str]] = {}
        for constraint in constraints:
            source = f"{constraint.source_type}:{constraint.source_id}"
            for process in constraint.affected_processes:
                graph.setdefault(source, set()).add(f"process:{process}")
            for resource in constraint.affected_resources:
                graph.setdefault(f"process:{constraint.affected_processes[0] if constraint.affected_processes else 'unknown'}", set()).add(f"resource:{resource}")
            for kpi in constraint.affected_kpi:
                graph.setdefault(source, set()).add(f"kpi:{kpi}")
        return {key: tuple(sorted(value)) for key, value in graph.items()}

    def _tree_for(self, bottleneck: Bottleneck, constraints: list[EngineeringConstraint]) -> RootCauseNode:
        children: list[RootCauseNode] = []
        for constraint in constraints:
            finite_node = RootCauseNode(
                node_id=f"{constraint.constraint_id}-finite",
                label=f"Finite {constraint.source_type}: {constraint.source_id}",
                node_type="constraint",
                evidence=constraint.evidence,
                children=(
                    RootCauseNode(
                        node_id=f"{constraint.constraint_id}-impact",
                        label=f"Affects {', '.join(constraint.affected_kpi)}",
                        node_type="impact",
                        evidence={"impact": constraint.impact, "severity": constraint.severity.value},
                    ),
                ),
            )
            children.append(finite_node)
        if not children:
            children.append(RootCauseNode("no-constraint", "No linked constraint evidence", "unknown"))
        return RootCauseNode(
            node_id=f"{bottleneck.bottleneck_id}-root",
            label=f"{bottleneck.source_type} bottleneck at {bottleneck.source_id}",
            node_type="bottleneck",
            evidence={"impact_score": bottleneck.impact_score, "confidence": bottleneck.confidence},
            children=tuple(children),
        )

    def _depth(self, node: RootCauseNode) -> int:
        if not node.children:
            return 1
        return 1 + max(self._depth(child) for child in node.children)
