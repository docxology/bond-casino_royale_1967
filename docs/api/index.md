# Python API and commands for FIVE 00s

Follow the [quickstart](../quickstart.md) to prepare the locked environment.
The [package](../../src/casino_royale_1967/__init__.py) exposes the core
analyses directly. Its mission adapter loads on first access and requires
the bundled `bond-api` dependency. Import the modules linked below for their
data classes, scenario constants and lower-level functions.

## Assignments

The [coordination module](../../src/casino_royale_1967/coordination_farce.py)
accepts tuples of `Assignment(agent_id, task_id, priority=1)`. Use keys from
`AGENT_BY_ID` and `TASK_BY_ID`. Unknown ids raise `ValueError`.

    >>> from casino_royale_1967 import analyze_assignments, deduplicate_assignments
    >>> from casino_royale_1967.coordination_farce import Assignment
    >>> rows = (Assignment("bond_sir", "baccarat", 3), Assignment("bond_sir", "baccarat"))
    >>> analyze_assignments(rows).overlap_count
    0
    >>> result = deduplicate_assignments(rows)
    >>> result.kept == rows[:1] and result.dropped == rows[1:]
    True
    >>> result.dropped_by_task
    {}

- `analyze_assignments(assignments, *, overlap_weight=2.0, conflict_weight=3.0, conflict_graph=CONFLICT_GRAPH)`
  returns a `CoordinationReport` with task loads, overlaps, conflicts,
  clearance violations and weighted loss. Supply a frozen set of frozen
  task-id pairs. Each edge counts each unordered pair of distinct agents once.
- `deduplicate_assignments(assignments)` returns a `DedupResult`. The first
  maximum of `(priority, agent_id)` wins each task. The kept rows follow task-id
  order. All other rows retain input order in `dropped`. Only agents who lose
  a task appear in `dropped_by_task`, once each, as in `overlap_victims`.

## Dispatch and doctrine

- [`dispatch_chaos.simulate_dispatch(orders=CHAOS_ORDERS, *, max_ticks=100)`](../../src/casino_royale_1967/dispatch_chaos.py)
  processes a tuple of `DispatchOrder` records through the inclusive tick
  limit. The `DispatchReport` records accepted and rejected counts, rule
  violations, event history, success ratio and chaos index.
- [`spoof_analyzer.analyze_doctrine(directives=CANONICAL_SPOOF_DOCTRINE)`](../../src/casino_royale_1967/spoof_analyzer.py)
  scores one string or a tuple of strings. Its `DoctrineReport` contains
  per-directive verdicts, rule counts and the aggregate spoof index.

    >>> from casino_royale_1967 import analyze_doctrine, simulate_dispatch
    >>> analyze_doctrine("Review the order.").directive_count
    1
    >>> report = simulate_dispatch()
    >>> report.dispatched + report.rejected == report.total_orders
    True

## Identity

In [`identity_confusion`](../../src/casino_royale_1967/identity_confusion.py),
rows of the NumPy confusion matrix represent intended agents and columns
represent routed agents. Supply a prior tuple in roster order.

| Call | Result |
| --- | --- |
| `feature_vector(agent, *, jurisdictions=None)` | Clearance and jurisdiction indicators in a NumPy array |
| `build_confusion_matrix(agents=AGENT_ROSTER, *, temperature=CONFUSION_TEMPERATURE)` | Matrix of routing probabilities |
| `entropy(probabilities)` | Shannon entropy in bits |
| `conditional_entropy(confusion, prior)` | Routing uncertainty given intent, in bits |
| `residual_identity_entropy(confusion, prior)` | Intent uncertainty given routing, in bits |
| `marginal_routing_distribution(confusion, prior)` | NumPy array of marginal routing probabilities |
| `mutual_information(confusion, prior)` | Information shared by intent and routing, in bits |
| `normalized_mutual_information(confusion, prior)` | Normalized score between zero and one |

`resolve_identity(task_id, evidence, *, agents=AGENT_ROSTER, tasks=TASK_CATALOG, task_jurisdictions=None)`
takes a task id and a pair of booleans for jurisdiction match and sufficient
clearance. The `IdentityResolution` gives a posterior, chosen id and confidence.
`analyze_identity(task_id=CANONICAL_IDENTITY_TASK, evidence=CANONICAL_IDENTITY_EVIDENCE, *, agents=AGENT_ROSTER, tasks=TASK_CATALOG, task_jurisdictions=None)`
combines the resolution and information measures in an `IdentityReport`.

    >>> from casino_royale_1967.identity_confusion import entropy
    >>> entropy((0.5, 0.5))
    1.0

## Baccarat

In [`baccarat_table`](../../src/casino_royale_1967/baccarat_table.py),
`deck` maps integer card values to multiplicities. Omitting it selects
`STANDARD_DECK`.

| Call | Result |
| --- | --- |
| `card_value(rank)`, `hand_total(cards)` | Integer rank value and sum of card values modulo ten, respectively |
| `is_natural(total)`, `player_should_draw(player_total)` | Boolean natural and player draw decisions |
| `banker_should_draw(banker_total, player_third=None)` | Boolean banker decision given the player's third card value or stand |
| `deal_outcome_probabilities(deck=None)` | `DealOutcome` with player, banker and tie probabilities using independent draws |
| `two_card_total_counts(deck=None)`, `hand_total_probabilities(deck=None)` | Ordered deal counts and total probabilities for two cards drawn without replacement |
| `distinct_total_probability(n_hands, probabilities)` | Probability of distinct totals under independent hands |
| `hand_collision_probability(n_hands, probabilities=None)` | Probability of a shared total under the same approximation |

    >>> from casino_royale_1967.baccarat_table import hand_total
    >>> hand_total((7, 5))
    2

## Escalation

[`escalation_ladder`](../../src/casino_royale_1967/escalation_ladder.py)
accepts a row-stochastic transition matrix as tuples of tuples, with state
names in matching order.

- `fundamental_matrix(transitions, states=LADDER_STATES)` returns a NumPy
  matrix of expected visits to transient states.
- `expected_absorption_times(transitions, states=LADDER_STATES)` returns a
  tuple of expected steps from each transient state.
- `escalation_analysis(transitions, states=LADDER_STATES)` returns an
  `EscalationReport` with expected times, the aggregate absorption probability
  from the first transient state and the spectral radius.
- `compare_doctrines()` returns a `DoctrineComparison` with the spoof and
  sanctioned reports and their acceleration factor.

    >>> from casino_royale_1967.escalation_ladder import expected_absorption_times
    >>> expected_absorption_times(((0.0, 1.0), (0.0, 1.0)), ("start", "end"))
    (1.0,)

## Mission provider

[`mission.MissionProvider()`](../../src/casino_royale_1967/mission.py)
implements five protocol stages. `register_gadgets(registry=None)` registers
`GADGETS` in a supplied or fresh registry and returns it. The module also
provides a populated `GADGET_REGISTRY`.

| Stage | Result |
| --- | --- |
| `brief()` | `MissionBrief` with objectives, assets and constraints |
| `recon(request)` | `ReconReport` for a `bond_api.protocol.ReconRequest` |
| `plan(brief)` | `MissionPlan` containing the steps for a brief |
| `execute(plan)` | `MissionOutcome` with success flag, results and provenance |
| `debrief(outcome)` | `Debrief` with the outcome and lessons |

    >>> from casino_royale_1967 import MissionProvider
    >>> provider = MissionProvider()
    >>> provider.brief().film
    'casino_royale_1967'

## Commands and artifacts

From the repository root, pass one command to
[`scripts/mission.py`](../../scripts/mission.py). It prints JSON and returns
status 2 for a missing or unknown command.

| Example | JSON content |
| --- | --- |
| `python scripts/mission.py brief` | Mission identity, objectives, assets and constraints |
| `python scripts/mission.py recon` | Fixed goal and findings |
| `python scripts/mission.py plan` | Ordered steps |
| `python scripts/mission.py execute` | Success flag, provenance and analysis results |
| `python scripts/mission.py debrief` | Success flag, lessons and findings |
| `python scripts/mission.py figures` | Concept names mapped to PNG paths |

[`figures.render_all_figures(output_dir)`](../../src/casino_royale_1967/figures/plots.py)
writes the plots and registry and returns a dictionary of PNG paths.
`render_coordination_figure`, `render_dispatch_figure`, `render_spoof_figure`,
`render_identity_figure`, `render_baccarat_figure` and `render_escalation_figure`
each take an output directory as a `Path` and return one PNG path.

Run [`python scripts/z_generate_manuscript_variables.py`](../../scripts/z_generate_manuscript_variables.py)
to write the figures, resolved sections and token map under `output/`. The
command prints the JSON path. In [`manuscript_variables`](../../src/casino_royale_1967/manuscript_variables.py),
`load_mission_config(project_root)` returns the merged configuration and
`generate_variables(project_root)` returns the string token map.
`save_variables(variables, out_path)` returns the JSON path and
`write_resolved_manuscript_tree(project_root, variables)` returns the section
directory. Both writers accept `Path` objects and unresolved tokens raise
`ValueError` during section resolution.
