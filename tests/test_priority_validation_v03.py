"""Pure-Python validation tests for priority metadata and controls."""
import math
import pytest
from dispatch_priority.priorities import normalize_priorities, rank_priorities, PRIORITY_RANK

def test_every_level_in_one_mixed_configuration():
    units = {"hp": object(), "biomass": object(), "ng": object(), "solar": object()}
    prefs = normalize_priorities({"hp": None, "biomass": "2", "ng": 1, "solar": 3}, units)
    assert prefs == {"hp":"calculated", "biomass":"medium", "ng":"low", "solar":"high"}
    assert rank_priorities(prefs) == {"hp":None, "biomass":2, "ng":1, "solar":3}

def test_rank_is_ordinal_and_calculated_is_not_zero():
    assert PRIORITY_RANK == {"high":3, "medium":2, "low":1, "calculated":None}

def test_unknown_unit_rejected():
    with pytest.raises(ValueError, match="unknown units"):
        normalize_priorities({"ghost":"high"}, {"hp": object()})

def test_bad_priority_rejected():
    with pytest.raises(ValueError, match="Invalid priority"):
        normalize_priorities({"hp":"very high"}, {"hp": object()})
