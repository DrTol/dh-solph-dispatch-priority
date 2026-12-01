"""Integration tests; execute when oemof.solph and HiGHS are installed."""
import pytest

@pytest.fixture
def tech():
    return {
        "hp": {"heat_capacity_mw":4, "cop":3, "electricity_price_eur_mwh":60},
        "biomass": {"heat_capacity_mw":4, "efficiency":0.8, "fuel_price_eur_mwh":36},
        "ng": {"heat_capacity_mw":8, "efficiency":0.9, "fuel_price_eur_mwh":72},
    }

def model_with(tech, demand):
    pytest.importorskip("oemof.solph")
    pytest.importorskip("pyomo.environ")
    from dispatch_priority.benchmark import build_model
    import pandas as pd
    times=list(pd.date_range("2024-01-01", periods=len(demand), freq="h").to_pydatetime())
    return build_model(times, demand, tech)

def test_medium_priority_effect_and_cost_bound(tech):
    from dispatch_priority.priorities import solve_with_priorities
    model, flows = model_with(tech, [4.0]*6)
    reference = solve_with_priorities(model, flows, {})
    prioritized, selected = model_with(tech, [4.0]*6)
    result=solve_with_priorities(prioritized, selected, {"hp":"calculated", "biomass":"medium", "ng":"low"}, allowance_fraction=0.25)
    assert result.stages == ("economic","medium","low")
    assert result.final_actual_cost <= reference.original_optimum*1.25 + 0.001
    assert result.final_actual_cost >= reference.original_optimum - 0.001
    import pyomo.environ as pyo
    bio, bus = selected["biomass"]
    assert sum(pyo.value(prioritized.flow[bio,bus,t]) for t in prioritized.TIMESTEPS) > 0

def test_zero_cost_allows_priorities_without_fabricated_prices(tech):
    from dispatch_priority.priorities import solve_with_priorities
    for unit in tech.values():
        for k in ("electricity_price_eur_mwh", "fuel_price_eur_mwh"):
            if k in unit: unit[k]=0
    model, flows = model_with(tech,[4.0]*3)
    result = solve_with_priorities(model, flows, {"hp":"calculated", "biomass":"high", "ng":"low"})
    assert abs(result.original_optimum) < 1e-6
    assert abs(result.final_actual_cost) < 1e-6
    import pyomo.environ as pyo
    bio,bus = flows["biomass"]
    assert sum(pyo.value(model.flow[bio,bus,t]) for t in model.TIMESTEPS) == pytest.approx(12,abs=1e-5)

def test_economic_cap_with_tight_allowance(tech):
    from dispatch_priority.priorities import solve_with_priorities
    model,flows=model_with(tech,[4.0]*24)
    result=solve_with_priorities(model,flows,{"biomass":"high","ng":"low"},allowance_fraction=0.005)
    cap=result.original_optimum+result.allowable_cost_increase
    assert result.final_actual_cost <= cap+0.001
