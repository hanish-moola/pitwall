"""Lap delta calculation (plan.md section 17).

Compares two laps' distance-normalized traces (see trace_builder.py) at
matching distance bins.

Sign convention (must stay consistent everywhere the backend exposes a
delta):
    negative delta_ms = comparison lap ahead/faster
    positive delta_ms = comparison lap behind/slower
"""


def compute_lap_delta(reference_trace: list[dict], comparison_trace: list[dict]) -> list[dict]:
    """Compute delta_ms(distance) = comparison_elapsed_ms - reference_elapsed_ms.

    Both traces are lists of trace-row dicts (as produced by
    `build_lap_trace`) sharing the same distance grid. Only distance
    bins present in both traces are included (inner join on
    `distance_m`).
    """
    comparison_by_distance = {row["distance_m"]: row for row in comparison_trace}

    deltas: list[dict] = []
    for ref_row in reference_trace:
        distance_m = ref_row["distance_m"]
        comp_row = comparison_by_distance.get(distance_m)
        if comp_row is None:
            continue

        deltas.append(
            {
                "distance_m": distance_m,
                "delta_ms": comp_row["elapsed_time_ms"] - ref_row["elapsed_time_ms"],
                "reference_speed_kph": ref_row["speed_kph"],
                "comparison_speed_kph": comp_row["speed_kph"],
            }
        )

    return deltas
