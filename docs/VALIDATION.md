# Validation protocol

## Public demonstration

1. Install the project in an isolated Python/Conda environment.
2. Run `python -m pytest -q`; verify that solph/HiGHS tests run rather than being skipped.
3. Run `python -m dispatch_priority --case both` with the bundled 48-hour sample.
4. Check every hourly heat balance, solver termination, annual heat totals, and actual costs.
5. Confirm that the all-Calculated case uses only the economic solve, whereas mixed priorities introduce successive ranked stages.
6. Confirm `economic_cost_cap_residual_eur >= 0` within documented numerical precision.
7. Verify `Calculated` remains unranked, and High/Medium/Low return rank labels 3/2/1.

## Extended local benchmarking (not distributed)

- Use a long-horizon demand series and preserve exact equipment capacities, COP, prices, and constraints for each comparison.
- Test sensitivity at 0%, 0.5%, and 1% allowable cost increase; report real operating costs separately from preference achievements.
- Check zero-cost and economically tied cases, and watch for surplus heat production.
- Test CHP with electricity export, TES and more complex physical constraints **before** claiming general applicability to integrated energy networks.
- Do not interpret ordinal ranks as marginal-cost penalties.
