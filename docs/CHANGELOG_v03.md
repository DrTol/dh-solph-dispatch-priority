# v0.3: numerical safeguard and coverage

- Removed explicit annual-cost slack in the priority constraint.
- Added a small inward numerical margin for positive allowances and an explicit post-solve cost-bound audit.
- Added cost cap and residual to JSON outputs.
- Added Medium-priority and mixed-level solver regression scenarios, a zero-cost baseline test, and a tight-cost-cap test.
- Restricted pytest discovery to the active tests directory; archived copies are ignored.
- Updated package metadata to 0.3.0.
- No changes to economic input prices, fuel efficiencies, heat demand, generation constraints or the 0.5% default preference allowance.

**Validation limitation:** full solph/HiGHS integration tests require a local solver-enabled Conda environment.
