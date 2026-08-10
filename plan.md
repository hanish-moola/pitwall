# F1 2026 Telemetry Platform — Data Model and Storage Design Specification

## Goal

Implement the persistence layer for an F1 2026 telemetry web application.

The data model must support two very different access patterns:

1. **Fast application queries**

   * Recent sessions
   * Session summaries
   * Lap lists
   * Best lap
   * Sector times
   * Setup used
   * Tyre compound
   * Weather
   * Stints
   * Corner summaries
   * Lap comparison metadata

2. **High-volume telemetry analysis**

   * Speed traces
   * Throttle traces
   * Brake traces
   * Steering traces
   * Gear traces
   * RPM
   * G-forces
   * Wheel slip
   * Tyre temperatures
   * Brake temperatures
   * Suspension data
   * ERS state
   * Fuel
   * Position on track
   * Comparison of two laps at the same physical location

Do not treat these as the same storage problem.

The architecture must separate:

* relational metadata and aggregates
* high-frequency telemetry
* optionally retained raw UDP packets

---

# 1. Core design principles

Implement the data model according to these rules.

## Rule 1: Do not mirror the UDP packet schema directly

The F1 game sends different packet types independently.

Examples include:

* Motion
* Session
* Lap Data
* Event
* Participants
* Car Setups
* Car Telemetry
* Car Status
* Final Classification
* Lobby Info
* Car Damage
* Session History
* Tyre Sets
* Motion Ex

Do not create one database table per UDP packet and make that the primary application model.

UDP packets are the **source format**, not the analytical data model.

Instead, normalize the incoming stream into business/analysis entities:

```text
Session
  ├── Stints
  ├── Laps
  │    ├── Telemetry
  │    ├── Corner Metrics
  │    └── Lap Trace
  ├── Setup Revisions
  ├── Condition Intervals
  └── Events
```

---

# 2. Entity hierarchy

Use this hierarchy:

```text
Session
│
├── Session Conditions
├── Setup Revisions
├── Session Events
│
├── Stint
│    │
│    └── Lap
│         │
│         ├── Lap Summary
│         ├── Raw/High-Frequency Telemetry
│         ├── Distance-Normalized Trace
│         └── Corner Metrics
│
└── Session Summary
```

Conceptual grain:

```text
Session
= one game session

Stint
= continuous run on one tyre set / compound between pit stops or tyre changes

Lap
= one completed or attempted lap

Telemetry Sample
= one canonical observation of player-car state at one point in time

Lap Trace Point
= one distance-normalized telemetry point used for frontend comparison

Corner Metric
= one derived summary for one corner on one lap

Condition Interval
= one period during which environmental/session conditions are constant

Setup Revision
= one version of the player's car setup effective during a time range

Session Event
= one sparse event occurring at a particular time
```

---

# 3. ID strategy

Use internal IDs independent of EA's source identifiers.

Preferred IDs:

```text
session_id        UUIDv7
stint_id          UUIDv7
lap_id            UUIDv7
event_id          UUIDv7
setup_revision_id UUIDv7
```

If UUIDv7 is inconvenient in the chosen stack, standard UUIDs are acceptable.

Do NOT create a UUID for every 60 Hz telemetry sample.

Telemetry samples should use a composite key:

```text
(lap_id, sample_seq)
```

where:

```text
sample_seq = 0, 1, 2, 3, ...
```

in capture order for that lap.

Also preserve the source identifiers provided by the game:

```text
game_session_uid
frame_identifier
overall_frame_identifier
session_time_s
```

These are source-system fields and should not replace internal IDs.

---

# 4. Session table

Create:

```sql
sessions
```

Grain:

> One row per game session.

A session may represent:

* Time Trial
* Practice
* Qualifying
* Sprint
* Race
* Grand Prix
* Career session
* Other supported game modes

Do not make separate tables for Race, Time Trial, Qualifying, etc.

Store their type as attributes.

Recommended schema:

```sql
CREATE TABLE sessions (
    session_id UUID PRIMARY KEY,

    game_session_uid BIGINT NOT NULL,

    game_year SMALLINT,
    packet_format SMALLINT,
    packet_version SMALLINT,

    game_mode SMALLINT,
    session_type SMALLINT,
    formula_type SMALLINT,

    track_id SMALLINT,
    track_name TEXT,
    track_length_m INTEGER,

    started_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,

    total_laps SMALLINT,
    laps_completed SMALLINT,

    start_position SMALLINT,
    finish_position SMALLINT,

    team_id SMALLINT,
    car_number SMALLINT,

    ai_difficulty SMALLINT,

    weather_start SMALLINT,
    track_temperature_start_c SMALLINT,
    air_temperature_start_c SMALLINT,

    best_lap_id UUID,
    best_lap_time_ms INTEGER,

    num_pit_stops SMALLINT DEFAULT 0,
    num_safety_cars SMALLINT DEFAULT 0,
    num_virtual_safety_cars SMALLINT DEFAULT 0,
    num_red_flags SMALLINT DEFAULT 0,

    is_completed BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Add a uniqueness constraint if appropriate:

```sql
UNIQUE(game_session_uid)
```

but only after validating that the game's session UID is reliably unique across the scenarios being captured.

Indexes:

```sql
CREATE INDEX idx_sessions_started_at
ON sessions(started_at DESC);

CREATE INDEX idx_sessions_track
ON sessions(track_id, started_at DESC);

CREATE INDEX idx_sessions_mode
ON sessions(game_mode, session_type);

CREATE INDEX idx_sessions_best_lap
ON sessions(best_lap_time_ms);
```

Primary application access pattern:

```sql
SELECT ...
FROM sessions
ORDER BY started_at DESC
LIMIT 20;
```

This query must never require scanning raw telemetry.

---

# 5. Stints table

Create:

```sql
stints
```

Grain:

> One continuous tyre run during a session.

A stint should generally begin when:

* session begins
* the player exits the pits on a new tyre set
* tyre compound/set changes

A stint generally ends when:

* player pits
* tyre set changes
* session ends

Schema:

```sql
CREATE TABLE stints (
    stint_id UUID PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id),

    stint_number SMALLINT NOT NULL,

    start_lap_number SMALLINT,
    end_lap_number SMALLINT,

    start_session_time_s REAL,
    end_session_time_s REAL,

    actual_tyre_compound SMALLINT,
    visual_tyre_compound SMALLINT,
    tyre_set_id SMALLINT,

    starting_tyre_age_laps SMALLINT,
    ending_tyre_age_laps SMALLINT,

    starting_fuel_kg REAL,
    ending_fuel_kg REAL,

    lap_count SMALLINT,

    best_lap_time_ms INTEGER,
    average_lap_time_ms INTEGER,
    median_lap_time_ms INTEGER,

    setup_revision_id UUID,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Indexes:

```sql
CREATE INDEX idx_stints_session
ON stints(session_id, stint_number);
```

Do not duplicate all stint metadata onto every telemetry sample.

---

# 6. Laps table

Create:

```sql
laps
```

This is one of the most important application tables.

Grain:

> One row per lap attempt.

A lap row should exist even if the lap is invalid.

Schema:

```sql
CREATE TABLE laps (
    lap_id UUID PRIMARY KEY,

    session_id UUID NOT NULL REFERENCES sessions(session_id),
    stint_id UUID REFERENCES stints(stint_id),

    lap_number SMALLINT NOT NULL,

    lap_attempt SMALLINT NOT NULL DEFAULT 1,

    started_session_time_s REAL,
    ended_session_time_s REAL,

    lap_time_ms INTEGER,

    sector_1_time_ms INTEGER,
    sector_2_time_ms INTEGER,
    sector_3_time_ms INTEGER,

    is_valid BOOLEAN NOT NULL DEFAULT TRUE,
    invalid_reason SMALLINT,

    position_start SMALLINT,
    position_end SMALLINT,

    actual_tyre_compound SMALLINT,
    visual_tyre_compound SMALLINT,
    tyre_age_laps SMALLINT,

    fuel_start_kg REAL,
    fuel_end_kg REAL,
    fuel_used_kg REAL,

    weather_mode SMALLINT,

    track_temperature_min_c REAL,
    track_temperature_max_c REAL,
    track_temperature_avg_c REAL,

    air_temperature_min_c REAL,
    air_temperature_max_c REAL,
    air_temperature_avg_c REAL,

    max_speed_kph SMALLINT,
    average_speed_kph REAL,

    max_rpm SMALLINT,
    average_rpm REAL,

    full_throttle_pct REAL,
    braking_pct REAL,
    coasting_pct REAL,

    drs_active_pct REAL,

    ers_start_j REAL,
    ers_end_j REAL,
    ers_used_j REAL,

    max_lateral_g REAL,
    max_longitudinal_g REAL,

    avg_tyre_surface_temp_fl REAL,
    avg_tyre_surface_temp_fr REAL,
    avg_tyre_surface_temp_rl REAL,
    avg_tyre_surface_temp_rr REAL,

    avg_tyre_inner_temp_fl REAL,
    avg_tyre_inner_temp_fr REAL,
    avg_tyre_inner_temp_rl REAL,
    avg_tyre_inner_temp_rr REAL,

    telemetry_sample_count INTEGER,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE(session_id, lap_number, lap_attempt)
);
```

The `lap_attempt` column exists because flashbacks or resets may cause the same nominal lap number to be attempted more than once.

Example:

```text
lap_number = 7
lap_attempt = 1

flashback

lap_number = 7
lap_attempt = 2
```

Do not overwrite attempt 1.

Indexes:

```sql
CREATE INDEX idx_laps_session
ON laps(session_id, lap_number, lap_attempt);

CREATE INDEX idx_laps_stint
ON laps(stint_id, lap_number);

CREATE INDEX idx_laps_valid
ON laps(session_id, is_valid);

CREATE INDEX idx_laps_time
ON laps(session_id, lap_time_ms)
WHERE is_valid = TRUE;
```

This table should power:

* lap lists
* best lap cards
* session graphs
* sector comparisons
* stint pace
* basic lap metadata

Do not calculate these values dynamically from millions of telemetry rows every time the UI loads.

---

# 7. Setup revisions

Create:

```sql
setup_revisions
```

Grain:

> One setup configuration effective from a specific point in a session.

Do not attach the full setup object to every telemetry row.

Schema:

```sql
CREATE TABLE setup_revisions (
    setup_revision_id UUID PRIMARY KEY,

    session_id UUID NOT NULL REFERENCES sessions(session_id),

    revision_number SMALLINT NOT NULL,

    effective_from_session_time_s REAL NOT NULL,

    front_wing SMALLINT,
    rear_wing SMALLINT,

    on_throttle_diff SMALLINT,
    off_throttle_diff SMALLINT,

    engine_braking SMALLINT,

    front_camber REAL,
    rear_camber REAL,

    front_toe REAL,
    rear_toe REAL,

    front_suspension SMALLINT,
    rear_suspension SMALLINT,

    front_anti_roll_bar SMALLINT,
    rear_anti_roll_bar SMALLINT,

    front_ride_height SMALLINT,
    rear_ride_height SMALLINT,

    brake_pressure SMALLINT,
    brake_bias SMALLINT,

    tyre_pressure_fl REAL,
    tyre_pressure_fr REAL,
    tyre_pressure_rl REAL,
    tyre_pressure_rr REAL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE(session_id, revision_number)
);
```

If a setup is unchanged throughout the session:

```text
revision_number = 1
```

and all laps reference that setup.

If the player changes setup:

```text
Revision 1 -> laps 1-4
Revision 2 -> laps 5-10
```

Do not duplicate these values across telemetry.

---

# 8. Condition intervals

Create:

```sql
condition_intervals
```

Grain:

> One period during which a set of conditions is effective.

Examples:

```text
00:00–03:15
Clear
Track 34 C
Air 26 C

03:15–07:40
Light rain
Track 31 C
Air 25 C
```

Schema:

```sql
CREATE TABLE condition_intervals (
    condition_interval_id BIGSERIAL PRIMARY KEY,

    session_id UUID NOT NULL REFERENCES sessions(session_id),

    effective_from_session_time_s REAL NOT NULL,
    effective_to_session_time_s REAL,

    weather SMALLINT,

    rain_percentage SMALLINT,

    track_temperature_c SMALLINT,
    air_temperature_c SMALLINT,

    safety_car_status SMALLINT,

    track_status SMALLINT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Only create a new interval when relevant state changes.

Do not write:

```text
weather = clear
track_temperature = 34
```

60 times per second if nothing changed.

Indexes:

```sql
CREATE INDEX idx_conditions_session_time
ON condition_intervals(session_id, effective_from_session_time_s);
```

Lap-level weather summaries should be computed when the lap finishes and stored in `laps`.

---

# 9. Session events

Create:

```sql
session_events
```

Grain:

> One discrete event.

Schema:

```sql
CREATE TABLE session_events (
    event_id UUID PRIMARY KEY,

    session_id UUID NOT NULL REFERENCES sessions(session_id),
    lap_id UUID REFERENCES laps(lap_id),

    session_time_s REAL NOT NULL,

    frame_identifier INTEGER,
    overall_frame_identifier INTEGER,

    event_type TEXT NOT NULL,

    vehicle_index SMALLINT,
    other_vehicle_index SMALLINT,

    payload JSONB,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Examples:

```text
OVERTAKE
COLLISION
FASTEST_LAP
PENALTY
FLASHBACK
SAFETY_CAR
VIRTUAL_SAFETY_CAR
RED_FLAG
PIT_ENTRY
PIT_EXIT
SESSION_STARTED
SESSION_ENDED
DRS_ENABLED
DRS_DISABLED
```

Use structured columns for common event metadata.

Use `payload JSONB` only for event-specific fields that vary by event type.

Do not store the entire telemetry state in `payload`.

Indexes:

```sql
CREATE INDEX idx_events_session_time
ON session_events(session_id, session_time_s);

CREATE INDEX idx_events_type
ON session_events(session_id, event_type);
```

---

# 10. Flashback handling

This must be designed explicitly.

The game exposes:

```text
frame_identifier
overall_frame_identifier
```

The former may rewind after a flashback.

The latter should continue forward.

Preserve both.

The telemetry collector must detect timeline rewinds.

Possible logic:

```text
if current.frame_identifier < previous.frame_identifier
AND current.overall_frame_identifier > previous.overall_frame_identifier:

    detect possible flashback
```

Also use explicit flashback events when available.

When a flashback occurs:

* do not delete previously captured telemetry
* do not overwrite the previous lap attempt
* close or mark the previous attempt appropriately
* create a new `lap_attempt`
* preserve both timelines

Example:

```text
Lap 7 Attempt 1
    sample 0...
    sample 3221
    FLASHBACK

Lap 7 Attempt 2
    sample 0...
```

The UI can hide superseded attempts by default while retaining them for analysis.

---

# 11. High-frequency telemetry

Create a canonical player telemetry model.

Do not persist the complete 22-car state into the main analytical telemetry table unless explicitly required.

The main telemetry grain is:

> One player-car observation at one sample within one lap.

Logical schema:

```sql
telemetry_samples
-----------------
lap_id
sample_seq

session_time_s
frame_identifier
overall_frame_identifier

lap_distance_m

speed_kph
throttle
brake
steering
clutch

gear
rpm
drs

world_x
world_y
world_z

velocity_x
velocity_y
velocity_z

g_lateral
g_longitudinal
g_vertical

yaw
pitch
roll

wheel_speed_fl
wheel_speed_fr
wheel_speed_rl
wheel_speed_rr

wheel_slip_fl
wheel_slip_fr
wheel_slip_rl
wheel_slip_rr

suspension_position_fl
suspension_position_fr
suspension_position_rl
suspension_position_rr

suspension_velocity_fl
suspension_velocity_fr
suspension_velocity_rl
suspension_velocity_rr

brake_temperature_fl
brake_temperature_fr
brake_temperature_rl
brake_temperature_rr

tyre_surface_temperature_fl
tyre_surface_temperature_fr
tyre_surface_temperature_rl
tyre_surface_temperature_rr

tyre_inner_temperature_fl
tyre_inner_temperature_fr
tyre_inner_temperature_rl
tyre_inner_temperature_rr

tyre_pressure_fl
tyre_pressure_fr
tyre_pressure_rl
tyre_pressure_rr

ers_energy_j
ers_mode

fuel_kg
```

Avoid nullable columns only when the data is genuinely guaranteed to exist.

If some packet source arrives less frequently than 60 Hz, retain the last known state in the collector and construct a canonical sample.

Document which values are:

* directly observed at that frame
* carried forward from the last packet
* derived

If helpful, include source freshness markers.

Example:

```text
telemetry_packet_age_ms
motion_packet_age_ms
status_packet_age_ms
```

but do not add them unless they are operationally useful.

---

# 12. Physical storage of telemetry

Do not default to storing all 60 Hz telemetry as individual PostgreSQL rows.

Use two storage layers.

## PostgreSQL

Store:

```text
sessions
stints
laps
setup_revisions
condition_intervals
session_events
lap_trace
corner_metrics
```

## Parquet/object storage

Store raw canonical 60 Hz player telemetry.

Recommended hierarchy:

```text
telemetry/
  session_id=<UUID>/
    lap_id=<UUID>/
      telemetry.parquet
```

Or:

```text
telemetry/
  track_id=<track>/
    session_id=<UUID>/
      lap_number=001/
        telemetry.parquet
```

Do not over-partition by every small dimension.

The common retrieval unit is one lap.

Therefore:

> one telemetry object/file per lap

is an excellent initial design.

Typical lap:

```text
~4,500–6,000 rows
```

That is a good Parquet file boundary for this project.

---

# 13. Parquet schema rules

Use efficient primitive types.

Examples:

```text
sample_seq               int32
frame_identifier         int32
overall_frame_identifier int32

session_time_s           float32
lap_distance_m           float32

speed_kph                int16
rpm                      int16

gear                     int8

throttle                 float32
brake                    float32
steering                 float32

world_x                  float32
world_y                  float32
world_z                  float32
```

Avoid 64-bit values unless the value actually requires them.

Use compression:

```text
ZSTD
```

Preferred default.

Alternative:

```text
Snappy
```

if latency or library compatibility makes it easier.

Store columns in logical groups but retain one flat Parquet schema initially.

Do not serialize telemetry rows as JSON.

Do not store arrays/blobs containing all telemetry for a lap inside PostgreSQL.

---

# 14. Telemetry metadata table

Create a small relational pointer table:

```sql
lap_telemetry_assets
```

Schema:

```sql
CREATE TABLE lap_telemetry_assets (
    lap_id UUID PRIMARY KEY REFERENCES laps(lap_id),

    storage_uri TEXT NOT NULL,

    sample_count INTEGER NOT NULL,

    frequency_hz REAL,

    min_session_time_s REAL,
    max_session_time_s REAL,

    min_lap_distance_m REAL,
    max_lap_distance_m REAL,

    parquet_size_bytes BIGINT,

    schema_version SMALLINT NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

The API should not need to guess where telemetry is stored.

---

# 15. Distance must be a first-class telemetry coordinate

This is one of the most important requirements.

Do not treat timestamp as the primary coordinate for comparing laps.

Two laps with different lap times are at different physical locations at the same elapsed timestamp.

Comparison should be based on:

```text
lap_distance_m
```

Example:

```text
Lap A at 1420 m
vs
Lap B at 1420 m
```

not:

```text
Lap A at 31.7 seconds
vs
Lap B at 31.7 seconds
```

Every canonical telemetry row should therefore preserve:

```text
lap_distance_m
```

This field will power:

* speed overlays
* braking comparisons
* throttle comparisons
* corner analysis
* delta calculations
* racing-line comparisons

---

# 16. Downsampled lap trace

Do not send raw 60 Hz telemetry to the frontend for ordinary lap charts.

Create:

```sql
lap_trace
```

Grain:

> One derived telemetry sample per fixed track-distance bin.

Recommended initial resolution:

```text
5 meters
```

Optional configurable resolution:

```text
1 m
5 m
10 m
```

Initial default:

```text
5 m
```

Schema:

```sql
CREATE TABLE lap_trace (
    lap_id UUID NOT NULL REFERENCES laps(lap_id),

    distance_m INTEGER NOT NULL,

    elapsed_time_ms INTEGER,

    speed_kph REAL,

    throttle REAL,
    brake REAL,
    steering REAL,

    gear SMALLINT,
    rpm INTEGER,

    drs BOOLEAN,

    g_lateral REAL,
    g_longitudinal REAL,

    wheel_slip_rear_avg REAL,

    PRIMARY KEY (lap_id, distance_m)
);
```

Do not simply take the nearest sample.

Interpolate values where appropriate.

For continuous values:

```text
speed
throttle
brake
steering
g-force
```

use linear interpolation.

For discrete values:

```text
gear
DRS
```

use nearest/last-known state.

A lap at Monza of about 5.8 km becomes approximately:

```text
5800 / 5 = 1160 trace rows
```

instead of ~5,000 raw samples.

This is appropriate for frontend visualization.

Indexes:

```sql
CREATE INDEX idx_lap_trace_lap_distance
ON lap_trace(lap_id, distance_m);
```

---

# 17. Lap delta calculation

Provide utilities to compare two laps by distance.

Given:

```text
reference_lap
comparison_lap
```

interpolate elapsed time at common distance points.

For each distance:

```text
delta_ms(distance)
=
comparison_elapsed_ms(distance)
-
reference_elapsed_ms(distance)
```

Convention:

```text
negative delta = comparison lap ahead/faster
positive delta = comparison lap behind/slower
```

Be consistent everywhere.

The backend should expose this instead of requiring the frontend to calculate it independently.

---

# 18. Corner definitions

Create a track/corner reference model.

Tables:

```sql
tracks
corners
```

Suggested schema:

```sql
CREATE TABLE tracks (
    track_id SMALLINT PRIMARY KEY,
    track_name TEXT NOT NULL,
    track_length_m INTEGER
);
```

```sql
CREATE TABLE corners (
    corner_id BIGSERIAL PRIMARY KEY,

    track_id SMALLINT NOT NULL REFERENCES tracks(track_id),

    corner_number SMALLINT NOT NULL,

    corner_name TEXT,

    start_distance_m REAL NOT NULL,
    apex_distance_m REAL,
    end_distance_m REAL NOT NULL,

    UNIQUE(track_id, corner_number)
);
```

Corner definitions can initially be manually curated.

Do not attempt automatic corner detection before the core telemetry pipeline is reliable.

---

# 19. Corner metrics

Create:

```sql
corner_metrics
```

Grain:

> One row per corner per lap.

Schema:

```sql
CREATE TABLE corner_metrics (
    lap_id UUID NOT NULL REFERENCES laps(lap_id),
    corner_id BIGINT NOT NULL REFERENCES corners(corner_id),

    entry_speed_kph REAL,
    min_speed_kph REAL,
    exit_speed_kph REAL,

    braking_start_distance_m REAL,
    braking_end_distance_m REAL,
    braking_distance_m REAL,

    peak_brake REAL,
    average_brake REAL,

    turn_in_distance_m REAL,
    apex_distance_m REAL,

    initial_throttle_distance_m REAL,
    full_throttle_distance_m REAL,

    max_lateral_g REAL,

    entry_to_apex_time_ms INTEGER,
    apex_to_exit_time_ms INTEGER,
    total_corner_time_ms INTEGER,

    PRIMARY KEY (lap_id, corner_id)
);
```

Eventually derive:

```text
entry delta
minimum-speed delta
exit-speed delta
braking-point delta
throttle-point delta
corner-time delta
```

when comparing laps.

---

# 20. Braking-point derivation

Start with deterministic rules.

Example threshold:

```text
brake > 0.05
```

Braking start:

> first sustained crossing above the brake threshold before a corner.

Do not count one-frame noise.

Require a minimum duration, for example:

```text
>= 3 samples
```

at 60 Hz.

Braking end:

> last sustained sample above threshold before brake release.

Keep thresholds configurable.

Do not hardcode them across the codebase.

---

# 21. Throttle metrics

Recommended definitions:

```text
full throttle:
throttle >= 0.98

meaningful throttle:
throttle >= 0.10

coasting:
throttle < 0.05 AND brake < 0.05

braking:
brake >= 0.05
```

Store constants centrally.

Lap summary:

```text
full_throttle_pct =
samples_full_throttle / valid_samples
```

```text
braking_pct =
samples_braking / valid_samples
```

```text
coasting_pct =
samples_coasting / valid_samples
```

---

# 22. Session overview design

The session API should be able to return a full session overview without reading Parquet.

Example output:

```json
{
  "sessionId": "...",
  "track": "Monza",
  "sessionType": "Race",
  "gameMode": "Solo Grand Prix",
  "aiDifficulty": 92,
  "startedAt": "...",

  "conditions": {
    "weatherStart": "dry",
    "airTempStart": 26,
    "trackTempStart": 34
  },

  "result": {
    "startPosition": 22,
    "finishPosition": 2
  },

  "summary": {
    "lapCount": 19,
    "bestLapMs": 81463,
    "averageValidLapMs": 82712,
    "pitStops": 1
  },

  "stints": [...],

  "laps": [...]
}
```

This request should hit only relational tables.

---

# 23. Lap overview design

The basic lap details endpoint must also avoid reading raw telemetry.

Example:

```json
{
  "lapId": "...",
  "lapNumber": 8,
  "lapTimeMs": 81463,

  "sectors": {
    "s1": 27011,
    "s2": 27230,
    "s3": 27222
  },

  "valid": true,

  "tyres": {
    "compound": "soft",
    "ageLaps": 3
  },

  "conditions": {
    "trackTempAvgC": 34.3,
    "airTempAvgC": 26.1
  },

  "performance": {
    "maxSpeedKph": 347,
    "avgSpeedKph": 255.4,
    "fullThrottlePct": 71.3,
    "brakingPct": 13.7,
    "coastingPct": 4.8
  }
}
```

---

# 24. Telemetry retrieval API

Design endpoints around the storage model.

Example:

```text
GET /sessions
GET /sessions/{session_id}

GET /sessions/{session_id}/laps

GET /laps/{lap_id}

GET /laps/{lap_id}/trace

GET /laps/{lap_id}/telemetry

GET /laps/{lap_id}/corners

GET /laps/compare?reference={id}&comparison={id}
```

`/trace`

should return relational downsampled data.

`/telemetry`

should read Parquet and support field projection.

Example:

```text
GET /laps/{lap_id}/telemetry
    ?fields=distance,speed,throttle,brake
```

Do not load every column if the user only requested four.

Parquet column projection must be used.

Optional range:

```text
?fromDistance=800
&toDistance=1400
```

This should allow zoomed analysis without reading or returning the entire lap.

---

# 25. Comparison endpoint

Create a comparison service.

Example:

```text
GET /laps/compare
    ?referenceLapId=...
    &comparisonLapId=...
```

Return:

```json
{
  "referenceLap": {...},
  "comparisonLap": {...},

  "summary": {
    "lapTimeDeltaMs": 631,
    "sector1DeltaMs": 72,
    "sector2DeltaMs": -113,
    "sector3DeltaMs": 672
  },

  "trace": [
    {
      "distanceM": 0,
      "deltaMs": 0,
      "referenceSpeed": 190,
      "comparisonSpeed": 191
    }
  ],

  "corners": [
    {
      "corner": 1,
      "timeDeltaMs": -80,
      "entrySpeedDeltaKph": 2,
      "minSpeedDeltaKph": 4,
      "exitSpeedDeltaKph": 5,
      "brakingPointDeltaM": -6,
      "fullThrottleDeltaM": -4
    }
  ]
}
```

Do not require the frontend to join unrelated datasets manually.

---

# 26. Ingestion architecture

Use an ingestion pipeline with an in-memory session state.

Conceptually:

```text
UDP Receiver
    ↓
Packet Decoder
    ↓
Session State Manager
    ↓
Canonical State Builder
    ↓
60 Hz player sample buffer
    ↓
Lap Boundary Detector
    ↓
Lap Finalizer
    ├── write Parquet
    ├── create lap summary
    ├── create trace
    ├── calculate corners
    └── persist database records
```

Do not synchronously insert one PostgreSQL row for every packet.

Use in-memory buffering.

---

# 27. Canonical telemetry state

Maintain the latest known values from each packet stream.

Example:

```text
CanonicalPlayerState {
    motion
    telemetry
    status
    damage
    lapData
    session
    setup
}
```

When the high-frequency sample clock fires or an appropriate source frame arrives:

```text
construct CanonicalTelemetrySample
```

from the most recent values.

This canonical model decouples the analytical storage schema from the F1 UDP packet design.

---

# 28. Lap buffering

For each active lap maintain:

```text
ActiveLap {
    lap_id
    lap_number
    lap_attempt

    start_time

    samples[]

    conditions_seen
    setup_revision
    stint_id
}
```

At 60 Hz and roughly 90 seconds:

```text
~5,400 samples
```

This can comfortably be held in memory.

When lap ends:

1. freeze buffer
2. validate sample ordering
3. calculate summary metrics
4. calculate distance-normalized trace
5. calculate corner metrics
6. write Parquet
7. insert/update `laps`
8. insert `lap_trace`
9. insert `corner_metrics`
10. create/update `lap_telemetry_assets`
11. update session summary if necessary
12. release buffer

---

# 29. Write ordering and reliability

Avoid a state where Postgres says telemetry exists but Parquet does not.

Recommended ordering:

```text
1. finalize telemetry buffer
2. write Parquet to temporary path
3. verify Parquet
4. atomically move/promote to final location
5. start DB transaction
6. write lap metadata
7. write telemetry asset pointer
8. write trace
9. write corner metrics
10. commit DB transaction
```

If DB transaction fails:

* keep telemetry file
* log orphaned asset
* allow reconciliation job

Provide a recovery/reconciliation process.

---

# 30. Raw UDP archive

Raw UDP capture is optional.

If implemented, do not put it into normal relational tables.

Store append-only binary capture files.

Example:

```text
raw_udp/
  session_id=<UUID>/
      2026-08-07T21-10-31Z.bin
```

Or use a packet capture format with:

```text
receive timestamp
packet length
raw packet bytes
```

Raw UDP retention should be configurable.

Default recommendation:

```text
7–30 days
```

Canonical player telemetry should be retained indefinitely unless configured otherwise.

---

# 31. Schema versioning

Telemetry evolves between F1 game releases.

Every Parquet telemetry asset must have:

```text
schema_version
```

Also persist:

```text
game_year
packet_format
packet_version
```

Do not assume every future session will have exactly the same raw packet schema.

Canonical storage should attempt to remain stable across game versions.

Example:

```text
UDP F1 2026 -> CanonicalTelemetry v1
UDP F1 2027 -> CanonicalTelemetry v1/v2
```

Version transformation logic rather than leaking F1 packet-specific structure throughout the application.

---

# 32. Null and missing-data handling

Never substitute zero for missing telemetry unless zero is semantically correct.

Examples:

```text
missing tyre temp != 0 C
missing ERS != 0 J
```

Represent missing values as null.

When deriving a metric, ignore missing samples when appropriate and store the number of usable observations if useful.

---

# 33. Units

Use one canonical unit per field.

Recommended:

```text
distance       meters
speed          km/h
time           milliseconds for summaries
session time   seconds
temperature    Celsius
fuel           kilograms
energy         joules
pressure       PSI if matching game output, otherwise clearly document
angles         radians internally where practical
g force        g
```

Field names must contain units when ambiguity exists:

```text
speed_kph
distance_m
lap_time_ms
fuel_kg
ers_energy_j
```

Do not use ambiguous fields such as:

```text
speed
time
distance
temperature
```

in persisted schemas.

---

# 34. Numerical precision

Do not use double precision everywhere.

Use:

```text
SMALLINT
INTEGER
REAL / float32
```

where values permit.

Examples:

```text
speed_kph SMALLINT
gear SMALLINT
rpm SMALLINT / INTEGER

lap_distance_m REAL
throttle REAL
brake REAL
steering REAL
```

Milliseconds should usually be integers rather than floating-point seconds.

---

# 35. Derived data philosophy

Raw canonical telemetry is immutable after finalization.

Derived data may be recalculated.

Examples of derived data:

```text
lap summaries
lap trace
corner metrics
delta traces
stint summaries
```

If analysis logic changes, derived data should be regeneratable from Parquet.

Therefore design analysis jobs as deterministic transformations:

```text
telemetry parquet
    ↓
derive lap summary
derive trace
derive corner metrics
```

Do not make derived data the only copy of important telemetry.

---

# 36. Analysis versioning

For corner and summary calculations, include an analysis version if necessary.

Example:

```text
analysis_version = 1
```

This allows future algorithm changes.

Potential fields:

```text
laps.analysis_version
corner_metrics.analysis_version
```

or a separate processing metadata table.

Do this if implementation remains simple.

---

# 37. Application queries to optimize for

The model should make these queries cheap.

## Recent sessions

```text
Give me my last 20 sessions.
```

## Track history

```text
Show all Monza sessions.
```

## Personal best

```text
Show my fastest valid Monza lap.
```

## Session laps

```text
Show every lap in this race.
```

## Stint performance

```text
Show lap times for each stint.
```

## Lap comparison

```text
Compare lap 5 with lap 12.
```

## Sector comparison

```text
Where did I gain time in sector 2?
```

## Corner comparison

```text
Compare Ascari between these two laps.
```

## Long-term analysis

```text
Show my Monza PB progression.
```

## Setup analysis

```text
Which setups produced my best Monza laps?
```

## Tyre analysis

```text
How does my pace degrade on mediums?
```

None of these should require scanning every raw telemetry file except the deep trace/corner-analysis cases.

---

# 38. Suggested repository modules

Organize the implementation roughly as:

```text
src/
  telemetry/
    udp/
      receiver
      decoder
      packet_models

    canonical/
      player_state
      telemetry_sample

    ingestion/
      session_manager
      lap_manager
      stint_manager
      flashback_detector

    analysis/
      lap_summary
      trace_builder
      delta
      corners
      braking
      throttle
      stints

    storage/
      postgres/
        models
        repositories
        migrations

      parquet/
        writer
        reader
        schema

      raw_udp/
        archive

    api/
      sessions
      laps
      comparisons
```

Keep these responsibilities separate.

The UDP decoder should not directly write database records.

The API layer should not understand raw UDP packet structures.

The analysis layer should operate primarily on canonical telemetry models.

---

# 39. Database migrations

Use a migration framework.

Do not initialize production schema with ad hoc SQL during application startup.

Migration sequence should approximately be:

```text
001_tracks
002_sessions
003_setup_revisions
004_stints
005_laps
006_condition_intervals
007_session_events
008_lap_telemetry_assets
009_lap_trace
010_corners
011_corner_metrics
```

Add foreign keys intentionally.

Use cascading deletes cautiously.

For a personal project, deleting a session may reasonably cascade through:

```text
stints
laps
events
conditions
trace
corner metrics
```

But Parquet objects must also be deleted explicitly by the storage service.

---

# 40. Testing requirements

Implement tests at each layer.

## Unit tests

Test:

```text
lap boundary detection
flashback detection
stint detection
summary calculation
distance interpolation
delta calculation
corner metric calculation
braking-point calculation
throttle calculations
```

## Storage tests

Verify:

```text
Parquet write -> read equality
column projection
range filtering
schema version
```

## Database tests

Verify:

```text
session creation
lap insertion
stint relationships
foreign keys
unique lap attempts
query indexes
```

## Replay test

Build a fixture from a recorded UDP session.

Replay it through the entire ingestion pipeline.

Expected result:

```text
1 session
N stints
N laps
expected PB
expected sector times
expected sample counts
expected Parquet assets
```

This replay test should become the most important integration test.

---

# 41. Performance expectations

Target at least:

```text
60 telemetry updates/sec
```

with ample headroom.

The collector should not block UDP reads while:

```text
writing database records
writing Parquet
calculating metrics
serving API requests
```

Use queues/buffers where needed.

For one user, the design should comfortably operate on ordinary consumer hardware.

Expected approximate raw canonical telemetry:

```text
~216,000 samples/hour
```

Expected compressed Parquet storage should generally remain in the tens of MB per driving hour depending on selected columns.

Do not prematurely introduce distributed infrastructure.

---

# 42. Technology preference

Recommended initial stack:

```text
PostgreSQL
+
Parquet
+
local disk during development
```

Design the Parquet storage interface so local filesystem can later be replaced by:

```text
S3
Cloudflare R2
MinIO
Azure Blob Storage
```

without changing the domain model.

Example interface:

```text
TelemetryObjectStore
    writeLap()
    readLap()
    deleteLap()
    exists()
```

Do not hardcode local paths across the application.

---

# 43. Do not over-engineer V1

Do not introduce unless justified:

```text
Kafka
Spark
Databricks
Flink
Cassandra
Elasticsearch
ClickHouse
Kubernetes
```

The model should leave room for ClickHouse later if the platform becomes multi-user and contains billions of telemetry observations.

For V1:

```text
PostgreSQL + Parquet
```

is the intended architecture.

---

# 44. Initial implementation priority

Implement in this order.

## Phase 1

```text
UDP decoding
session detection
lap detection
canonical telemetry model
in-memory lap buffering
```

## Phase 2

```text
Postgres session schema
lap schema
Parquet writer
lap telemetry assets
```

At this point, complete one session and verify telemetry can be replayed.

## Phase 3

```text
lap summary calculations
session overview
lap overview
```

## Phase 4

```text
distance-normalized lap trace
lap comparison
delta calculations
```

## Phase 5

```text
stints
setup revisions
conditions
events
```

## Phase 6

```text
track/corner definitions
corner metrics
braking and throttle analysis
```

Do not implement advanced analytics before the ingestion and persistence pipeline is validated.

---

# 45. Definition of done for the data layer

The initial data platform is considered functional when the following scenario works end to end:

1. Start the telemetry service.
2. Launch F1 2026.
3. Start a Time Trial or Race session.
4. Telemetry packets are received.
5. A new `session` is automatically created.
6. Player telemetry is captured.
7. Lap boundaries are recognized.
8. Each completed lap receives a unique `lap_id`.
9. Approximately 60 Hz canonical telemetry is retained for each lap.
10. Raw telemetry for the lap is written as Parquet.
11. The Parquet object's location is stored in `lap_telemetry_assets`.
12. Lap summary metrics are calculated and stored.
13. A distance-normalized trace is generated.
14. Session overview can be retrieved without reading Parquet.
15. Lap overview can be retrieved without reading Parquet.
16. Raw telemetry can be fetched for one lap.
17. Two laps can be compared by track distance.
18. Speed/throttle/brake traces align spatially.
19. Flashbacks do not corrupt or overwrite prior lap attempts.
20. Restarting the telemetry service does not corrupt previous sessions.

The implementation should optimize for correctness, replayability, and analytical usefulness before adding additional infrastructure.

