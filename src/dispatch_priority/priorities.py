"""Cost-bounded hierarchical dispatch priorities for oemof.solph/Pyomo.

No energy price, conversion factor, or original flow variable_costs is modified.
The model is solved first for minimum actual costs, then, within a small
cost allowance, for ordered dispatch preferences. This is a soft priority,
not an unconditional must-run rule.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Any

# Ranks indicate ordering only. They are NOT penalty or monetary coefficients.
# Calculated deliberately has no numerical rank (not rank zero).
PRIORITY_RANK = {'high': 3, 'medium': 2, 'low': 1, 'calculated': None}
ALLOWED = frozenset(PRIORITY_RANK)
DISPLAY_LABELS = {'high': 'High (3)', 'medium': 'Medium (2)',
                  'low': 'Low (1)', 'calculated': 'Calculated'}


def rank_priorities(levels: Mapping[str, str]) -> dict[str, int | None]:
    """Return rank metadata for normalized preference labels."""
    return {unit: PRIORITY_RANK[level] for unit, level in levels.items()}



def normalize_priorities(settings: Mapping[str, str | int | None], units: Mapping[str, Any]) -> dict[str, str]:
    unknown = set(settings) - set(units)
    if unknown:
        raise ValueError(f'Priority settings refer to unknown units: {sorted(unknown)}')
    out = {}
    for unit in units:
        raw = settings.get(unit, 'calculated')
        # Accept the rank shorthand 3/2/1 and the display labels without
        # altering legacy text settings; None/blank means Calculated.
        if raw is None or str(raw).strip() == '':
            level = 'calculated'
        else:
            level = str(raw).strip().lower()
            label_aliases = {
                '3': 'high', 'high (3)': 'high',
                '2': 'medium', 'medium (2)': 'medium', 'normal': 'medium',
                '1': 'low', 'low (1)': 'low',
            }
            level = label_aliases.get(level, level)
        if level not in ALLOWED:
            raise ValueError(f'Invalid priority {level!r} for {unit}; choose {sorted(ALLOWED)}')
        out[unit] = level
    return out


@dataclass(frozen=True)
class PriorityReport:
    original_optimum: float
    final_actual_cost: float
    allowable_cost_increase: float
    stages: tuple[str, ...]
    priority_levels: dict[str, str]


def solve_with_priorities(model, units: Mapping[str, tuple], settings: Mapping[str, str],
                          *, solver: str = 'highs', allowance_fraction: float = 0.005,
                          gross_cost_reference: float | None = None):
    """Solve original solph model, then successive preference stages.

    Parameters
    ----------
    model : solph.Model
        A model whose ordinary ``model.objective`` represents actual net costs.
    units : Mapping[str, (component, heat_bus)]
        The heat-output flows subject to user priorities. Each flow must exist.
    settings : Mapping[str, str]
        Independent settings; unlisted units default to ``calculated``.
    allowance_fraction : float
        Internal gross-operating-cost allowance, typically 0.005 (0.5%).
    gross_cost_reference : float or None
        Reference gross expenditure (positive). If None, the conservative
        demonstration fallback is max(original optimum, 0), suitable only for
        models without substantial revenues. A CHP/export system MUST provide
        the gross expenditure explicitly.

    Warning
    -------
    Stage outputs are weighted by hour length. Cost allowance always constrains
    original monetary objective. The results are NOT guaranteed to match a
    priority implementation that uses weighted penalties or hard must-run rules.
    """
    import pyomo.environ as pyo

    if not (math_is_finite(allowance_fraction) and 0 <= allowance_fraction <= 1):
        raise ValueError('allowance_fraction must be between 0 and 1')
    priorities = normalize_priorities(settings, units)
    active = {k: v for k, v in priorities.items() if v != 'calculated'}

    # The original cost expression is retained throughout; variable_costs stay untouched.
    actual_cost_expr = model.objective.expr
    model.solve(solver=solver, solve_kwargs={'tee': False})
    optimum = float(pyo.value(actual_cost_expr))

    if not active:
        return PriorityReport(optimum, optimum, 0.0, ('economic',), priorities)

    if gross_cost_reference is None:
        if optimum < 0:
            raise ValueError('Negative optimum: gross_cost_reference required to handle revenues.')
        gross_cost_reference = optimum
    if not (math_is_finite(gross_cost_reference) and gross_cost_reference >= 0):
        raise ValueError('gross_cost_reference must be finite and nonnegative')

    allowance = float(gross_cost_reference) * allowance_fraction
    # Keep the published economic allowance separate from solver feasibility
    # tolerances.  In v0.2 an explicit 1e-7 * |optimum| addition permitted
    # a visible annual cost-cap exceedance (~0.058 EUR in the 2024 test).
    # The small inward margin is used only when there is a positive allowance;
    # it compensates for numerical feasibility errors without altering costs.
    inward_margin = min(allowance * 1e-3, 1e-8 * max(1.0, abs(optimum)))
    model.priority_actual_cost_limit = pyo.Constraint(
        expr=actual_cost_expr <= optimum + allowance - inward_margin
    )
    model.objective.deactivate()
    stages = ['economic']
    # Model flows are indexed by (component, heat_bus, timestep).
    totals = {
        unit: sum(model.flow[src, dst, t] * model.timeincrement[t]
                  for t in model.TIMESTEPS)
        for unit, (src, dst) in units.items()
    }
    for level in ('high', 'medium', 'low'):
        selected = [k for k, v in active.items() if v == level]
        if not selected:
            continue
        expr = sum(totals[k] for k in selected)
        maximize = level != 'low'
        objective = pyo.Objective(
            expr=expr, sense=pyo.maximize if maximize else pyo.minimize
        )
        name = f'priority_stage_{level}'
        model.add_component(name, objective)
        model.solve(solver=solver, solve_kwargs={'tee': False})
        result = float(pyo.value(expr))
        # Lock higher-ranked achievement before moving to the next tier.
        guard = 1e-7 * max(1.0, abs(result))
        model.add_component(
            f'priority_lock_{level}',
            pyo.Constraint(expr=(expr >= result - guard) if maximize else (expr <= result + guard)),
        )
        objective.deactivate()
        stages.append(level)

    final_cost = float(pyo.value(actual_cost_expr))
    # Validate against the ACTUAL economic allowance, not a secretly
    # expanded constraint. Tiny float/solver residuals are acknowledged,
    # but never silently described as satisfying a hard bound.
    cap = optimum + allowance
    violation = max(0.0, final_cost - cap)
    audit_epsilon = max(1e-6, 1e-9 * max(1.0, abs(cap)))
    if violation > audit_epsilon:
        raise RuntimeError(
            f'Cost safeguard violation: actual={final_cost:.9f}, '
            f'cap={cap:.9f}, exceedance={violation:.9f} EUR'
        )
    return PriorityReport(optimum, final_cost, allowance, tuple(stages), priorities)


def math_is_finite(x):
    import math
    try:
        return math.isfinite(float(x))
    except (ValueError, TypeError):
        return False
