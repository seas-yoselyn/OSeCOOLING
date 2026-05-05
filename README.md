# OSeCOOLING

**An open-source OSeMOSYS-based energy system optimization model for the refrigeration and air conditioning (RAC) sector with endogenous refrigerant choice.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Built on OSeMOSYS](https://img.shields.io/badge/Built%20on-OSeMOSYS-blue)](http://www.osemosys.org/)

---

## Overview

The cooling sector faces a dual decarbonization challenge: direct emissions from high-GWP refrigerant leakage and indirect emissions from the electricity, diesel, and gasoline consumed to power cooling equipment. These two levers have not previously been co-optimized within an open-source energy system optimization framework.

OSeCOOLING fills this gap. It determines the **least-cost portfolio of cooling technologies** that meets sectoral demand under a total CO₂-equivalent emission constraint, where the optimizer simultaneously evaluates equipment type, efficiency tier, and refrigerant as competing decision variables. When the optimizer selects a technology, it implicitly selects a refrigerant with its associated GWP, leakage profile, and direct emission trajectory — making Kigali Amendment compliance an outcome of cost minimization rather than a post-hoc accounting exercise.

The model is demonstrated for **Costa Rica** across four policy scenarios, but is designed for adaptation to any country context with available demand and cost data.

---

## Key Features

- **Endogenous refrigerant choice** — refrigerant selection emerges from optimization, not pre-assignment
- **Seven demand sectors** — domestic, commercial, industrial, food retail refrigeration, domestic refrigeration, mobile (passenger), and transport cooling
- **Comprehensive emission accounting** — direct refrigerant emissions + indirect electricity, diesel, and gasoline emissions, all within a single CO₂e constraint
- **12 refrigerants** — including high-GWP HFCs (R-410A, R-404A, R-407C, R-134a, R-32), natural refrigerants (R-290, R-717, R-744, R-600a), and HFOs (HFO-1234yf, R-1234ze)
- **Heat pumps as endogenous pathways** — competing against conventional AC across residential, commercial, and industrial sectors
- **Kigali Amendment phasedown** — implemented as an AnnualEmissionLimit on HFC-class emissions; compliance emerges from cost minimization
- **Open-source and modular** — built on OSeMOSYS; adaptable to any country context

---

## Model Structure

OSeCOOLING is built on the [OSeMOSYS](http://www.osemosys.org/) linear programming framework. The objective function minimizes total discounted system cost:

```
min Σ_t [ Σ_tech ( CAPEX·NewCap + OPEX·Activity ) · DF(t) ]
```

subject to demand satisfaction for each sector and timeslice, capacity constraints, and a binding annual CO₂e limit.

### Demand Sectors

| Sector | Equipment types | Typical capacity |
|---|---|---|
| Domestic | Mini-splits, window units, portable AC, air-source heat pumps | 2–18 kW |
| Commercial | Rooftop units, VRF systems, chillers, heat pump chillers | 18–350 kW |
| Industrial | Large chillers, ammonia systems, CO₂ transcritical, industrial heat pumps | >350 kW |
| Food Retail Refrigeration | Centralized supermarket systems, plug-in cases | 0.5–100 kW |
| Domestic Refrigeration | Household refrigerators and freezers | 0.1–0.5 kW |
| Mobile — Passenger | Passenger vehicle AC (gasoline, diesel, electric) | 2–8 kW |
| Transport | Bus and freight vehicle AC and refrigeration | 5–20 kW |

### Refrigerants

| Refrigerant | GWP (AR6) | Kigali status |
|---|---|---|
| R-410A | 2,088 | Phasedown target |
| R-404A | 3,922 | Priority phasedown |
| R-407C | 1,774 | Phasedown target |
| R-134a | 1,430 | Phasedown target |
| R-32 | 675 | Medium-GWP; counts toward Kigali cap |
| R-22 | 1,810 | Montreal Protocol phaseout |
| R-290 (propane) | 3 | Natural; exempt from Kigali cap |
| R-717 (ammonia) | 0 | Natural; exempt from Kigali cap |
| R-744 (CO₂) | 1 | Natural; exempt from Kigali cap |
| R-600a (isobutane) | 3 | Natural; exempt from Kigali cap |
| HFO-1234yf | <1 | Ultra-low GWP; exempt from Kigali cap |
| R-1234ze | 7 | Ultra-low GWP; exempt from Kigali cap |

### Direct Emission Formula

Annual direct emissions per technology are calculated as:

```
E_direct = N × C × (L_annual + L_EOL / T) × GWP
```

Where:
- `N` = number of installed units (derived from capacity)
- `C` = refrigerant charge per unit (kg)
- `L_annual` = annual leakage rate (% of charge)
- `L_EOL` = end-of-life loss rate (% of charge)
- `T` = equipment lifetime (years)
- `GWP` = 100-year global warming potential

Leakage rates follow IPCC 2019 Refinement defaults (Chapter 7, Table 7.9).

---

## Scenarios (Costa Rica Demonstration)

| Scenario | Grid | CO₂e constraint | Purpose |
|---|---|---|---|
| **S1: Base Case** | Costa Rica (~99% renewable) | None — legacy stock locked | Business-as-usual emission trajectory |
| **S2: Kigali Amendment** | Costa Rica (~99% renewable) | Kigali A5 Group 1 phasedown schedule | Least-cost Kigali compliance pathway |
| **S3: Proactive Policy** | Costa Rica (~99% renewable) | Kigali A5 Group 1 phasedown schedule | Effect of HP subsidies and relaxed deployment constraints |
| **S4: Fossil Grid** | Central American average (~180 kt CO₂e/PJ) | Kigali A5 Group 1 phasedown schedule | Model transferability to fossil-grid countries |

### Key Findings

1. **The dominant decarbonization lever is determined by grid carbon intensity.** On a fossil grid, indirect electricity emissions account for over 90% of total cooling-sector CO₂e by 2040 — refrigerant regulation alone is insufficient. On a near-zero grid, Kigali compliance drives a near-complete transition from R-410A to R-290 heat pumps, achieving a 74% emission reduction by 2050 relative to 2025.

2. **The technology transition pathway is robust to supply-side instruments.** S2 and S3 converge on the same technology destination. Supply-side subsidies reduce cost and accelerate deployment but do not redirect the transition.

---

## Repository Structure

```
OSeCOOLING/
├── data/
│   ├── costa_rica/          # Full Costa Rica input dataset
│   │   ├── demand/          # Sectoral demand projections (GBTU/year)
│   │   ├── technologies/    # CAPEX, OPEX, efficiency, lifetime parameters
│   │   ├── emission_factors/ # Grid, fuel, and refrigerant emission factors
│   │   └── scenarios/       # Scenario-specific parameter files
│   └── template/            # Empty template for new country applications
├── model/
│   ├── osecooling.txt       # Main OSeMOSYS model file
│   └── osecooling.xlsx      # Model structure in spreadsheet format
├── results/
│   └── costa_rica/          # Output files for all four scenarios
├── docs/
│   ├── methodology.md       # Extended methodology documentation
│   └── adaptation_guide.md  # Step-by-step guide for new country applications
└── README.md
```

---

## Requirements

OSeCOOLING runs on the [OSeMOSYS](http://www.osemosys.org/) framework. You will need:

- **OSeMOSYS** (GNU MathProg or Python version) — [installation instructions](http://www.osemosys.org/get-started.html)
- **GLPK** or another linear programming solver (e.g., CBC, CPLEX, Gurobi)
- **Python 3.8+** (optional, for result processing and visualization)

---
