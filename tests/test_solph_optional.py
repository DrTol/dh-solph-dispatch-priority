"""Solver integration test. Runs only if solph and HiGHS are installed."""
import pytest
from pathlib import Path


def test_small_solph_priority(tmp_path):
    pytest.importorskip('oemof.solph')
    pytest.importorskip('pyomo.environ')
    from dispatch_priority.benchmark import build_model
    from dispatch_priority.priorities import solve_with_priorities
    import pandas as pd
    tech={
      'hp':{'heat_capacity_mw':4,'cop':3.0,'electricity_price_eur_mwh':60},
      'biomass':{'heat_capacity_mw':4,'efficiency':0.8,'fuel_price_eur_mwh':36},
      'ng':{'heat_capacity_mw':8,'efficiency':0.9,'fuel_price_eur_mwh':72}}
    times=list(pd.date_range('2024-01-01',periods=3,freq='h').to_pydatetime())
    model,units=build_model(times,[4.0,4.0,4.0],tech)
    try:
        base=solve_with_priorities(model,units,{},solver='highs')
    except (ImportError,RuntimeError) as e:
        pytest.skip(str(e))
    assert abs(base.original_optimum-240)<1e-3
    model2,units2=build_model(times,[4.0,4.0,4.0],tech)
    enriched=solve_with_priorities(model2,units2,{'biomass':'high','ng':'low'},
        solver='highs',allowance_fraction=0.5)
    assert enriched.final_actual_cost>=base.original_optimum-0.01
    assert enriched.final_actual_cost<=base.original_optimum+0.5*base.original_optimum+0.01
