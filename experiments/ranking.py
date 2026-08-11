"""Experiment ranking runtime."""

from __future__ import annotations

from experiments.models import ExperimentResult, RankedExperimentResult, RankingCriterion


class ExperimentRankingRuntime:
    """Ranks experiments using configurable criteria and engineering score."""

    DEFAULT_CRITERIA = (
        RankingCriterion("engineering_score", 0.40, True),
        RankingCriterion("items_per_hour", 0.20, True),
        RankingCriterion("cycle_time", 0.10, False),
        RankingCriterion("lead_time", 0.10, False),
        RankingCriterion("queue_waiting_time", 0.05, False),
        RankingCriterion("blocking_time", 0.05, False),
        RankingCriterion("starvation_time", 0.05, False),
        RankingCriterion("truck_fill_percent", 0.05, True),
    )

    def rank(
        self,
        results: tuple[ExperimentResult, ...],
        criteria: tuple[RankingCriterion, ...] | None = None,
    ) -> tuple[RankedExperimentResult, ...]:
        selected = criteria or self.DEFAULT_CRITERIA
        scored = [(result, self._score(result, selected)) for result in results]
        scored.sort(key=lambda item: (-item[1][0], item[0].scenario_id, item[0].replication_index))
        return tuple(
            RankedExperimentResult(
                rank=index,
                result_id=f"{result.experiment_id}:{result.scenario_id}:{result.replication_index}",
                scenario_id=result.scenario_id,
                score=score,
                criteria_scores=criteria_scores,
                status=result.status,
            )
            for index, (result, (score, criteria_scores)) in enumerate(scored, start=1)
        )

    def _score(self, result: ExperimentResult, criteria: tuple[RankingCriterion, ...]) -> tuple[float, dict[str, float]]:
        criteria_scores: dict[str, float] = {}
        total = 0.0
        for criterion in criteria:
            raw = result.engineering_score if criterion.metric == "engineering_score" else result.kpi_value(criterion.metric)
            normalized = raw if criterion.higher_is_better else 1.0 / (1.0 + max(0.0, raw))
            weighted = normalized * criterion.weight
            criteria_scores[criterion.metric] = weighted
            total += weighted
        warning_penalty = len(result.warnings) * 0.01
        if result.validation.get("validation_status") != "passed":
            warning_penalty += 1.0
        return max(0.0, total - warning_penalty), criteria_scores
