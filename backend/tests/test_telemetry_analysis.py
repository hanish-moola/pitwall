"""Unit tests for backend.telemetry (canonical model + derived analysis)."""

from backend.telemetry.canonical import CanonicalTelemetrySample
from backend.telemetry.lap_summary import compute_lap_summary
from backend.telemetry.trace_builder import build_lap_trace
from backend.telemetry.delta import compute_lap_delta
from backend.telemetry.braking import detect_braking_zones


def make_sample(**overrides) -> CanonicalTelemetrySample:
    """Factory with sane defaults for every required field, so tests only
    need to specify the fields they actually care about."""
    defaults = dict(
        lap_id="lap-1",
        sample_seq=0,
        session_time_s=0.0,
        frame_identifier=0,
        overall_frame_identifier=0,
        lap_distance_m=0.0,
        speed_kph=200,
        throttle=1.0,
        brake=0.0,
        steering=0.0,
        clutch=0.0,
        gear=5,
        rpm=10000,
        drs=0,
        world_x=0.0,
        world_y=0.0,
        world_z=0.0,
        velocity_x=0.0,
        velocity_y=0.0,
        velocity_z=0.0,
        g_lateral=0.0,
        g_longitudinal=0.0,
        g_vertical=0.0,
        yaw=0.0,
        pitch=0.0,
        roll=0.0,
        brake_temperature_fl=400.0,
        brake_temperature_fr=400.0,
        brake_temperature_rl=380.0,
        brake_temperature_rr=380.0,
        tyre_surface_temperature_fl=90.0,
        tyre_surface_temperature_fr=90.0,
        tyre_surface_temperature_rl=95.0,
        tyre_surface_temperature_rr=95.0,
        tyre_inner_temperature_fl=95.0,
        tyre_inner_temperature_fr=95.0,
        tyre_inner_temperature_rl=100.0,
        tyre_inner_temperature_rr=100.0,
        tyre_pressure_fl=23.0,
        tyre_pressure_fr=23.0,
        tyre_pressure_rl=22.0,
        tyre_pressure_rr=22.0,
        ers_energy_j=1_000_000.0,
        fuel_kg=50.0,
    )
    defaults.update(overrides)
    return CanonicalTelemetrySample(**defaults)


class TestLapSummary:
    def test_empty_samples(self):
        summary = compute_lap_summary([])
        assert summary["telemetry_sample_count"] == 0
        assert summary["max_speed_kph"] is None

    def test_percentages_and_aggregates(self):
        samples = [
            make_sample(sample_seq=0, speed_kph=100, rpm=9000, throttle=1.0, brake=0.0, drs=1, g_lateral=1.0, g_longitudinal=-2.0),
            make_sample(sample_seq=1, speed_kph=200, rpm=11000, throttle=1.0, brake=0.0, drs=1, g_lateral=-3.0, g_longitudinal=1.0),
            make_sample(sample_seq=2, speed_kph=50, rpm=5000, throttle=0.0, brake=1.0, drs=0),
            make_sample(sample_seq=3, speed_kph=0, rpm=1000, throttle=0.0, brake=0.0, drs=0),
        ]
        summary = compute_lap_summary(samples)

        assert summary["telemetry_sample_count"] == 4
        assert summary["max_speed_kph"] == 200
        assert summary["average_speed_kph"] == (100 + 200 + 50 + 0) / 4
        assert summary["max_rpm"] == 11000
        # full throttle: samples 0,1 (throttle >= 0.98) -> 2/4
        assert summary["full_throttle_pct"] == 0.5
        # braking: sample 2 (brake >= 0.05) -> 1/4
        assert summary["braking_pct"] == 0.25
        # coasting: sample 3 (throttle<0.05 and brake<0.05) -> 1/4
        assert summary["coasting_pct"] == 0.25
        # drs active: samples 0,1 -> 2/4
        assert summary["drs_active_pct"] == 0.5
        assert summary["max_lateral_g"] == 3.0
        assert summary["max_longitudinal_g"] == 2.0


class TestTraceBuilder:
    def test_linear_interpolation_of_continuous_fields(self):
        samples = [
            make_sample(sample_seq=0, lap_distance_m=0.0, session_time_s=0.0, speed_kph=100, throttle=0.0, gear=3, drs=0),
            make_sample(sample_seq=1, lap_distance_m=10.0, session_time_s=1.0, speed_kph=200, throttle=1.0, gear=4, drs=1),
        ]
        trace = build_lap_trace(samples, resolution_m=5.0)

        by_distance = {row["distance_m"]: row for row in trace}

        assert by_distance[0]["speed_kph"] == 100
        # midpoint (distance=5) should be linearly interpolated: halfway
        # between speed 100 and 200, and between t=0 and t=1s (500ms)
        assert by_distance[5]["speed_kph"] == 150
        assert by_distance[5]["throttle"] == 0.5
        assert by_distance[5]["elapsed_time_ms"] == 500
        assert by_distance[10]["speed_kph"] == 200

    def test_discrete_fields_use_last_known_state_not_interpolation(self):
        samples = [
            make_sample(sample_seq=0, lap_distance_m=0.0, session_time_s=0.0, gear=3, drs=0),
            make_sample(sample_seq=1, lap_distance_m=10.0, session_time_s=1.0, gear=6, drs=1),
        ]
        trace = build_lap_trace(samples, resolution_m=5.0)
        by_distance = {row["distance_m"]: row for row in trace}

        # At the midpoint, gear/drs must reflect the last-known state
        # (the preceding sample, gear=3/drs=0) rather than an
        # interpolated/averaged value like 4.5 or 0.5.
        assert by_distance[5]["gear"] == 3
        assert by_distance[5]["drs"] is False
        assert by_distance[10]["gear"] == 6
        assert by_distance[10]["drs"] is True

    def test_empty_samples_returns_empty_trace(self):
        assert build_lap_trace([]) == []


class TestDelta:
    def test_faster_comparison_lap_is_negative_everywhere(self):
        reference_trace = [
            {"distance_m": 0, "elapsed_time_ms": 0, "speed_kph": 100},
            {"distance_m": 5, "elapsed_time_ms": 500, "speed_kph": 150},
            {"distance_m": 10, "elapsed_time_ms": 1000, "speed_kph": 200},
        ]
        # comparison lap reaches every distance point faster (less elapsed time)
        comparison_trace = [
            {"distance_m": 0, "elapsed_time_ms": 0, "speed_kph": 110},
            {"distance_m": 5, "elapsed_time_ms": 400, "speed_kph": 160},
            {"distance_m": 10, "elapsed_time_ms": 900, "speed_kph": 210},
        ]

        deltas = compute_lap_delta(reference_trace, comparison_trace)

        assert len(deltas) == 3
        assert all(d["delta_ms"] <= 0 for d in deltas)
        assert deltas[1]["delta_ms"] == -100
        assert deltas[1]["reference_speed_kph"] == 150
        assert deltas[1]["comparison_speed_kph"] == 160

    def test_slower_comparison_lap_is_positive(self):
        reference_trace = [{"distance_m": 0, "elapsed_time_ms": 0, "speed_kph": 100}]
        comparison_trace = [{"distance_m": 0, "elapsed_time_ms": 200, "speed_kph": 90}]

        deltas = compute_lap_delta(reference_trace, comparison_trace)
        assert deltas[0]["delta_ms"] == 200

    def test_only_matching_distance_bins_are_included(self):
        reference_trace = [{"distance_m": 0, "elapsed_time_ms": 0, "speed_kph": 100}]
        comparison_trace = [{"distance_m": 5, "elapsed_time_ms": 100, "speed_kph": 100}]

        assert compute_lap_delta(reference_trace, comparison_trace) == []


class TestBrakingZones:
    def test_single_frame_blip_is_ignored(self):
        samples = [
            make_sample(sample_seq=i, lap_distance_m=float(i * 10), session_time_s=float(i), brake=0.0)
            for i in range(5)
        ]
        # inject a single-frame noise blip in the middle
        samples[2] = make_sample(sample_seq=2, lap_distance_m=20.0, session_time_s=2.0, brake=0.5)

        zones = detect_braking_zones(samples, threshold=0.05, min_sustained_samples=3)
        assert zones == []

    def test_sustained_zone_is_detected(self):
        samples = [
            make_sample(sample_seq=0, lap_distance_m=0.0, session_time_s=0.0, brake=0.0),
            make_sample(sample_seq=1, lap_distance_m=100.0, session_time_s=1.0, brake=0.8),
            make_sample(sample_seq=2, lap_distance_m=90.0, session_time_s=2.0, brake=0.9),
            make_sample(sample_seq=3, lap_distance_m=80.0, session_time_s=3.0, brake=0.7),
            make_sample(sample_seq=4, lap_distance_m=70.0, session_time_s=4.0, brake=0.0),
        ]

        zones = detect_braking_zones(samples, threshold=0.05, min_sustained_samples=3)

        assert len(zones) == 1
        zone = zones[0]
        assert zone["start_distance_m"] == 100.0
        assert zone["end_distance_m"] == 80.0
        assert zone["start_session_time_s"] == 1.0
        assert zone["end_session_time_s"] == 3.0

    def test_zone_at_end_of_samples_is_flushed(self):
        samples = [
            make_sample(sample_seq=0, session_time_s=0.0, brake=0.0),
            make_sample(sample_seq=1, session_time_s=1.0, brake=0.9),
            make_sample(sample_seq=2, session_time_s=2.0, brake=0.9),
            make_sample(sample_seq=3, session_time_s=3.0, brake=0.9),
        ]
        zones = detect_braking_zones(samples, threshold=0.05, min_sustained_samples=3)
        assert len(zones) == 1
