"""Centrally-defined, configurable thresholds for derived telemetry metrics.

plan.md section 21 -- keep these constants here and import them everywhere
they're needed instead of hardcoding values across the codebase.
"""

FULL_THROTTLE_THRESHOLD = 0.98
MEANINGFUL_THROTTLE_THRESHOLD = 0.10
COASTING_THROTTLE_THRESHOLD = 0.05
COASTING_BRAKE_THRESHOLD = 0.05
BRAKING_THRESHOLD = 0.05

# plan.md section 20 -- braking-point derivation
BRAKING_ZONE_MIN_SUSTAINED_SAMPLES = 3
