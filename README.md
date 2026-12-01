# DH Solph Dispatch Priority

**An open-source Python extension for district heating optimisation, heat-generation dispatch priorities and thermal energy system modelling, built on [oemof.solph](https://github.com/oemof/oemof-solph) and [Pyomo](https://www.pyomo.org/).**

This is an **independent project**, not an official oemof package, upstream fork, or modification to oemof.solph. It uses standard oemof.solph energy-system models and extends their Pyomo optimisation workflow. The initial version is an **engineering prototype (v0.3.0)**, not an operational control system.

## Why this project?

A cost-minimising energy-system model dispatches generators according to its objective and technical constraints. In district heating, an analyst may also wish to express **operational preferences**: for example, favour biomass heat, leave a heat pump under normal cost-based optimisation, and discourage a natural-gas backup boiler. The analyst should not have to enter fictitious energy prices or manually tune penalty coefficients.

This extension allows **per-generator ordinal priorities**, while preserving the original fuel prices, electricity prices, efficiencies, capacities, and financial accounting. It makes the extra economic cost of prioritisation measurable.

| Setting | Rank | Meaning |
|---|---:|---|
| **High** | **3** | First tier of manual preference |
| **Medium** | **2** | Intermediate tier |
| **Low** | **1** | Least-preferred manual tier |
| **Calculated** (default) | **Unranked** (`null`) | No assigned manual priority; participates in cost-based optimisation |

**Important:** Ranks are **ordinal**, not monetary penalties. `Calculated` is not a rank of zero. You can mix settings freely within one model. Priority is **soft and economically constrained**, not an unconditional guarantee that a certain unit will run.

## Quick start (Windows / Conda recommended)

Install **Miniconda or Anaconda**, then in an Anaconda Prompt navigate into the repository directory (the directory containing `environment.yml`):

```bat
conda env create -f environment.yml
conda activate dh-solph-priority
python -m pip install -e .
python -m pytest -q
python examples/run_dh_example.py
```

If the named environment already exists, use `conda env update -f environment.yml --prune` rather than `conda env create` (review what this command changes before running it). The project uses Python 3.11, **oemof.solph 0.6.x**, Pyomo, and the HiGHS solver (`highspy`). Internet access is needed for the initial installation.

**Alternative with pip (existing Python 3.11+ environment):**

```bash
python -m pip install -e '.[test]'
python -m pytest -q
python examples/run_dh_example.py
```

`environment.yml` defines a **dedicated Conda environment** with compatible dependencies. `pyproject.toml` is the authoritative pip package specification. `requirements.txt` is an alternative dependency list; **you do not need to install both** `environment.yml` and `requirements.txt`. See [Environment and troubleshooting](#environment-and-troubleshooting).

## Example: One district-heating heat bus, three heat generators

The included example uses **48 consecutive hourly intervals** of synthetic heating demand, drawn from `data/samples/sample_48h.csv`. Its purpose is to isolate generator priority behaviour, not to simulate a real municipality or an annual weather-sensitive load.

```text
                            ┌─────────────────────┐
Electricity ── Heat pump ───┤                     │
Biomass fuel ── Boiler ─────┤  Common heat bus    ├── Hourly DH demand
Natural gas ── Boiler ──────┤                     │
                            └─────────────────────┘
```

All generator capacities are expressed as **useful thermal output**. Energy purchases are charged on the input side, accounting for the COP or conversion efficiency.

| Parameter | Heat pump | Biomass boiler | Natural-gas boiler |
|---|---:|---:|---:|
| Maximum useful heat output | 4 MWth | 4 MWth | 8 MWth |
| COP / thermal efficiency | 3.1677 | 0.80 | 0.90 |
| Input energy price | 60 €/MWhel | 36 €/MWhfuel | 72 €/MWhfuel |
| Approximate marginal heat cost | 18.94 €/MWhth | 45 €/MWhth | 80 €/MWhth |
| Storage / start-up restrictions | None | None | None |

The costs and COP are **illustrative model parameters**, not measured tariffs or equipment performance. All generators are modelled as continuously variable from zero to capacity, with constant efficiencies and no network losses.

### Two scenarios, same model and demand

| Generator | Case 1: `calculated` | Case 2: `mixed` |
|---|---|---|
| Heat pump | Calculated | Calculated |
| Biomass boiler | Calculated | **High (3)** |
| Natural-gas boiler | Calculated | **Low (1)** |

In Case 1, all generators are unranked, so only the standard economic optimisation is solved. In Case 2, the heat pump still participates economically, biomass receives a High preference, and natural gas receives a Low preference. **The electricity and fuel prices are identical in both cases.** The Medium tier is supported and regression-tested but not selected in this two-case example.

### Run the example

From the repository root:

```bat
python examples/run_dh_example.py
```

Alternatively, run the packaged command with explicit configuration:

```bat
python -m dispatch_priority --config config/benchmark.json --case both
```

The example script writes to `outputs/dh_example/`, whereas the packaged command defaults to `outputs/`. Both produce:

- `calculated_dispatch.csv` and `mixed_dispatch.csv`: timestamps, demand and each generator's hourly heat output (MW).
- `calculated_summary.json` and `mixed_summary.json`: annual/period energy totals (MWh), actual operating costs (EUR), priority ranks, optimisation stages and cost-limit audit.

**Suggested evaluation:** Compare the useful heat supplied by each generator, actual economic cost, and `economic_cost_cap_residual_eur`. For a successful numerical cost-cap check, the residual should be nonnegative within the audit threshold. The example's 48-hour energy totals depend on the bundled demand data.

### Editing the example

1. Copy `config/benchmark.json` to `config/my_benchmark.json` (ignored by Git).
2. Edit the values under `technical` for the generator capacities, COP/efficiencies and input energy prices.
3. Edit `priorities.mixed` to any combination of `"high"`, `"medium"`, `"low"`, or `"calculated"`.
4. Supply a CSV with `timestamp,demand_mw` columns and **consecutive hourly timestamps** using `YYYY-MM-DD HH:MM:SS`.
5. Reference the CSV with `demand_csv` (relative to the project root) and run:

```bat
python -m dispatch_priority --config config/my_benchmark.json --case both
```

These changes need no modification to the extension source. To make scenario-specific changes independently, retain separate JSON configurations.

## How the optimiser works

Let \(C(x)\) be the actual net operating expenditure computed from the original oemof.solph objective, and \(C^*\) its unconstrained minimum.

1. **Economic baseline:** Solve \(\min C(x)\) with the normal equipment and energy-balance constraints.
2. **Economic safeguard:** For models with assigned manual priorities, impose \(C(x)\le C^*+\Delta C\).
3. **Hierarchical dispatch:** Optimise High-generation utilisation, then Medium generation, and finally discourage Low generation, retaining the previously optimised levels through additional Pyomo constraints.
4. **Report separately:** Store the original economic optimum, final *actual* operating cost, permitted cost increase, and per-generator dispatch.

For this demonstration, \(\Delta C = 0.005\,C_{\mathrm{gross}}\): an illustrative **0.5% of gross operating expenditure**. Since this demonstration has no export revenue, gross expenditure equals net expenditure. The default **is not a universally validated threshold**; users should check sensitivity for their own systems. Additional solves are needed when manual priorities are assigned, and the final operating cost can be higher than the purely economic minimum.

No energy price, fuel price, technical efficiency or actual monetary O&M parameter is altered to enforce preference. The hierarchy is an **additional optimisation objective**, not an actual cost item. Unlike hard dispatch rules, the economic bound can prevent a preferred unit from displacing a much cheaper generator.

**CHP and electricity export:** The underlying economic model can account for market revenues, but this initial example does **not** contain CHP or export flows. Models with positive export revenues require a robust *gross operating cost* reference distinct from net cost. CHP, thermal storage, energy-network constraints, outages, and minimum-load constraints are not yet validated by this package.

## Package layout

```text
dh-solph-dispatch-priority/
├── examples/run_dh_example.py       # Standalone, readable 48-hour example script
├── config/benchmark.json            # Model assumptions and both priority cases
├── data/samples/sample_48h.csv      # Synthetic hourly demand
├── src/dispatch_priority/           # Importable Python extension
│   ├── benchmark.py                 # Build solph heat-system model
│   └── priorities.py                # Pyomo hierarchy and cost-limit enforcement
├── tests/                            # Unit and solver-integration tests
├── docs/                             # Validation and publishing notes
├── environment.yml                  # Dedicated Conda environment
├── requirements.txt                 # Optional pip dependencies
├── pyproject.toml                   # Package metadata and dependencies
└── .github/workflows/tests.yml      # Automated GitHub tests
```

## Environment and troubleshooting

**Recommended:** Windows 10/11, Anaconda/Miniconda, Python 3.11, oemof.solph 0.6.x, Pyomo, HiGHS, pandas, pytest. Git is only needed to publish or clone the project, not to run the example. The exact dependency constraints are in `environment.yml` and `pyproject.toml`.

- **`ModuleNotFoundError: dispatch_priority`**: Activate `dh-solph-priority` and execute `python -m pip install -e .` from the directory containing `pyproject.toml`.
- **Solver unavailable**: Check `python -c "import highspy; print(highspy.Highs().version())"` and verify HiGHS is installed in the active environment.
- **`CondaValueError` / environment exists**: Activate the existing environment or use `conda env update -f environment.yml --prune` after reviewing the dependency changes.
- **`import file mismatch` in pytest**: Run `python -m pytest -q tests`; archived test directories should remain outside the active test discovery path.
- **Missing input CSV or invalid timestamps**: Check `demand_csv` relative to the project root and ensure consecutive hourly timestamps, with no gaps or duplicate local times.
- **Economic cap audit error**: Review solver feasibility tolerances and the size of the allowed increase. Never conceal a failing economic-cap check by silently changing cost data.

## Verification and limitations

The standalone v0.3 core previously passed **13 local tests** with oemof.solph/HiGHS (including Medium-priority behaviour, zero-price preference tests, and cost-cap checks). Results from those tests are *not* proof of performance on a real DH system. GitHub Actions also executes the bundled 48-hour demonstration as a smoke test.

This repository includes only public **synthetic demand**. Private full-year inputs, commercial reference results, utility data and simulation outputs are deliberately excluded. No measured-weather coupling is used in the example.

## Applications and collaboration

The methods demonstrated here are relevant to **district heating and cooling (DHC)**, **thermal energy system optimisation**, **renewable and waste-heat integration**, and **operational flexibility** in heat networks. The project is designed as a small, reproducible foundation for further research and engineering applications, including more complex heat-generation portfolios and eventually thermal energy storage or CHP modelling. These additional applications have not yet been validated in this release.

Research discussions, technically grounded feature suggestions, reproducible benchmarks, and collaborative development are welcome through **GitHub Issues and pull requests**. In particular, contributions involving district heating decarbonisation, heat-network operation and resilient thermal infrastructure align with the direction of the project. This repository demonstrates an approach and is not a claim of commercial software readiness.

**Topics:** district heating optimisation; district heating and cooling; DHC; thermal energy systems; renewable heat; dispatch optimisation; heat-network flexibility; Pyomo; oemof.solph; linear programming; operational priorities.

## Credits and independence

The extension is independently maintained and depends on [oemof.solph](https://github.com/oemof/oemof-solph) and [Pyomo](https://www.pyomo.org/). It is not endorsed by their maintainers and does not modify their upstream packages. See their documentation and licenses separately.

## License

MIT License for this independent source code, subject to ownership/permission verification before public release; see `LICENSE`. Upstream dependency licenses remain their own.
