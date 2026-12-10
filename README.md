# Extended SFI AHP Calculator & Methodology Cross-Check

A zero-dependency Python CLI tool (standard library only) for calculating Analytic Hierarchy Process (AHP) weights, verifying consistency ratios, cross-checking thesis methodology tables, and evaluating the extended **Smart Flexibility Indicator (SFI')** and **FlexScore'** for buildings.

## Requirements

- **Python 3.10+** (no external packages or `pip install` required).

## Usage

Run the script from the terminal inside the repository directory *(on Windows, replace `python` with `py` if needed)*:

### 1. Run the Methodology Cross-Check (130 Checks)
Verifies all AHP weights (exact and 3-decimal balanced rounding), `lambda_max`, `CI`, `RI`, `CR < 0.10`, matrix reciprocity, principal eigenvector deviation, normalization rules `g(L)`, and Building 5 case-study scenarios:
```bash
python ahp_sfi_calculator.py --cross-check
```

### 2. Generate a Blank Scenario Input File
Creates an editable JSON template initialized to `0` / `null`:
```bash
python ahp_sfi_calculator.py --template building_scenario.json
```

### 3. Evaluate a Building & Export a Detailed Report
Reads a populated scenario JSON file and writes the full AHP matrices, weights, equation breakdowns, and final indices to a Markdown report:
```bash
python ahp_sfi_calculator.py --input examples/building5_scenario2.json --output building5_report.md
```

**Note on Inputs:** Populate `levels` (43 SRI services), `legacy_normalized` (`F5`, `F10` values in `[0, 1]`), `fixed_z` (`Z6`, `Z9`), and `ofi` (as a fraction in `[0, 1]`, e.g., `0.435` for `43.5%`) before running `--input`.

## Methodology Overview

Extends the SRI catalog with **5 custom flexibility services** (`L_max = 3`) and recalculates AHP weights across the **8 modified SFI equations** (`Z'1`–`Z'5`, `Z'7`, `Z'8`, `Z'10`) while preserving `Z'6` and `Z'9`:

| Custom SRI Service | Description | SRI Domain | Mapped SFI Parameters |
|---|---|---|---|
| `WA-1` | Load-shifting control of wet/white appliances | Electricity (`E`) | `F3`, `F8`, `F10` |
| `DCB-1` | Dynamic Comfort Band (AI/ML user comfort tolerance) | Monitoring & Control (`MC`) | `F4`, `F7`, `F8` |
| `DP-1` | Automated response to Dynamic Pricing (ToU / Real-Time APIs) | Monitoring & Control (`MC`) | `F3`, `F5`, `F8`, `F10` |
| `RF-1` | Commercial refrigeration & cold storage flexibility | Cooling (`C`) / Custom | `F2`, `F8` |
| `P2P-1` | P2P energy trading, Energy Communities (REC) & Aggregators | Electricity (`E`) / `MC` | `F1`, `F3`, `F5`, `F10` |

- **Dimensions & Indices:** `G' = (Z'1 + Z'2 + Z'3) / 3`, `O' = (Z'4 + Z'5 + Z'6) / 3`, `C' = (Z'7 + Z'8 + Z'9 + Z'10) / 4`, `SFI' = (G' + O' + C') / 3`, `FlexScore' = SFI' × OFI`
- **Cross-Check Summary (130/130 passed):** 72 AHP checks (`CR <= 0.0104 < 0.10`, eigenvector `max delta = 0.00094`), 14 normalization checks, and 44 Building 5 case-study checks (`Scenario 0`: `23.79%`, `Scenario 1 (L=2)`: `31.25%`, `Scenario 2 (L=3)`: `37.18%`, `Mixed use (L=3)`: `39.48%`).

## Repository Files

- [`ahp_sfi_calculator.py`](./ahp_sfi_calculator.py) — Main CLI script (AHP weight solver, eigenvector check, `g(L)` normalization, 130 cross-checks, and Markdown report generator).
- [`sfi_scenario_template.json`](./sfi_scenario_template.json) — Blank editable JSON input template for evaluating any building.
- [`examples/building5_scenario2.json`](./examples/building5_scenario2.json) — Populated example input (Building 5, Scenario 2: full residential upgrade, `OFI = 0.435`).
- [`examples/building5_sample_report.md`](./examples/building5_sample_report.md) — Sample detailed report generated from the Building 5 input (`130/130` checks, `SFI' = 37.18%`, `FlexScore' = 16.18%`).
- [`code-documentation.md`](./code-documentation.md) — Detailed technical documentation of the code architecture, mathematical mappings, and verification suite (in Greek).