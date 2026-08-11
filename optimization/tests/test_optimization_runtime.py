"""Focused P9 optimization runtime validation."""

from __future__ import annotations

import json
import unittest
from dataclasses import replace

from experiments import ScenarioDefinition, SeedPolicy
from optimization import (
    CandidateGenerationMethod,
    CandidateGenerationPolicy,
    CandidateGeneratorRuntime,
    CandidateRuntime,
    CandidateStatus,
    CandidateValidationRuntime,
    ConstraintStatus,
    DecisionVariable,
    DecisionVariableType,
    ObjectiveDirection,
    ObjectiveRuntime,
    ObjectiveType,
    OptimizationAlgorithmRegistry,
    OptimizationConstraint,
    OptimizationConstraintRuntime,
    OptimizationConstraintType,
    OptimizationObjective,
    OptimizationProblemDefinition,
    OptimizationRuntime,
)


def build_problem(
    *,
    problem_id: str = "p9-smoke",
    method: CandidateGenerationMethod = CandidateGenerationMethod.GRID_SEARCH,
    max_candidates: int = 3,
) -> OptimizationProblemDefinition:
    return OptimizationProblemDefinition(
        problem_id=problem_id,
        problem_name="P9 Smoke",
        description="Small deterministic optimization run",
        baseline_scenario=ScenarioDefinition("baseline", "Baseline"),
        decision_variables=(
            DecisionVariable("operator_count", DecisionVariableType.INTEGER, lower_bound=20, upper_bound=21, default=20),
        ),
        objectives=(
            OptimizationObjective("engineering", ObjectiveType.MAXIMIZE_ENGINEERING_SCORE, ObjectiveDirection.MAXIMIZE, 0.50),
            OptimizationObjective("throughput", ObjectiveType.MAXIMIZE_THROUGHPUT, ObjectiveDirection.MAXIMIZE, 0.25),
            OptimizationObjective("cycle", ObjectiveType.MINIMIZE_CYCLE_TIME, ObjectiveDirection.MINIMIZE, 0.25),
        ),
        constraints=(
            OptimizationConstraint(
                "engineering-minimum",
                "engineering_score",
                OptimizationConstraintType.PERFORMANCE_MINIMUM,
                lower_bound=1.0,
            ),
        ),
        candidate_generation_policy=CandidateGenerationPolicy(
            method=method,
            max_candidates=max_candidates,
            parameter_ranges={"operator_count": (20, 21)},
            random_seed=123,
            include_baseline=True,
        ),
        evaluation_policy={"max_events": 20000, "inbound_pallets": 1},
        termination_criteria={"max_candidates": max_candidates, "max_evaluations": 2, "max_failed_candidates": 1},
    )


class OptimizationRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runtime = OptimizationRuntime()
        cls.problem = build_problem()
        cls.runtime.register_problem(cls.problem)
        cls.result = cls.runtime.run_optimization("p9-smoke")

    def test_problem_registration_and_status(self) -> None:
        entry = self.runtime.manager.problems.get("p9-smoke")

        self.assertEqual(entry.status.value, "completed")
        self.assertEqual(entry.definition.problem_name, "P9 Smoke")

    def test_candidate_generation_grid_and_validation(self) -> None:
        generator = CandidateGeneratorRuntime()
        candidates = generator.generate(self.problem)
        validated = CandidateValidationRuntime().validate(self.problem, candidates[0])

        self.assertGreaterEqual(len(candidates), 2)
        self.assertEqual(validated.status, CandidateStatus.VALIDATED)
        self.assertIn("operator_count", validated.decision_values)

    def test_candidate_validation_rejects_invalid_capacity(self) -> None:
        problem = OptimizationProblemDefinition(
            problem_id="invalid-candidate",
            problem_name="Invalid Candidate",
            description="Invalid queue capacity",
            baseline_scenario=ScenarioDefinition("baseline", "Baseline"),
            decision_variables=(DecisionVariable("queue_capacity", DecisionVariableType.INTEGER, lower_bound=0, upper_bound=0, default=0),),
            objectives=(OptimizationObjective("score", ObjectiveType.MAXIMIZE_ENGINEERING_SCORE, ObjectiveDirection.MAXIMIZE),),
            candidate_generation_policy=CandidateGenerationPolicy(max_candidates=1, parameter_ranges={"queue_capacity": (0,)}),
        )
        candidate = CandidateRuntime().create(problem, "bad-candidate", {"queue_capacity": 0}, seed=1)

        validated = CandidateValidationRuntime().validate(problem, candidate)

        self.assertEqual(validated.status, CandidateStatus.INVALID)

    def test_candidate_evaluation_and_objectives(self) -> None:
        evaluated = self.result.candidate_results[0]

        self.assertEqual(evaluated.status, CandidateStatus.EVALUATED)
        self.assertGreater(evaluated.engineering_score, 0.0)
        self.assertIn("engineering", evaluated.objective_values)
        self.assertGreater(evaluated.objective_score, 0.0)

    def test_constraint_evaluation(self) -> None:
        evaluated = self.result.candidate_results[0]

        self.assertIn(evaluated.constraint_status, {ConstraintStatus.FEASIBLE, ConstraintStatus.SOFT_CONSTRAINT_VIOLATED})
        self.assertEqual(evaluated.experiment_result.validation["validation_status"], "passed")

    def test_ranking_and_report(self) -> None:
        self.assertGreater(len(self.result.ranking), 0)
        self.assertEqual(self.result.ranking[0].rank, 1)
        self.assertIsNotNone(self.result.best_candidate)
        self.assertEqual(self.result.report.optimization_summary["problem_id"], "p9-smoke")
        self.assertIn("future_optimization_notes", self.result.report.to_dict())

    def test_recommendation_derived_candidates(self) -> None:
        problem = build_problem(problem_id="recommendation", method=CandidateGenerationMethod.RECOMMENDATION_DERIVED, max_candidates=2)
        candidates = CandidateGeneratorRuntime().generate(
            problem,
            recommendations=({"recommendation_type": "increase_operator_count"},),
        )

        self.assertEqual(candidates[0].decision_values["operator_count"], 20)
        self.assertEqual(candidates[1].decision_values["operator_count"], 21)

    def test_random_search_is_deterministic(self) -> None:
        problem = build_problem(problem_id="random", method=CandidateGenerationMethod.RANDOM_SEARCH, max_candidates=3)
        first = CandidateGeneratorRuntime().generate(problem)
        second = CandidateGeneratorRuntime().generate(problem)

        self.assertEqual(
            tuple(candidate.configuration_overrides for candidate in first),
            tuple(candidate.configuration_overrides for candidate in second),
        )

    def test_candidate_seed_policy_is_explicit(self) -> None:
        fixed = replace(build_problem(problem_id="fixed-seed"), seed_policy=SeedPolicy.FIXED)
        sequential = replace(build_problem(problem_id="sequential-seed"), seed_policy=SeedPolicy.SEQUENTIAL)

        fixed_candidates = CandidateGeneratorRuntime().generate(fixed)
        sequential_candidates = CandidateGeneratorRuntime().generate(sequential)

        self.assertEqual({candidate.seed for candidate in fixed_candidates}, {123})
        self.assertEqual(
            [candidate.seed for candidate in sequential_candidates],
            list(range(123, 123 + len(sequential_candidates))),
        )

    def test_parameter_sweep_generation(self) -> None:
        problem = build_problem(problem_id="sweep", method=CandidateGenerationMethod.PARAMETER_SWEEP, max_candidates=3)
        candidates = CandidateGeneratorRuntime().generate(problem)

        self.assertGreaterEqual(len(candidates), 2)
        self.assertEqual({candidate.decision_values["operator_count"] for candidate in candidates}, {20, 21})

    def test_experiment_integration_and_export(self) -> None:
        exported_json = self.runtime.export_result("p9-smoke", format="json")
        exported_csv = self.runtime.export_result("p9-smoke", format="csv")
        exported_objects = self.runtime.export_result("p9-smoke", format="objects")

        self.assertEqual(json.loads(exported_json)["problem_id"], "p9-smoke")
        self.assertIn("candidate_id", exported_csv)
        self.assertEqual(exported_objects["problem_id"], "p9-smoke")

    def test_algorithm_registry_has_active_and_future_algorithms(self) -> None:
        algorithms = OptimizationAlgorithmRegistry().list()

        self.assertTrue(any(item.algorithm_id == "grid_search" and not item.future_extension for item in algorithms))
        self.assertTrue(any(item.algorithm_id == "or_tools_mip" and item.future_extension for item in algorithms))
        self.assertTrue(any(item.algorithm_id == "bayesian_optimization" and item.future_extension for item in algorithms))

    def test_objective_runtime_weighted_defaults(self) -> None:
        defaults = ObjectiveRuntime().default_weighted_objectives()

        self.assertAlmostEqual(sum(objective.weight for objective in defaults), 1.0)
        self.assertTrue(any(objective.objective_type == ObjectiveType.MAXIMIZE_ENGINEERING_SCORE for objective in defaults))

    def test_objective_normalization_uses_declared_reference(self) -> None:
        objective = OptimizationObjective(
            "throughput",
            ObjectiveType.MAXIMIZE_THROUGHPUT,
            ObjectiveDirection.MAXIMIZE,
            metadata={"normalization_reference": 1000.0},
        )

        self.assertAlmostEqual(ObjectiveRuntime().normalized_score(500.0, objective), 0.5)
        self.assertEqual(ObjectiveRuntime().normalized_score(1500.0, objective), 1.0)

    def test_official_fixed_constraint_blocks_unlisted_parameter(self) -> None:
        violations = OptimizationConstraintRuntime().official_fixed_violations({"outbound_gate_count": 25}, {"operator_count"})

        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].parameter, "outbound_gate_count")


if __name__ == "__main__":
    unittest.main()
