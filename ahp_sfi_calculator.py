#!/usr/bin/env python3
"""Calculate the extended SFI AHP weights and export a detailed report.

The script uses only the Python standard library. Run with --template to create
an editable JSON input file, then pass that file with --input.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


RI_VALUES = {
    3: 0.58,
    4: 0.90,
    5: 1.12,
    6: 1.24,
    7: 1.32,
    8: 1.41,
    12: 1.48,
    13: 1.56,
    14: 1.57,
    15: 1.59,
}

# Reference results transcribed from Tables 7, 9, 11, 14, 16, 18, 20, 22,
# and 23 of the methodology document. Four-decimal values are rounded in the
# document, so comparisons use a tolerance slightly larger than half a unit.
AHP_REFERENCE = {
    "Z'1": {
        "weights": (0.4713, 0.3603, 0.1684),
        "rounded_weights": (0.471, 0.360, 0.169),
        "lambda_max": 3.0047,
        "ci": 0.0023,
        "ri": 0.58,
        "cr": 0.0040,
        "eigenvector_delta": 0.00020,
    },
    "Z'2": {
        "weights": (0.2946, 0.1847, 0.1290, 0.1434, 0.0828, 0.0828, 0.0828),
        "rounded_weights": (0.294, 0.185, 0.129, 0.143, 0.083, 0.083, 0.083),
        "lambda_max": 7.0466,
        "ci": 0.0078,
        "ri": 1.32,
        "cr": 0.0059,
        "eigenvector_delta": 0.00094,
    },
    "Z'3": {
        "weights": (0.2151, 0.1665, 0.1665, 0.1365, 0.1127, 0.1320, 0.0708),
        "rounded_weights": (0.215, 0.166, 0.166, 0.137, 0.113, 0.132, 0.071),
        "lambda_max": 7.0736,
        "ci": 0.0123,
        "ri": 1.32,
        "cr": 0.0093,
        "eigenvector_delta": 0.00038,
    },
    "Z'4": {
        "weights": (0.2956, 0.2275, 0.1648, 0.1648, 0.1472),
        "rounded_weights": (0.296, 0.227, 0.165, 0.165, 0.147),
        "lambda_max": 5.0238,
        "ci": 0.0059,
        "ri": 1.12,
        "cr": 0.0053,
        "eigenvector_delta": 0.00041,
    },
    "Z'5": {
        "weights": (
            0.1520,
            0.1304,
            0.0976,
            0.0832,
            0.0780,
            0.0715,
            0.0688,
            0.0688,
            0.0616,
            0.0616,
            0.0515,
            0.0416,
            0.0334,
        ),
        "rounded_weights": (
            0.152,
            0.130,
            0.098,
            0.083,
            0.078,
            0.071,
            0.069,
            0.069,
            0.062,
            0.062,
            0.051,
            0.042,
            0.033,
        ),
        "lambda_max": 13.0594,
        "ci": 0.0049,
        "ri": 1.56,
        "cr": 0.0032,
        "eigenvector_delta": 0.00007,
    },
    "Z'7": {
        "weights": (0.1655, 0.1655, 0.1655, 0.1655, 0.1370, 0.0952, 0.1060),
        "rounded_weights": (0.166, 0.166, 0.166, 0.166, 0.136, 0.095, 0.105),
        "lambda_max": 7.0360,
        "ci": 0.0060,
        "ri": 1.32,
        "cr": 0.0045,
        "eigenvector_delta": 0.00029,
    },
    "Z'8": {
        "weights": (
            0.1236,
            0.1075,
            0.0992,
            0.0983,
            0.0983,
            0.0891,
            0.0891,
            0.0848,
            0.0606,
            0.0606,
            0.0445,
            0.0445,
        ),
        "rounded_weights": (
            0.124,
            0.108,
            0.099,
            0.098,
            0.098,
            0.089,
            0.089,
            0.085,
            0.061,
            0.061,
            0.044,
            0.044,
        ),
        "lambda_max": 12.1696,
        "ci": 0.0154,
        "ri": 1.48,
        "cr": 0.0104,
        "eigenvector_delta": 0.00044,
    },
    "Z'10": {
        "weights": (
            0.1168,
            0.1049,
            0.1049,
            0.0989,
            0.0965,
            0.0930,
            0.0930,
            0.0584,
            0.0584,
            0.0483,
            0.0465,
            0.0465,
            0.0169,
            0.0169,
        ),
        "rounded_weights": (
            0.117,
            0.105,
            0.105,
            0.099,
            0.096,
            0.093,
            0.093,
            0.058,
            0.058,
            0.048,
            0.047,
            0.047,
            0.017,
            0.017,
        ),
        "lambda_max": 14.0879,
        "ci": 0.0068,
        "ri": 1.57,
        "cr": 0.0043,
        "eigenvector_delta": 0.00017,
    },
}

CASE_STUDY_Z = {
    "Scenario 0": {
        "Z'1": 0.000,
        "Z'2": 0.083,
        "Z'3": 0.215,
        "Z'4": 0.318,
        "Z'5": 0.434,
        "Z'6": 0.560,
        "Z'7": 0.332,
        "Z'8": 0.160,
        "Z'9": 0.000,
        "Z'10": 0.216,
    },
    "Scenario 1 (L=2)": {
        "Z'1": 0.169,
        "Z'2": 0.083,
        "Z'3": 0.376,
        "Z'4": 0.318,
        "Z'5": 0.509,
        "Z'6": 0.560,
        "Z'7": 0.395,
        "Z'8": 0.307,
        "Z'9": 0.000,
        "Z'10": 0.361,
    },
    "Scenario 2 (L=3)": {
        "Z'1": 0.169,
        "Z'2": 0.083,
        "Z'3": 0.536,
        "Z'4": 0.465,
        "Z'5": 0.584,
        "Z'6": 0.560,
        "Z'7": 0.427,
        "Z'8": 0.381,
        "Z'9": 0.000,
        "Z'10": 0.459,
    },
    "Mixed use (L=3)": {
        "Z'1": 0.169,
        "Z'2": 0.226,
        "Z'3": 0.536,
        "Z'4": 0.465,
        "Z'5": 0.584,
        "Z'6": 0.560,
        "Z'7": 0.427,
        "Z'8": 0.466,
        "Z'9": 0.000,
        "Z'10": 0.459,
    },
}

CASE_STUDY_INDICES = {
    "Scenario 0": {"G'": 0.099, "O'": 0.438, "C'": 0.177, "SFI'": 0.2379, "FlexScore'": 0.1035},
    "Scenario 1 (L=2)": {"G'": 0.209, "O'": 0.462, "C'": 0.266, "SFI'": 0.3125, "FlexScore'": 0.1359},
    "Scenario 2 (L=3)": {"G'": 0.263, "O'": 0.536, "C'": 0.317, "SFI'": 0.3718, "FlexScore'": 0.1618},
    "Mixed use (L=3)": {"G'": 0.310, "O'": 0.536, "C'": 0.338, "SFI'": 0.3948, "FlexScore'": 0.1717},
}

NEW_SERVICES = {"WA-1", "DCB-1", "DP-1", "RF-1", "P2P-1"}


@dataclass(frozen=True)
class EquationSpec:
    equation: str
    parameter: str
    services: tuple[str, ...]
    old_weights: dict[str, float]
    judgments: dict[tuple[str, str], float]


@dataclass(frozen=True)
class AHPResult:
    spec: EquationSpec
    matrix: list[list[float]]
    weights: list[float]
    lambda_max: float
    consistency_index: float
    consistency_ratio: float


def _pairs(
    rows: dict[str, dict[str, float]],
) -> dict[tuple[str, str], float]:
    return {
        (row, column): value
        for row, columns in rows.items()
        for column, value in columns.items()
    }


EQUATIONS = (
    EquationSpec(
        "Z'1",
        "F1",
        ("EV16", "E3", "P2P-1"),
        {"EV16": 0.55, "E3": 0.45},
        _pairs({"EV16": {"P2P-1": 3}, "E3": {"P2P-1": 2}}),
    ),
    EquationSpec(
        "Z'2",
        "F2",
        ("E3", "H1f", "C1g", "RF-1", "DHW1a", "DHW1b", "DHW1d"),
        {
            "E3": 0.35,
            "H1f": 0.20,
            "C1g": 0.15,
            "DHW1a": 0.10,
            "DHW1b": 0.10,
            "DHW1d": 0.10,
        },
        _pairs(
            {
                "RF-1": {
                    "E3": 0.5,
                    "H1f": 0.5,
                    "C1g": 1,
                    "DHW1a": 2,
                    "DHW1b": 2,
                    "DHW1d": 2,
                }
            }
        ),
    ),
    EquationSpec(
        "Z'3",
        "F3",
        ("MC25", "MC30", "E8", "DP-1", "P2P-1", "E4", "WA-1"),
        {"MC25": 0.30, "MC30": 0.25, "E8": 0.25, "E4": 0.20},
        _pairs(
            {
                "DP-1": {
                    "MC25": 0.5,
                    "MC30": 1,
                    "E8": 1,
                    "P2P-1": 1,
                    "E4": 1,
                    "WA-1": 2,
                },
                "P2P-1": {
                    "MC25": 0.5,
                    "MC30": 0.5,
                    "E8": 0.5,
                    "E4": 1,
                    "WA-1": 2,
                },
                "WA-1": {
                    "MC25": 1 / 3,
                    "MC30": 0.5,
                    "E8": 0.5,
                    "E4": 0.5,
                },
            }
        ),
    ),
    EquationSpec(
        "Z'4",
        "F4",
        ("MC9", "V1a", "DE2", "L1a", "DCB-1"),
        {"MC9": 0.35, "V1a": 0.25, "DE2": 0.20, "L1a": 0.20},
        _pairs(
            {
                "DCB-1": {
                    "MC9": 0.5,
                    "V1a": 0.5,
                    "DE2": 1,
                    "L1a": 1,
                }
            }
        ),
    ),
    EquationSpec(
        "Z'5",
        "F5",
        (
            "MC13",
            "E12",
            "MC28",
            "EV17",
            "DP-1",
            "P2P-1",
            "E2",
            "E11",
            "H3",
            "C3",
            "DHW3",
            "V6",
            "DE4",
        ),
        {
            "MC13": 0.18,
            "E12": 0.15,
            "MC28": 0.12,
            "EV17": 0.10,
            "E2": 0.08,
            "E11": 0.08,
            "H3": 0.07,
            "C3": 0.07,
            "DHW3": 0.06,
            "V6": 0.05,
            "DE4": 0.04,
        },
        _pairs(
            {
                "DP-1": {
                    "MC13": 0.5,
                    "E12": 0.5,
                    "MC28": 1,
                    "EV17": 1,
                    "E2": 1,
                    "E11": 1,
                    "H3": 1,
                    "C3": 1,
                    "DHW3": 2,
                    "V6": 2,
                    "DE4": 3,
                    "P2P-1": 1,
                },
                "P2P-1": {
                    "MC13": 0.5,
                    "E12": 0.5,
                    "MC28": 1,
                    "EV17": 1,
                    "E2": 1,
                    "E11": 1,
                    "H3": 1,
                    "C3": 1,
                    "DHW3": 1,
                    "V6": 2,
                    "DE4": 2,
                },
            }
        ),
    ),
    EquationSpec(
        "Z'7",
        "F7",
        ("V1c", "V1a", "DE1", "H1a", "C1a", "DCB-1", "L2"),
        {
            "V1c": 0.18,
            "V1a": 0.18,
            "DE1": 0.18,
            "H1a": 0.18,
            "C1a": 0.16,
            "L2": 0.12,
        },
        _pairs(
            {
                "DCB-1": {
                    "V1c": 0.5,
                    "V1a": 0.5,
                    "DE1": 0.5,
                    "H1a": 0.5,
                    "C1a": 1,
                    "L2": 1,
                }
            }
        ),
    ),
    EquationSpec(
        "Z'8",
        "F8",
        (
            "EV16",
            "E8",
            "DP-1",
            "E4",
            "MC3",
            "H4",
            "C4",
            "RF-1",
            "WA-1",
            "DCB-1",
            "DHW1a",
            "DHW1b",
        ),
        {
            "EV16": 0.18,
            "E8": 0.16,
            "E4": 0.14,
            "MC3": 0.14,
            "H4": 0.12,
            "C4": 0.12,
            "DHW1a": 0.07,
            "DHW1b": 0.07,
        },
        _pairs(
            {
                "DP-1": {
                    "EV16": 1,
                    "E8": 1,
                    "E4": 1,
                    "MC3": 1,
                    "H4": 1,
                    "C4": 1,
                    "RF-1": 1,
                    "WA-1": 2,
                    "DCB-1": 2,
                    "DHW1a": 2,
                    "DHW1b": 2,
                },
                "RF-1": {
                    "EV16": 0.5,
                    "E8": 1,
                    "E4": 1,
                    "MC3": 1,
                    "H4": 1,
                    "C4": 1,
                    "WA-1": 1,
                    "DCB-1": 1,
                    "DHW1a": 2,
                    "DHW1b": 2,
                },
                "WA-1": {
                    "EV16": 0.5,
                    "E8": 0.5,
                    "E4": 0.5,
                    "MC3": 0.5,
                    "H4": 0.5,
                    "C4": 0.5,
                    "DCB-1": 1,
                    "DHW1a": 2,
                    "DHW1b": 2,
                },
                "DCB-1": {
                    "EV16": 0.5,
                    "E8": 0.5,
                    "E4": 0.5,
                    "MC3": 0.5,
                    "H4": 0.5,
                    "C4": 0.5,
                    "WA-1": 1,
                    "DHW1a": 2,
                    "DHW1b": 2,
                },
            }
        ),
    ),
    EquationSpec(
        "Z'10",
        "F10",
        (
            "MC25",
            "EV16",
            "MC30",
            "P2P-1",
            "DP-1",
            "E8",
            "E4",
            "H4",
            "C4",
            "WA-1",
            "H1d",
            "C1d",
            "H1c",
            "C1c",
        ),
        {
            "MC25": 0.16,
            "EV16": 0.14,
            "MC30": 0.14,
            "E8": 0.12,
            "E4": 0.12,
            "H4": 0.08,
            "C4": 0.08,
            "H1d": 0.06,
            "C1d": 0.06,
            "H1c": 0.02,
            "C1c": 0.02,
        },
        _pairs(
            {
                "P2P-1": {
                    "MC25": 1,
                    "EV16": 1,
                    "MC30": 1,
                    "DP-1": 1,
                    "E8": 1,
                    "E4": 1,
                    "H4": 2,
                    "C4": 2,
                    "WA-1": 2,
                    "H1d": 2,
                    "C1d": 2,
                    "H1c": 5,
                    "C1c": 5,
                },
                "DP-1": {
                    "MC25": 1,
                    "EV16": 1,
                    "MC30": 1,
                    "E8": 1,
                    "E4": 1,
                    "H4": 2,
                    "C4": 2,
                    "WA-1": 2,
                    "H1d": 2,
                    "C1d": 2,
                    "H1c": 4,
                    "C1c": 4,
                },
                "WA-1": {
                    "MC25": 0.5,
                    "EV16": 0.5,
                    "MC30": 0.5,
                    "P2P-1": 0.5,
                    "DP-1": 0.5,
                    "E8": 0.5,
                    "E4": 0.5,
                    "H4": 1,
                    "C4": 1,
                    "H1d": 1,
                    "C1d": 1,
                    "H1c": 2,
                    "C1c": 2,
                },
            }
        ),
    ),
)


def build_ahp_result(spec: EquationSpec) -> AHPResult:
    size = len(spec.services)
    if size not in RI_VALUES:
        raise ValueError(f"No RI value from the document is available for n={size}.")

    matrix = [[1.0 for _ in range(size)] for _ in range(size)]
    for row in range(size):
        for column in range(row + 1, size):
            first = spec.services[row]
            second = spec.services[column]
            if first in spec.old_weights and second in spec.old_weights:
                value = spec.old_weights[first] / spec.old_weights[second]
            elif (first, second) in spec.judgments:
                value = spec.judgments[(first, second)]
            elif (second, first) in spec.judgments:
                value = 1 / spec.judgments[(second, first)]
            else:
                raise ValueError(
                    f"Missing pairwise comparison for {spec.parameter}: "
                    f"{first} versus {second}."
                )
            matrix[row][column] = value
            matrix[column][row] = 1 / value

    column_sums = [sum(matrix[row][column] for row in range(size)) for column in range(size)]
    normalized = [
        [matrix[row][column] / column_sums[column] for column in range(size)]
        for row in range(size)
    ]
    weights = [sum(row) / size for row in normalized]
    weighted_vector = [
        sum(matrix[row][column] * weights[column] for column in range(size))
        for row in range(size)
    ]
    lambda_max = sum(
        value / weights[index] for index, value in enumerate(weighted_vector)
    ) / size
    consistency_index = (lambda_max - size) / (size - 1)
    consistency_ratio = consistency_index / RI_VALUES[size]
    return AHPResult(
        spec,
        matrix,
        weights,
        lambda_max,
        consistency_index,
        consistency_ratio,
    )


def balanced_rounded_weights(
    weights: list[float],
    digits: int = 3,
    reference_weights: tuple[float, ...] | None = None,
) -> list[float]:
    scale = 10**digits
    if reference_weights is not None:
        if len(weights) != len(reference_weights):
            raise ValueError("Reference rounded weights do not match the AHP vector.")
        if abs(sum(reference_weights) - 1.0) > 1e-12:
            raise ValueError("Reference rounded weights must sum to 1.")
        if any(
            abs(value * scale - round(value * scale)) > 1e-9
            for value in reference_weights
        ):
            raise ValueError(f"Reference weights must have {digits} decimal places.")
        reference_groups: dict[float, set[float]] = {}
        for weight, reference in zip(weights, reference_weights):
            reference_groups.setdefault(round(weight, 12), set()).add(reference)
        if any(len(group) > 1 for group in reference_groups.values()):
            raise ValueError("Reference weights must preserve equal-weight symmetry.")
        if any(
            abs(actual - reference) > 0.0011
            for actual, reference in zip(weights, reference_weights)
        ):
            raise ValueError("Reference rounded weights differ too far from exact weights.")
        return list(reference_weights)

    target = round(sum(weights) * scale)
    initial = [
        int(
            (Decimal(str(weight * scale))).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            )
        )
        for weight in weights
    ]
    groups: dict[float, list[int]] = {}
    for index, weight in enumerate(weights):
        groups.setdefault(round(weight, 12), []).append(index)

    states: dict[int, tuple[int, float, dict[float, int]]] = {
        0: (0, 0.0, {})
    }
    for group_key, indices in groups.items():
        next_states: dict[int, tuple[int, float, dict[float, int]]] = {}
        for accumulated, (adjustment_cost, error_cost, changes) in states.items():
            for shift in range(-3, 4):
                group_change = len(indices) * shift
                total_change = accumulated + group_change
                candidate_changes = dict(changes)
                candidate_changes[group_key] = shift
                candidate_adjustment_cost = (
                    adjustment_cost + len(indices) * shift * shift
                )
                candidate_error_cost = error_cost + sum(
                    ((initial[index] + shift) / scale - weights[index]) ** 2
                    for index in indices
                )
                previous = next_states.get(total_change)
                if previous is None or (
                    candidate_adjustment_cost,
                    candidate_error_cost,
                ) < (previous[0], previous[1]):
                    next_states[total_change] = (
                        candidate_adjustment_cost,
                        candidate_error_cost,
                        candidate_changes,
                    )
        states = next_states

    required_change = target - sum(initial)
    if required_change not in states:
        raise ValueError("Could not balance rounded AHP weights to sum to 1.")
    changes = states[required_change][2]
    rounded = initial[:]
    for index, weight in enumerate(weights):
        rounded[index] += changes[round(weight, 12)]
    return [value / scale for value in rounded]


def all_service_ids() -> tuple[str, ...]:
    return tuple(dict.fromkeys(service for spec in EQUATIONS for service in spec.services))


def legacy_external_services(parameter: str) -> tuple[str, ...]:
    if parameter == "F5":
        return tuple(
            service
            for service in next(spec for spec in EQUATIONS if spec.parameter == "F5").services
            if service not in {"EV17", "DP-1", "P2P-1"}
        )
    if parameter == "F10":
        return tuple(
            service
            for service in next(spec for spec in EQUATIONS if spec.parameter == "F10").services
            if service not in {"EV16", "P2P-1", "DP-1", "WA-1"}
        )
    return ()


def make_template() -> dict[str, Any]:
    return {
        "_instructions": (
            "Replace example values with this building's functionality levels. "
            "For F5/F10, provide the legacy services' normalized scores from the "
            "original SFI method; these rules are not restated in the DOCX. "
            "Run ahp_sfi_calculator.py --cross-check to compare the implementation "
            "with the AHP tables and Building 5 results in the methodology document."
        ),
        "levels": {service: 0 for service in all_service_ids()},
        "legacy_normalized": {
            parameter: {service: 0.0 for service in legacy_external_services(parameter)}
            for parameter in ("F5", "F10")
        },
        "fixed_z": {"Z6": None, "Z9": None},
        "ofi": None,
    }


def _as_level(levels: dict[str, int], service: str) -> int:
    return levels[service]


def normalized_value(
    parameter: str,
    service: str,
    levels: dict[str, int],
    legacy_normalized: dict[str, dict[str, float]],
) -> tuple[float, str]:
    level = _as_level(levels, service)
    if parameter == "F1":
        if service == "EV16":
            return float(level == 2), f"I(L_{service}=2)"
        if service == "E3":
            return float(level == 4), f"I(L_{service}=4)"
        return float(level >= 2), f"I(L_{service}>=2)"
    if parameter == "F2":
        if service == "RF-1":
            return float(level >= 2), f"I(L_{service}>=2)"
        return float(level > 0), f"I(L_{service}>0)"
    if parameter == "F3":
        if service == "MC30":
            value = {0: 0.0, 1: 0.0, 2: 0.5, 3: 1.0}.get(level)
            if value is None:
                raise ValueError("MC30 must have a functionality level from 0 to 3.")
            return value, f"g_3,MC30(L_{service})"
        if service == "DP-1" or service == "P2P-1":
            value = {0: 0.0, 1: 0.0, 2: 0.5, 3: 1.0}[level]
            return value, f"g_3,{service}(L_{service})"
        if service == "WA-1":
            value = {0: 0.0, 1: 0.5, 2: 0.5, 3: 1.0}[level]
            return value, f"g_3,{service}(L_{service})"
        return float(level > 0), f"I(L_{service}>0)"
    if parameter == "F4":
        if service == "DCB-1":
            return float(level == 3), f"I(L_{service}=3)"
        divisor = {"MC9": 2, "V1a": 4, "DE2": 3, "L1a": 3}[service]
        if level > divisor:
            raise ValueError(f"{service} must be between level 0 and {divisor} for F4.")
        return level / divisor, f"L_{service}/{divisor}"
    if parameter == "F5":
        if service == "DP-1" or service == "P2P-1":
            value = {0: 0.0, 1: 0.0, 2: 0.5, 3: 1.0}[level]
            return value, f"g_5,{service}(L_{service})"
        if service == "EV17":
            if level > 2:
                raise ValueError("EV17 must be between level 0 and 2 for F5.")
            return level / 2, f"L_{service}/2"
        return legacy_normalized["F5"][service], f"g_5,s(L_{service})"
    if parameter == "F7":
        if service == "DCB-1":
            return level / 3, f"L_{service}/3"
        if level > 4:
            raise ValueError(f"{service} must be between level 0 and 4 for F7.")
        return level / 4, f"L_{service}/4"
    if parameter == "F8":
        if service in {"WA-1", "DCB-1", "DP-1", "RF-1"}:
            return level / 3, f"L_{service}/3"
        divisor = {
            "EV16": 2,
            "E8": 3,
            "E4": 3,
            "MC3": 3,
            "H4": 4,
            "C4": 4,
            "DHW1a": 3,
            "DHW1b": 3,
        }[service]
        if level > divisor:
            raise ValueError(f"{service} must be between level 0 and {divisor} for F8.")
        return level / divisor, f"L_{service}/{divisor}"
    if parameter == "F10":
        if service == "EV16":
            if level > 2:
                raise ValueError("EV16 must be between level 0 and 2 for F10.")
            return level / 2, f"L_{service}/2"
        if service == "WA-1":
            value = {0: 0.0, 1: 0.5, 2: 1.0, 3: 1.0}[level]
            return value, f"g_10,{service}(L_{service})"
        if service == "DP-1" or service == "P2P-1":
            value = {0: 0.0, 1: 0.0, 2: 0.5, 3: 1.0}[level]
            return value, f"g_10,{service}(L_{service})"
        return legacy_normalized["F10"][service], f"g_10,s(L_{service})"
    raise ValueError(f"Unknown parameter: {parameter}")


def principal_eigenvector(matrix: list[list[float]]) -> list[float]:
    size = len(matrix)
    vector = [1 / size] * size
    for _ in range(10_000):
        product = [
            sum(matrix[row][column] * vector[column] for column in range(size))
            for row in range(size)
        ]
        total = sum(product)
        updated = [value / total for value in product]
        if max(abs(updated[i] - vector[i]) for i in range(size)) < 1e-14:
            return updated
        vector = updated
    raise ArithmeticError("AHP principal eigenvector did not converge.")


def methodology_cross_check() -> list[tuple[str, bool, str]]:
    checks: list[tuple[str, bool, str]] = []

    def record(label: str, passed: bool, detail: str) -> None:
        checks.append((label, passed, detail))

    results = {spec.equation: build_ahp_result(spec) for spec in EQUATIONS}
    for equation, reference in AHP_REFERENCE.items():
        result = results[equation]
        weight_delta = max(
            abs(actual - expected)
            for actual, expected in zip(result.weights, reference["weights"])
        )
        eigenvector = principal_eigenvector(result.matrix)
        eigenvector_delta = max(
            abs(actual - exact)
            for actual, exact in zip(result.weights, eigenvector)
        )
        rounded_weights = balanced_rounded_weights(
            result.weights,
            reference_weights=reference["rounded_weights"],
        )
        rounded_weight_delta = max(
            abs(actual - expected)
            for actual, expected in zip(
                rounded_weights, reference["rounded_weights"]
            )
        )
        comparisons = (
            ("weights", weight_delta, 0.00006),
            ("published 3-decimal weights", rounded_weight_delta, 1e-12),
            ("lambda_max", abs(result.lambda_max - reference["lambda_max"]), 0.00011),
            ("CI", abs(result.consistency_index - reference["ci"]), 0.00006),
            ("RI", abs(RI_VALUES[len(result.spec.services)] - reference["ri"]), 1e-12),
            ("CR", abs(result.consistency_ratio - reference["cr"]), 0.00006),
            (
                "eigenvector delta",
                abs(eigenvector_delta - reference["eigenvector_delta"]),
                0.00006,
            ),
        )
        for metric, delta, tolerance in comparisons:
            record(
                f"{equation}: {metric}",
                delta <= tolerance,
                f"difference={delta:.8f}, tolerance={tolerance:.8f}",
            )
        record(
            f"{equation}: weight sum and CR threshold",
            abs(sum(result.weights) - 1.0) < 1e-12
            and result.consistency_ratio < 0.10,
            f"sum={sum(result.weights):.12f}, CR={result.consistency_ratio:.6f}",
        )
        reciprocal_error = max(
            abs(result.matrix[row][column] * result.matrix[column][row] - 1)
            for row in range(len(result.matrix))
            for column in range(len(result.matrix))
        )
        record(
            f"{equation}: reciprocal matrix",
            reciprocal_error < 1e-12,
            f"maximum reciprocal error={reciprocal_error:.3e}",
        )

    normalization_cases = (
        ("F3", "WA-1", (0.0, 0.5, 0.5, 1.0)),
        ("F3", "DP-1", (0.0, 0.0, 0.5, 1.0)),
        ("F3", "P2P-1", (0.0, 0.0, 0.5, 1.0)),
        ("F4", "DCB-1", (0.0, 0.0, 0.0, 1.0)),
        ("F5", "DP-1", (0.0, 0.0, 0.5, 1.0)),
        ("F5", "P2P-1", (0.0, 0.0, 0.5, 1.0)),
        ("F7", "DCB-1", (0.0, 1 / 3, 2 / 3, 1.0)),
        ("F8", "WA-1", (0.0, 1 / 3, 2 / 3, 1.0)),
        ("F8", "DCB-1", (0.0, 1 / 3, 2 / 3, 1.0)),
        ("F8", "DP-1", (0.0, 1 / 3, 2 / 3, 1.0)),
        ("F8", "RF-1", (0.0, 1 / 3, 2 / 3, 1.0)),
        ("F10", "WA-1", (0.0, 0.5, 1.0, 1.0)),
        ("F10", "DP-1", (0.0, 0.0, 0.5, 1.0)),
        ("F10", "P2P-1", (0.0, 0.0, 0.5, 1.0)),
    )
    empty_legacy = {
        parameter: {service: 0.0 for service in legacy_external_services(parameter)}
        for parameter in ("F5", "F10")
    }
    empty_levels = {service: 0 for service in all_service_ids()}
    for parameter, service, expected in normalization_cases:
        actual = tuple(
            normalized_value(
                parameter,
                service,
                {**empty_levels, service: level},
                empty_legacy,
            )[0]
            for level in range(4)
        )
        delta = max(abs(value - target) for value, target in zip(actual, expected))
        record(
            f"{parameter}/{service}: levels 0-3 normalization",
            delta < 1e-12,
            f"computed={actual}, expected={expected}",
        )

    scenarios = {
        "Scenario 1 (L=2)": {"WA-1": 2, "DCB-1": 2, "DP-1": 2, "P2P-1": 2},
        "Scenario 2 (L=3)": {"WA-1": 3, "DCB-1": 3, "DP-1": 3, "P2P-1": 3},
        "Mixed use (L=3)": {
            "WA-1": 3,
            "DCB-1": 3,
            "DP-1": 3,
            "P2P-1": 3,
            "RF-1": 3,
        },
    }
    for scenario_name, scenario_levels in scenarios.items():
        scenario_level_map = {**empty_levels, **scenario_levels}
        for equation, result in results.items():
            spec = result.spec
            new_service_gain = sum(
                weight
                * normalized_value(
                    spec.parameter,
                    service,
                    scenario_level_map,
                    empty_legacy,
                )[0]
                for service, weight in zip(spec.services, result.weights)
                if service in NEW_SERVICES
            )
            expected_gain = (
                CASE_STUDY_Z[scenario_name][equation]
                - CASE_STUDY_Z["Scenario 0"][equation]
            )
            delta = abs(new_service_gain - expected_gain)
            record(
                f"Table 25 {scenario_name}: {equation} new-service gain",
                delta <= 0.0016,
                f"computed={new_service_gain:.6f}, "
                f"published increment={expected_gain:.6f}, "
                f"difference={delta:.6f}",
            )

    for scenario_name, equation_values in CASE_STUDY_Z.items():
        g_value = sum(equation_values[f"Z'{index}"] for index in (1, 2, 3)) / 3
        o_value = sum(equation_values[f"Z'{index}"] for index in (4, 5, 6)) / 3
        c_value = sum(equation_values[f"Z'{index}"] for index in (7, 8, 9, 10)) / 4
        sfi = (g_value + o_value + c_value) / 3
        flex_score = sfi * 0.435
        calculated = {
            "G'": g_value,
            "O'": o_value,
            "C'": c_value,
            "SFI'": sfi,
            "FlexScore'": flex_score,
        }
        for label, value in calculated.items():
            expected = CASE_STUDY_INDICES[scenario_name][label]
            tolerance = 0.0016 if label in {"G'", "O'", "C'"} else 0.0006
            record(
                f"Table 25 {scenario_name}: {label}",
                abs(value - expected) <= tolerance,
                f"computed={value:.6f}, published={expected:.6f}",
            )

    return checks


def _validate_scenario(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("The input JSON root must be an object.")
    levels = data.get("levels")
    if not isinstance(levels, dict):
        raise ValueError("Input must contain a 'levels' object.")
    missing = sorted(set(all_service_ids()) - set(levels))
    if missing:
        raise ValueError("Missing functionality levels for: " + ", ".join(missing))
    for service in all_service_ids():
        value = levels[service]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"Level for {service} must be a non-negative integer.")
        if service in {"WA-1", "DCB-1", "DP-1", "RF-1", "P2P-1"} and value > 3:
            raise ValueError(f"New service {service} must be between level 0 and 3.")

    external = data.get("legacy_normalized")
    if not isinstance(external, dict):
        raise ValueError("Input must contain 'legacy_normalized' scores for F5 and F10.")
    for parameter in ("F5", "F10"):
        scores = external.get(parameter)
        if not isinstance(scores, dict):
            raise ValueError(f"Missing legacy_normalized.{parameter} object.")
        absent = sorted(set(legacy_external_services(parameter)) - set(scores))
        if absent:
            raise ValueError(
                f"Missing legacy_normalized.{parameter} scores for: "
                + ", ".join(absent)
            )
        for service in legacy_external_services(parameter):
            score = scores[service]
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise ValueError(
                    f"Normalized score for {parameter}/{service} must be numeric."
                )
            if not math.isfinite(score) or not 0 <= score <= 1:
                raise ValueError(
                    f"Normalized score for {parameter}/{service} must be in [0, 1]."
                )

    fixed_z = data.get("fixed_z", {})
    if not isinstance(fixed_z, dict):
        raise ValueError("'fixed_z' must be an object.")
    for key in ("Z6", "Z9"):
        value = fixed_z.get(key)
        if value is not None and (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0 <= value <= 1
        ):
            raise ValueError(f"{key} must be null or a number in [0, 1].")
    ofi = data.get("ofi")
    if ofi is not None and (
        isinstance(ofi, bool)
        or not isinstance(ofi, (int, float))
        or not math.isfinite(ofi)
        or not 0 <= ofi <= 1
    ):
        raise ValueError("'ofi' must be null or a fraction in [0, 1].")
    return data


def _format_matrix(result: AHPResult) -> str:
    spec = result.spec
    header = "| Service | " + " | ".join(spec.services) + " |"
    divider = "|" + "---|" * (len(spec.services) + 1)
    rows = [header, divider]
    for service, values in zip(spec.services, result.matrix):
        formatted = " | ".join(f"{value:.4f}" for value in values)
        rows.append(f"| {service} | {formatted} |")
    return "\n".join(rows)


def format_cross_check(checks: list[tuple[str, bool, str]]) -> str:
    passed = sum(1 for _, is_passed, _ in checks if is_passed)
    ahp_checks = [check for check in checks if ": " in check[0] and check[0].startswith("Z'")]
    normalization_checks = [
        check for check in checks if "normalization" in check[0]
    ]
    case_checks = [
        check
        for check in checks
        if check[0].startswith("Table 25")
    ]
    lines = [
        f"Methodology cross-check: {passed}/{len(checks)} checks passed.",
        "Reference: methodology Tables 7, 9, 11, 14, 16, 18, 20, 22, 23 and 25.",
        f"Coverage: {len(ahp_checks)} AHP checks, "
        f"{len(normalization_checks)} normalization checks, "
        f"{len(case_checks)} Building 5 case-study checks.",
        "",
        "| Equation | max weight difference | rounded weights | lambda_max (calc / Word) | CR (calc / Word) | eigenvector max delta (calc / Word) |",
        "|---|---:|---:|---:|---:|",
    ]
    for spec in EQUATIONS:
        result = build_ahp_result(spec)
        reference = AHP_REFERENCE[spec.equation]
        weight_delta = max(
            abs(actual - expected)
            for actual, expected in zip(result.weights, reference["weights"])
        )
        eigenvector_delta = max(
            abs(actual - exact)
            for actual, exact in zip(
                result.weights, principal_eigenvector(result.matrix)
            )
        )
        rounded_match = (
            balanced_rounded_weights(
                result.weights,
                reference_weights=reference["rounded_weights"],
            )
            == list(reference["rounded_weights"])
        )
        lines.append(
            f"| {spec.equation} | {weight_delta:.6f} | "
            f"{'match' if rounded_match else 'MISMATCH'} | "
            f"{result.lambda_max:.4f} / {reference['lambda_max']:.4f} | "
            f"{result.consistency_ratio:.4f} / {reference['cr']:.4f} | "
            f"{eigenvector_delta:.5f} / {reference['eigenvector_delta']:.5f} |"
        )
    lines.extend(["", "Table 25 new-service increment checks:"])
    for scenario_name in (
        "Scenario 1 (L=2)",
        "Scenario 2 (L=3)",
        "Mixed use (L=3)",
    ):
        scenario_checks = [
            check
            for check in checks
            if check[0].startswith(f"Table 25 {scenario_name}:")
            and "new-service gain" in check[0]
        ]
        differences = [
            float(detail.rsplit("difference=", 1)[1])
            for _, _, detail in scenario_checks
        ]
        max_difference = max(differences, default=0.0)
        lines.append(
            f"- {scenario_name}: {sum(ok for _, ok, _ in scenario_checks)}/"
            f"{len(scenario_checks)} equations pass; "
            f"maximum difference={max_difference:.6f} "
            "(tolerance 0.0016)."
        )
    failures = [check for check in checks if not check[1]]
    if failures:
        lines.extend(["", "Mismatches:"])
        lines.extend(f"- FAIL {label}: {detail}" for label, _, detail in failures)
    return "\n".join(lines)


def build_report(data: dict[str, Any]) -> str:
    levels: dict[str, int] = data["levels"]
    external: dict[str, dict[str, float]] = data["legacy_normalized"]
    fixed_z: dict[str, float | None] = data.get("fixed_z", {})
    results = [build_ahp_result(spec) for spec in EQUATIONS]
    equation_values: dict[str, float] = {}
    equation_factors: dict[str, list[tuple[str, float, str, float]]] = {}
    lines = [
        "# Extended SFI AHP calculation",
        "",
        "Weights are calculated by column-normalizing each pairwise matrix and "
        "averaging each normalized row, as specified in the methodology.",
        "Displayed weights are rounded to 3 decimals; calculations use full precision.",
        "",
        "## Cross-check against the methodology document",
        "",
        format_cross_check(methodology_cross_check()),
        "",
    ]

    for result in results:
        spec = result.spec
        terms: list[str] = []
        rounded_weights = balanced_rounded_weights(
            result.weights,
            reference_weights=AHP_REFERENCE[spec.equation]["rounded_weights"],
        )
        detail_rows = [
            "| Service | Level | Normalization | g(L) | Exact weight | Rounded weight | Contribution |",
            "|---|---:|---|---:|---:|---:|---:|",
        ]
        equation_factors[spec.parameter] = []
        for service, weight, rounded_weight in zip(
            spec.services, result.weights, rounded_weights
        ):
            value, normalization = normalized_value(
                spec.parameter, service, levels, external
            )
            contribution = weight * value
            equation_factors[spec.parameter].append(
                (service, weight, normalization, value)
            )
            terms.append(
                f"{weight:.6f}*{normalization}={contribution:.6f}"
            )
            detail_rows.append(
                f"| {service} | {levels[service]} | {normalization} | "
                f"{value:.6f} | {weight:.6f} | {rounded_weight:.3f} | "
                f"{contribution:.6f} |"
            )
        score = sum(
            weight * value
            for _, weight, _, value in equation_factors[spec.parameter]
        )
        equation_values[spec.equation] = score
        lines.extend(
            [
                f"## {spec.equation} — {spec.parameter}",
                "",
                f"`{spec.equation} = " + " + ".join(terms) + f" = {score:.6f}`",
                "",
                f"AHP matrix ({len(spec.services)} x {len(spec.services)}):",
                "",
                _format_matrix(result),
                "",
                f"Consistency: lambda_max={result.lambda_max:.6f}; "
                f"CI={result.consistency_index:.6f}; "
                f"RI={RI_VALUES[len(spec.services)]:.2f}; "
                f"CR={result.consistency_ratio:.6f} "
                f"({'accepted' if result.consistency_ratio < 0.10 else 'check required'}).",
                "",
                *detail_rows,
                "",
            ]
        )

    lines.extend(["## Unchanged equations", ""])
    for equation, key in (("Z'6", "Z6"), ("Z'9", "Z9")):
        value = fixed_z.get(key)
        if value is None:
            lines.append(f"`{equation} = {key} (unchanged; no numeric input provided)`")
        else:
            equation_values[equation] = float(value)
            lines.append(f"`{equation} = {key} = {value:.6f}`")
    lines.append("")

    g_value = sum(equation_values[name] for name in ("Z'1", "Z'2", "Z'3")) / 3
    lines.extend(
        [
            "## Dimensions and overall indices",
            "",
            f"`G' = (Z'1 + Z'2 + Z'3) / 3 = {g_value:.6f}`",
        ]
    )
    if "Z'6" in equation_values:
        o_value = sum(
            equation_values[name] for name in ("Z'4", "Z'5", "Z'6")
        ) / 3
        lines.append(
            f"`O' = (Z'4 + Z'5 + Z'6) / 3 = {o_value:.6f}`"
        )
    else:
        o_value = None
        lines.append("`O' = (Z'4 + Z'5 + Z'6) / 3` (provide fixed_z.Z6 to evaluate)")
    if "Z'9" in equation_values:
        c_value = sum(
            equation_values[name] for name in ("Z'7", "Z'8", "Z'9", "Z'10")
        ) / 4
        lines.append(
            f"`C' = (Z'7 + Z'8 + Z'9 + Z'10) / 4 = {c_value:.6f}`"
        )
    else:
        c_value = None
        lines.append(
            "`C' = (Z'7 + Z'8 + Z'9 + Z'10) / 4` (provide fixed_z.Z9 to evaluate)"
        )
    lines.append("")
    if o_value is not None and c_value is not None:
        sfi = (g_value + o_value + c_value) / 3
        lines.append(f"`SFI' = (G' + O' + C') / 3 = {sfi:.6f}`")
        ofi = data.get("ofi")
        if ofi is not None:
            lines.append(f"`FlexScore' = SFI' * OFI = {sfi:.6f} * {ofi:.6f} = {sfi * ofi:.6f}`")
        else:
            lines.append("`FlexScore' = SFI' * OFI` (provide 'ofi' as a fraction in [0, 1])")
    else:
        lines.append("`SFI' = (G' + O' + C') / 3` (requires both fixed_z.Z6 and fixed_z.Z9)")

    lines.extend(
        [
            "",
            "## Methodology notes",
            "",
            "- Z'6 and Z'9 are unchanged in the source document.",
            "- The source document refers to legacy g_5,s and g_10,s functions "
            "without restating their definitions. Their normalized [0, 1] values "
            "are therefore explicit inputs in `legacy_normalized`.",
            "- The OFI input is a fraction (for example, 43.5% is entered as 0.435).",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, help="write an editable JSON input template")
    parser.add_argument("--input", type=Path, help="scenario JSON file")
    parser.add_argument(
        "--cross-check",
        action="store_true",
        help="compare built-in calculations against the methodology document",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("sfi_extended_report.md"),
        help="report path (default: sfi_extended_report.md)",
    )
    args = parser.parse_args(argv)

    if args.cross_check:
        checks = methodology_cross_check()
        print(format_cross_check(checks))
        return 0 if all(is_passed for _, is_passed, _ in checks) else 1
    if args.template:
        args.template.write_text(
            json.dumps(make_template(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Input template written to: {args.template}")
        return 0
    if not args.input:
        parser.error("provide --input SCENARIO.json or --template TEMPLATE.json")

    try:
        data = _validate_scenario(
            json.loads(args.input.read_text(encoding="utf-8"))
        )
        report = build_report(data)
        args.output.write_text(report, encoding="utf-8")
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(f"Detailed report written to: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
