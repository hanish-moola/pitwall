"""In-memory buffer for the lap currently being driven (plan.md section 28)."""

import uuid
from dataclasses import dataclass, field
from typing import List

from backend.telemetry.canonical import CanonicalTelemetrySample


@dataclass
class ActiveLap:
    lap_id: uuid.UUID
    session_id: uuid.UUID
    lap_number: int
    lap_attempt: int

    started_session_time_s: float = 0.0

    samples: List[CanonicalTelemetrySample] = field(default_factory=list)
    next_sample_seq: int = 0

    def append(self, sample: CanonicalTelemetrySample):
        self.samples.append(sample)
        self.next_sample_seq += 1
