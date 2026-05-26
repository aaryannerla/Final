import math
import numpy as np


def compute_distance(loc1, loc2):
    return math.sqrt((loc1[0] - loc2[0]) ** 2 + (loc1[1] - loc2[1]) ** 2)


TASK_TYPES = {
    'inspection': {'skill': 'inspection', 'duration_range': (3, 5)},
    'repair': {'skill': 'repair', 'duration_range': (4, 7)},
    'transport': {'skill': 'transport', 'duration_range': (2, 4)},
    'complex_repair': {'skill': 'complex_repair', 'duration_range': (6, 10)},
}


class Task:
    def __init__(self, task_id, skill_required, duration, deadline, priority,
                 arrival_time, is_predicted=False,
                 location=(0.0, 0.0),
                 start_location=None,
                 end_location=None):
        self.task_id = task_id
        self.skill_required = skill_required
        self.duration = duration
        self.deadline = deadline
        self.priority = priority
        self.arrival_time = arrival_time
        self.is_predicted = is_predicted
        self.force_human = False
        self.assigned_to = None
        self.start_time = None
        self.end_time = None
        self.completed = False
        self.interrupted = False

        self.location = location
        self.start_location = start_location if start_location is not None else location
        self.end_location = end_location if end_location is not None else location

    def is_urgent(self, current_time):
        return (self.deadline - current_time) <= (self.duration + 3)

    def __repr__(self):
        return (f"Task({self.task_id}, skill={self.skill_required}, "
                f"dur={self.duration}, dl={self.deadline}, pri={self.priority})")


def generate_tasks(sim_duration=60):
    rng = np.random.RandomState(42)
    tasks = []
    type_keys = list(TASK_TYPES.keys())
    priorities = [1, 2, 3]

    arrival_times = sorted(rng.choice(list(range(0, sim_duration - 15)), size=25, replace=False))

    for i, arrival in enumerate(arrival_times):
        ttype = type_keys[i % len(type_keys)]
        info = TASK_TYPES[ttype]
        lo, hi = info['duration_range']
        duration = int(rng.randint(lo, hi + 1))
        slack = int(rng.randint(6, 13))
        deadline = arrival + duration + slack
        priority = priorities[i % len(priorities)]

        tasks.append(Task(
            task_id=f"T{i+1:02d}",
            skill_required=info['skill'],
            duration=duration,
            deadline=deadline,
            priority=priority,
            arrival_time=arrival,
        ))

    return tasks
