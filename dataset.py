"""
Real telemetry source: VDA 5050 state messages (state_messages.json)
---------------------------------------------------------------------
VDA 5050 is the German standard interface (VDMA/VDA) for communication
between AGVs and a fleet-management master control system.  Every AGV
publishes a JSON "state" message over MQTT each time its internal state
changes.  The file state_messages.json contains one such message per
line (NDJSON format) captured from two real AGVs (serialNumber "13"
and "15") during a warehouse trial.

Fields extracted and how they are used here:
  received_at      -> ISO-8601 timestamp; used to compute elapsed
                      usage_time (seconds since first message)
  batteryState
    .batteryCharge -> State of Charge in percent [0-100]; used as the
                      battery_level feature for RUL regression
  driving          -> Boolean; 1 = robot in motion, 0 = idle; used as
                      the binary task_load feature

RUL label derivation (parse_agv_telemetry):
  base_rul  = (batteryCharge - DEAD_THRESHOLD) / ACTIVE_DRAIN_RATE_PER_PCT
  rul_s     = max(0, base_rul - 0.2 * usage_time)
  where DEAD_THRESHOLD = 20 % (robot stops operating below this level).

The real telemetry window spans ~290 s per robot.  To give the MLP
sufficient training coverage the dataset is augmented with 200 synthetic
rows sampled uniformly over plausible battery/usage ranges (load_rul_dataset).
"""

import json
import math
from datetime import datetime

import numpy as np

from tasks import Task, compute_distance

MAP_SIZE = 10
SPEED_FACTOR = 5.0
MIN_TRANSPORT_DURATION = 2

_TASK_CONFIG = {
    'inspection': {'skill': 'inspection', 'duration': (3, 5)},
    'repair': {'skill': 'repair', 'duration': (4, 7)},
    'transport': {'skill': 'transport', 'duration': None},
    'complex_repair': {'skill': 'complex_repair', 'duration': (6, 10)},
}


def _rand_loc(rng):
    x = round(float(rng.uniform(-MAP_SIZE, MAP_SIZE)), 1)
    y = round(float(rng.uniform(-MAP_SIZE, MAP_SIZE)), 1)
    return (x, y)


def generate_dataset_tasks(sim_duration=60, n_tasks=25):
    rng = np.random.RandomState(42)
    rng2 = np.random.RandomState(43)

    type_keys = list(_TASK_CONFIG.keys())
    priorities = [1, 2, 3]

    pool = list(range(0, sim_duration - 15))
    arrival_times = sorted(rng.choice(pool, size=n_tasks, replace=n_tasks > len(pool)))

    tasks = []
    for i, arrival in enumerate(arrival_times):
        ttype = type_keys[i % len(type_keys)]
        cfg = _TASK_CONFIG[ttype]

        if ttype == 'transport':
            start_loc = _rand_loc(rng2)
            end_loc = _rand_loc(rng2)
            dist = compute_distance(start_loc, end_loc)
            duration = max(MIN_TRANSPORT_DURATION, int(math.ceil(dist / SPEED_FACTOR)))
            location = end_loc
        else:
            location = _rand_loc(rng2)
            start_loc = location
            end_loc = location
            lo, hi = cfg['duration']
            duration = int(rng.randint(lo, hi + 1))

        slack = int(rng.randint(6, 13))
        deadline = arrival + duration + slack
        priority = priorities[i % len(priorities)]

        tasks.append(Task(
            task_id=f"T{i+1:02d}",
            skill_required=cfg['skill'],
            duration=duration,
            deadline=deadline,
            priority=priority,
            arrival_time=arrival,
            location=location,
            start_location=start_loc,
            end_location=end_loc,
        ))

    return tasks


_REAL_SERIALS = ('13', '15')
_DEAD_THRESHOLD = 20.0
_TELEMETRY_FILE = 'state_messages.json'


def parse_agv_telemetry(filepath=_TELEMETRY_FILE):
    records = []
    with open(filepath, encoding='utf-8') as fh:
        for raw in fh:
            raw = raw.strip()
            if raw:
                try:
                    records.append(json.loads(raw))
                except json.JSONDecodeError:
                    continue

    real = [
        r for r in records
        if r.get('serialNumber') in _REAL_SERIALS and 'batteryState' in r
    ]

    rows = []
    for serial in _REAL_SERIALS:
        robot_recs = sorted(
            [r for r in real if r['serialNumber'] == serial],
            key=lambda r: r['received_at'],
        )
        if not robot_recs:
            continue

        t0 = datetime.fromisoformat(robot_recs[0]['received_at'])
        times = [
            (datetime.fromisoformat(r['received_at']) - t0).total_seconds()
            for r in robot_recs
        ]

        for i, rec in enumerate(robot_recs):
            usage_time = times[i]
            battery_level = rec['batteryState']['batteryCharge']
            task_load = 1.0 if rec['driving'] else 0.0

            base_rul = max(0.0, (battery_level - _DEAD_THRESHOLD) / 0.11)
            rul_s = max(0.0, base_rul - 0.2 * usage_time)

            rows.append((usage_time, battery_level, task_load, rul_s))

    return rows


def load_rul_dataset(filepath=_TELEMETRY_FILE):
    rng = np.random.RandomState(42)
    rows = parse_agv_telemetry(filepath)

    n_synth = 200
    batt_synth = rng.uniform(20.0, 63.0, n_synth)
    usage_synth = rng.uniform(0.0, 600.0, n_synth)
    load_synth = rng.randint(0, 2, n_synth).astype(float)
    base_rul_s = np.maximum(0.0, (batt_synth - _DEAD_THRESHOLD) / 0.11)
    rul_synth = np.maximum(
        0.0,
        base_rul_s - 0.2 * usage_synth + rng.normal(0, 10, n_synth),
    )

    for b, u, l, r in zip(batt_synth, usage_synth, load_synth, rul_synth):
        rows.append((float(u), float(b), float(l), float(r)))

    arr = np.array(rows, dtype=float)
    X = arr[:, :3]
    y = arr[:, 3]

    y = np.minimum(y, 3300.0)

    return X, y


def print_task_locations(tasks):
    real = [t for t in tasks if not t.is_predicted]
    print(f"\n{'ID':<6} {'Skill':<15} {'Location / Route':<38} "
          f"{'Dur':>4} {'Arr':>5} {'DL':>5} {'Pri':>4}")
    print("-" * 80)
    for t in real:
        if t.skill_required == 'transport':
            route = f"{t.start_location} -> {t.end_location}"
        else:
            route = str(t.location)
        print(f"{t.task_id:<6} {t.skill_required:<15} {route:<38} "
              f"{t.duration:>4} {t.arrival_time:>5} {t.deadline:>5} {t.priority:>4}")
