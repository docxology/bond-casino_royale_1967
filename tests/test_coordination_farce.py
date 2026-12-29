"""Tests for the coordination-failure model (five overlapping Bonds)."""

from __future__ import annotations

import pytest

from casino_royale_1967.coordination_farce import (
    AGENT_ROSTER,
    DEFAULT_ASSIGNMENTS,
    TASK_CATALOG,
    Assignment,
    analyze_assignments,
    deduplicate_assignments,
)


class TestRosterAndCatalog:
    """The five Bonds and their shared codename — the model's premise."""

    def test_five_agents(self) -> None:
        assert len(AGENT_ROSTER) == 5

    def test_all_share_codename(self) -> None:
        assert {a.codename for a in AGENT_ROSTER} == {"James Bond"}

    def test_actors_match_the_1967_film(self) -> None:
        aliases = {a.alias for a in AGENT_ROSTER}
        assert aliases == {
            "David Niven",
            "Peter Sellers",
            "Ursula Andress",
            "Woody Allen",
            "Terence Cooper",
        }

    def test_clearance_levels_are_distinct(self) -> None:
        assert {a.clearance for a in AGENT_ROSTER} == {5, 3, 4, 2}


class TestAnalyzeAssignments:
    """Overlap, conflict, clearance, and weighted loss detection."""

    def test_canonical_report_values(self) -> None:
        report = analyze_assignments(DEFAULT_ASSIGNMENTS)
        assert report.total_assignments == 8
        assert report.overlap_count == 3
        assert report.conflict_count == 3
        assert len(report.clearance_violations) == 1
        assert report.loss == 15.0

    def test_overlap_victims_are_the_bonds_the_task_loses(self) -> None:
        """Victims are everyone but the winner — not "everyone but the first".

        Regression guard: the victims used to be ``sorted(distinct)[1:]``, the
        agents after the lexicographically first id, which named
        ``bond_vesper`` as the SMERSH victim while single-agent discipline
        actually retires ``bond_jimmy``. The docs claimed the two sets were the
        same; they were not.
        """
        report = analyze_assignments(DEFAULT_ASSIGNMENTS)
        assert report.overlap_victims["baccarat"] == ("bond_sir", "bond_vesper")
        assert report.overlap_victims["smersh_hq"] == ("bond_jimmy",)

    def test_per_task_load(self) -> None:
        report = analyze_assignments(DEFAULT_ASSIGNMENTS)
        assert report.per_task_load["baccarat"] == 3
        assert report.per_task_load["burn_baccarat"] == 1

    def test_single_clean_assignment_has_no_failures(self) -> None:
        report = analyze_assignments(
            (DEFAULT_ASSIGNMENTS[0],)  # tremble -> baccarat only
        )
        assert report.overlap_count == 0
        assert report.conflict_count == 0
        assert report.loss == 0.0

    def test_custom_weights_change_loss_but_not_counts(self) -> None:
        base = analyze_assignments(DEFAULT_ASSIGNMENTS)
        heavy = analyze_assignments(DEFAULT_ASSIGNMENTS, overlap_weight=5.0, conflict_weight=7.0)
        assert heavy.overlap_count == base.overlap_count
        assert heavy.conflict_count == base.conflict_count
        assert heavy.loss == 5.0 * 3 + 7.0 * 3

    def test_conflict_detection_between_conflicting_tasks(self) -> None:
        # Vesper on baccarat AND Cooper on burn_baccarat => one conflict pair.
        report = analyze_assignments(
            (
                DEFAULT_ASSIGNMENTS[2],  # vesper -> baccarat
                DEFAULT_ASSIGNMENTS[3],  # cooper -> burn_baccarat
            )
        )
        assert report.conflict_count == 1

    def test_unknown_agent_id_raises(self) -> None:
        from casino_royale_1967.coordination_farce import Assignment

        bad = (Assignment(agent_id="bond_phantom", task_id="baccarat"),)
        with pytest.raises(ValueError, match="unknown agent"):
            analyze_assignments(bad)

    def test_unknown_task_id_raises(self) -> None:
        from casino_royale_1967.coordination_farce import Assignment

        bad = (Assignment(agent_id="bond_sir", task_id="moon_raker"),)
        with pytest.raises(ValueError, match="unknown task"):
            analyze_assignments(bad)

    def test_same_agent_twice_on_one_task_is_not_overlap(self) -> None:
        from casino_royale_1967.coordination_farce import Assignment

        report = analyze_assignments(
            (
                Assignment("bond_sir", "baccarat", 1),
                Assignment("bond_sir", "baccarat", 1),
            )
        )
        # Same agent duplicated: distinct set size is 1, so no overlap.
        assert report.overlap_count == 0

    def test_one_agent_on_both_conflicting_tasks_is_not_a_conflict(self) -> None:
        """A conflict is between *distinct* agents, per the documented model.

        Regression guard: the count was ``len(a) * len(b)``, which paired an
        agent with itself when one operative held both sides of a mutually
        exclusive task pair. That is a single-agent scheduling problem, not an
        inter-agent conflict.
        """
        from casino_royale_1967.coordination_farce import Assignment

        report = analyze_assignments(
            (
                Assignment("bond_cooper", "baccarat", 2),
                Assignment("bond_cooper", "burn_baccarat", 1),
            )
        )
        assert report.conflict_count == 0
        assert report.loss == 0.0

    def test_shared_agent_only_removes_its_own_self_pair(self) -> None:
        """With a shared agent plus a second, only the cross pair counts."""
        from casino_royale_1967.coordination_farce import Assignment

        report = analyze_assignments(
            (
                Assignment("bond_cooper", "baccarat", 2),
                Assignment("bond_tremble", "baccarat", 3),
                Assignment("bond_cooper", "burn_baccarat", 1),
            )
        )
        # Pairs across {cooper, tremble} x {cooper}: only (tremble, cooper).
        assert report.conflict_count == 1

    def test_agents_holding_both_sides_are_one_unordered_pair(self) -> None:
        assignments = tuple(
            Assignment(agent, task) for agent in ("bond_sir", "bond_tremble") for task in ("baccarat", "burn_baccarat")
        )
        report = analyze_assignments(assignments)
        assert report.conflict_count == 1
        assert report.overlap_count == 2
        assert report.loss == 2 * 2.0 + 3.0

    def test_unordered_pairs_are_counted_separately_for_each_task_pair(self) -> None:
        agents = ("bond_sir", "bond_tremble", "bond_cooper")
        tasks = ("baccarat", "burn_baccarat", "casino_vault")
        assignments = tuple(Assignment(agent, task) for agent in agents for task in tasks)
        graph = frozenset((frozenset(tasks[:2]), frozenset(tasks[1:])))
        report = analyze_assignments(assignments + assignments[:1], conflict_graph=graph)
        # Each edge contributes the three distinct two-agent combinations.
        assert report.conflict_count == 6
        assert report.overlap_count == 6

    def test_malformed_conflict_graph_entry_raises(self) -> None:
        """A conflict-graph entry must name exactly two tasks."""
        with pytest.raises(ValueError, match="exactly two tasks"):
            analyze_assignments(
                DEFAULT_ASSIGNMENTS,
                conflict_graph=frozenset((frozenset(("baccarat",)),)),
            )


class TestDeduplicateAssignments:
    """Single-agent discipline removes every overlap."""

    def test_keeps_highest_priority_per_task(self) -> None:
        result = deduplicate_assignments(DEFAULT_ASSIGNMENTS)
        assert len(result.kept) == 5
        assert len(result.dropped) == 3
        # Baccarat must keep tremble (priority 3), not sir (2) or vesper (1).
        kept_baccarat = [a for a in result.kept if a.task_id == "baccarat"]
        assert [a.agent_id for a in kept_baccarat] == ["bond_tremble"]

    def test_repeat_of_the_winner_is_dropped_without_losing_an_agent(self) -> None:
        winner = Assignment("bond_sir", "baccarat", 3)
        repeat = Assignment("bond_sir", "baccarat", 1)
        assignments = (winner, repeat)
        result = deduplicate_assignments(assignments)
        assert result.kept == (winner,)
        assert result.dropped == (repeat,)
        report = analyze_assignments(assignments)
        assert result.dropped_by_task == report.overlap_victims == {}
        assert report.per_task_load == {"baccarat": 2}
        assert report.overlap_count == 0

    def test_winning_position_is_kept_once_and_every_other_row_is_accounted_for(self) -> None:
        winner = Assignment("bond_vesper", "baccarat", 3)
        equal = Assignment("bond_vesper", "baccarat", 3)
        other = Assignment("bond_sir", "baccarat", 1)
        second_task = Assignment("bond_sir", "gamma_ray", 1)
        assignments = (other, winner, second_task, equal, other, winner)
        result = deduplicate_assignments(assignments)
        assert result.kept == (winner, second_task)
        assert result.kept[0] is winner
        assert result.dropped == (other, equal, other, winner)
        assert result.dropped[1] is equal
        assert result.dropped[3] is winner
        assert len(result.kept) + len(result.dropped) == len(assignments)
        report = analyze_assignments(assignments)
        assert result.dropped_by_task == report.overlap_victims == {"baccarat": ("bond_sir",)}
        assert report.overlap_count == 1

    def test_dedup_removes_all_overlaps(self) -> None:
        """Single-agent discipline kills every overlap.

        The only residue is the irreducible cross-task clash: one agent must
        win the baccarat championship while another burns the same table, so
        a single conflict (loss = the conflict weight) remains.
        """
        original = analyze_assignments(DEFAULT_ASSIGNMENTS)
        result = deduplicate_assignments(DEFAULT_ASSIGNMENTS)
        cleaned = analyze_assignments(result.kept)
        assert original.overlap_count == 3
        assert original.conflict_count == 3
        assert cleaned.overlap_count == 0
        assert cleaned.conflict_count == 1
        assert cleaned.loss == 3.0

    def test_dropped_by_task_lists_the_victims(self) -> None:
        result = deduplicate_assignments(DEFAULT_ASSIGNMENTS)
        assert result.dropped_by_task["baccarat"] == ("bond_sir", "bond_vesper")
        assert result.dropped_by_task["smersh_hq"] == ("bond_jimmy",)

    @pytest.mark.parametrize(
        "assignments",
        [
            DEFAULT_ASSIGNMENTS,
            # Winner is the lexicographically *first* id, so a victims rule
            # keyed on sort order rather than on the winner would disagree.
            (
                Assignment("bond_cooper", "mata_bond", 9),
                Assignment("bond_vesper", "mata_bond", 1),
                Assignment("bond_sir", "mata_bond", 1),
            ),
            # Priority tie: the greatest id wins, the rest are retired.
            (
                Assignment("bond_jimmy", "casino_vault", 2),
                Assignment("bond_vesper", "casino_vault", 2),
            ),
            # Same agent listed twice on one task is not its own victim.
            (
                Assignment("bond_sir", "gamma_ray", 1),
                Assignment("bond_sir", "gamma_ray", 4),
                Assignment("bond_cooper", "gamma_ray", 2),
            ),
        ],
    )
    def test_overlap_victims_equal_the_dropped_agents(
        self,
        assignments: tuple[Assignment, ...],
    ) -> None:
        """The claim the docs make: the analysis names what the remedy drops.

        Both sides derive from ``_winner_by_task``, so this must hold task for
        task on every input — not just on the canonical farce.
        """
        report = analyze_assignments(assignments)
        result = deduplicate_assignments(assignments)
        assert report.overlap_victims == result.dropped_by_task

    def test_deterministic_output(self) -> None:
        assert deduplicate_assignments(DEFAULT_ASSIGNMENTS) == (deduplicate_assignments(DEFAULT_ASSIGNMENTS))

    def test_priority_tie_breaks_by_agent_id(self) -> None:
        from casino_royale_1967.coordination_farce import Assignment

        result = deduplicate_assignments(
            (
                Assignment("bond_vesper", "mata_bond", 2),
                Assignment("bond_sir", "mata_bond", 2),
            )
        )
        # Equal priority => lexicographically greatest id wins ("bond_vesper").
        assert [a.agent_id for a in result.kept] == ["bond_vesper"]
        assert [a.agent_id for a in result.dropped] == ["bond_sir"]


class TestCoordinationContract:
    """The five-Bond coordination concept is a testable, stable model."""

    def test_all_tasks_defined_in_catalog(self) -> None:
        task_ids = {task.task_id for task in TASK_CATALOG}
        assigned_task_ids = {a.task_id for a in DEFAULT_ASSIGNMENTS}
        assert assigned_task_ids <= task_ids

    def test_conflict_graph_keys_are_in_catalog(self) -> None:
        from casino_royale_1967.coordination_farce import CONFLICT_GRAPH, TASK_BY_ID

        for pair in CONFLICT_GRAPH:
            for task_id in pair:
                assert task_id in TASK_BY_ID
