# Extended SFI AHP Calculator & Methodology Cross-Check

A zero-dependency Python command-line tool (using only the Python standard library) for calculating Analytic Hierarchy Process (AHP) weights, verifying consistency ratios, cross-checking thesis methodology tables, and evaluating the extended **Smart Flexibility Indicator (SFI')** and **FlexScore'** for buildings.

## Scope & Methodology

This implementation extends the Smart Readiness Indicator (SRI) service catalog with **5 custom flexibility services** (`L_max = 3`) and recalculates the AHP pairwise comparison matrices and weights across the **8 modified SFI equations** while preserving the 2 unchanged equations:

| Custom SRI Service | Description | SRI Domain | Mapped SFI Parameters |
|---|---|---|---|
| `WA-1` | Load-shifting control of wet/white appliances | Electricity (`E`) | `F3`, `F8`, `F10` |
| `DCB-1` | Dynamic Comfort Band (AI/ML user comfort tolerance) | Monitoring & Control (`MC`) | `F4`, `F7`, `F8` |
| `DP-1` | Automated response to Dynamic Pricing (ToU / Real-Time APIs) | Monitoring & Control (`MC`) | `F3`, `F5`, `F8`, `F10` |
| `RF-1` | Commercial refrigeration & cold storage flexibility | Cooling (`C`) / Custom | `F2`, `F8` |
| `P2P-1` | P2P energy trading, Energy Communities (REC) & Aggregators | Electricity (`E`) / `MC` | `F1`, `F3`, `F5`, `F10` |

### Equations, Dimensions & Overall Indices

- **Modified Equations (AHP Recalculated):** `Z'1 (F1)`, `Z'2 (F2)`, `Z'3 (F3)`, `Z'4 (F4)`, `Z'5 (F5)`, `Z'7 (F7)`, `Z'8 (F8)`, `Z'10 (F10)`
- **Unchanged Equations:** `Z'6 (F6)`, `Z'9 (F9)`
- **Dimensions & Overall Indices:**
  - `G' = (Z'1 + Z'2 + Z'3) / 3` (Storage & Grid Interaction)
  - `O' = (Z'4 + Z'5 + Z'6) / 3` (Monitoring & Observability)
  - `C' = (Z'7 + Z'8 + Z'9 + Z'10) / 4` (Controllability)
  - `SFI' = (G' + O' + C') / 3`
  - `FlexScore' = SFI' × OFI`

## Verification Summary (Cross-Check)

Running `--cross-check` executes **130 automated checks** against the methodology document:
- **AHP Matrices & Weights (72 checks):** Confirms matrix reciprocity (`a_ij × a_ji = 1`), exact and 3-decimal balanced weights (`sum = 1.000`), consistency ratios (`CR <= 0.0104 < 0.10`), and agreement with the principal eigenvector (`max delta = 0.00094 < 0.0010`).
- **Normalization Functions (14 checks):** Verifies threshold, linear, and piecewise step functions `g(L)` across functionality levels `L = 0..3` for all 5 custom services.
- **Building 5 Case Study (44 checks):** Reproduces Table 25 parameter gains and final indices across all scenarios (`Scenario 0`: `SFI' = 23.79%`, `Scenario 1 (L=2)`: `31.25%`, `Scenario 2 (L=3)`: `37.18%`, `Mixed use (L=3)`: `39.48%`).

## Repository Files

- `ahp_sfi_calculator.py` — Main CLI script implementing AHP weight derivation (column normalization & row averaging), principal eigenvector validation, normalization rules `g(L)`, 130 automated cross-checks, and Markdown report generation.
- `sfi_scenario_template.json` — Editable JSON template for entering a building's service functionality levels (`L`), legacy normalized scores (`F5`, `F10`), fixed `Z6`, `Z9` values, and `OFI`.
- `crosscheck_report.md` — Verification report confirming agreement across all AHP tables, normalization rules, and Building 5 case-study scenarios.
- `sfi_extended_report.md` — Sample detailed calculation report generated from the scenario template.

## Requirements

- **Python 3.10+** (no external packages or `pip install` required).

## Usage

Run the script from the terminal inside the repository directory:

### 1. Run the Methodology Cross-Check (130 Checks)
Verifies all AHP weights, `lambda_max`, `CI`, `RI`, `CR < 0.10`, principal eigenvector deviation, normalization rules, and Building 5 case-study increments:
```bash
python ahp_sfi_calculator.py --cross-check
```

### 2. Generate a Blank Scenario Input File
Creates a new editable JSON template for a building:
```bash
python ahp_sfi_calculator.py --template building_scenario.json
```

### 3. Calculate Building Scores & Export Detailed Report
Reads a populated scenario JSON file and writes the full step-by-step matrices, weights, equation breakdowns, and final indices to a Markdown report:
```bash
python ahp_sfi_calculator.py --input sfi_scenario_template.json --output sfi_extended_report.md
```

> **Note on Inputs:** In the default `sfi_scenario_template.json`, all service functionality levels are initialized to `0` and `Z6`, `Z9`, and `ofi` (entered as a fraction in `[0, 1]`, e.g. `0.435` for `43.5%`) are set to `null`. Legacy `g_5,s` and `g_10,s` normalized scores are provided explicitly under `legacy_normalized`. Populate these fields before running `--input` to evaluate a specific building.