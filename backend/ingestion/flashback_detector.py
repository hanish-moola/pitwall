"""Flashback (timeline rewind) detection (plan.md section 10).

frame_identifier may rewind after a flashback; overall_frame_identifier
should keep increasing monotonically. A flashback is suspected when the
former goes backwards while the latter keeps moving forward.
"""

from typing import Optional


class FlashbackDetector:
    def __init__(self):
        self._last_frame: Optional[int] = None
        self._last_overall_frame: Optional[int] = None

    def check(self, frame_identifier: int, overall_frame_identifier: int) -> bool:
        """Return True if this observation looks like a flashback rewind."""
        is_flashback = False
        if self._last_frame is not None and self._last_overall_frame is not None:
            if (
                frame_identifier < self._last_frame
                and overall_frame_identifier > self._last_overall_frame
            ):
                is_flashback = True

        self._last_frame = frame_identifier
        self._last_overall_frame = overall_frame_identifier
        return is_flashback

    def reset(self):
        self._last_frame = None
        self._last_overall_frame = None
