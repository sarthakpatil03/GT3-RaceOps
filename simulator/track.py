"""Simplified GT3 circuit model with straights, corners, and braking zones."""

from dataclasses import dataclass
from enum import Enum
from typing import List


class SegmentType(str, Enum):
    """Circuit track segment types."""

    STRAIGHT = "STRAIGHT"
    BRAKING_ZONE = "BRAKING_ZONE"
    SLOW_CORNER = "SLOW_CORNER"
    MEDIUM_CORNER = "MEDIUM_CORNER"
    FAST_CORNER = "FAST_CORNER"


@dataclass(frozen=True)
class TrackSegment:
    """Single track sector/segment with physical speed and load characteristics."""

    name: str
    segment_type: SegmentType
    length_m: float
    target_speed_kmh: float
    lateral_load: float  # 0.0 (straight) to 1.0 (high-speed cornering)
    braking_intensity: float  # 0.0 to 1.0


class GT3CircuitModel:
    """Simplified Spa-inspired GT3 endurance circuit (~7,000 m)."""

    def __init__(self, name: str = "Circuit de Spa-Francorchamps") -> None:
        self.name = name
        self.segments: List[TrackSegment] = [
            TrackSegment("Start/Finish Straight", SegmentType.STRAIGHT, 550.0, 252.0, 0.05, 0.0),
            TrackSegment("La Source Braking", SegmentType.BRAKING_ZONE, 180.0, 82.0, 0.15, 0.95),
            TrackSegment("La Source Hairpin", SegmentType.SLOW_CORNER, 220.0, 74.0, 0.55, 0.15),
            TrackSegment("Eau Rouge Approach", SegmentType.STRAIGHT, 620.0, 265.0, 0.10, 0.0),
            TrackSegment("Eau Rouge / Raidillon", SegmentType.FAST_CORNER, 450.0, 222.0, 0.95, 0.0),
            TrackSegment("Kemmel Straight", SegmentType.STRAIGHT, 1150.0, 282.0, 0.05, 0.0),
            TrackSegment("Les Combes Braking", SegmentType.BRAKING_ZONE, 200.0, 118.0, 0.15, 0.90),
            TrackSegment("Les Combes Chicane", SegmentType.MEDIUM_CORNER, 360.0, 132.0, 0.72, 0.10),
            TrackSegment("Bruxelles Hairpin", SegmentType.SLOW_CORNER, 320.0, 92.0, 0.65, 0.25),
            TrackSegment("Pouhon Fast Left", SegmentType.FAST_CORNER, 580.0, 208.0, 0.92, 0.0),
            TrackSegment("Fagnes Complex", SegmentType.MEDIUM_CORNER, 480.0, 146.0, 0.75, 0.15),
            TrackSegment("Stavelot Exit", SegmentType.MEDIUM_CORNER, 420.0, 158.0, 0.68, 0.05),
            TrackSegment("Blanchimont Straight", SegmentType.STRAIGHT, 720.0, 276.0, 0.08, 0.0),
            TrackSegment("Blanchimont Fast Sweeper", SegmentType.FAST_CORNER, 360.0, 232.0, 0.88, 0.0),
            TrackSegment("Bus Stop Braking", SegmentType.BRAKING_ZONE, 190.0, 78.0, 0.10, 1.0),
            TrackSegment("Bus Stop Chicane", SegmentType.SLOW_CORNER, 200.0, 76.0, 0.60, 0.20),
        ]
        self.total_length_m: float = sum(seg.length_m for seg in self.segments)

    def get_segment_at_distance(self, distance_m: float) -> TrackSegment:
        """Return the active track segment at the given lap distance in metres."""
        wrapped = distance_m % self.total_length_m
        cumulative = 0.0
        for segment in self.segments:
            cumulative += segment.length_m
            if wrapped < cumulative:
                return segment
        return self.segments[-1]
