class Robot:
    def __init__(self, robot_id, skills, battery=100.0, home_position=(0, 0)):
        self.robot_id = robot_id
        self.skills = skills
        self.battery = battery
        self.home_position = home_position
        self.is_busy = False
        self.charging = False
        self.current_task = None
        self.task_end_time = None
        self.usage_time = 0
        self.task_load = 0
        self.utilization_ticks = 0
        self.total_tasks_done = 0

    def has_skill(self, skill):
        return skill in self.skills

    def is_available(self):
        return not self.is_busy and not self.charging

    def __repr__(self):
        return f"Robot({self.robot_id}, skills={self.skills}, battery={self.battery:.1f})"


class Human:
    def __init__(self, human_id, skills):
        self.human_id = human_id
        self.skills = skills
        self.is_busy = False
        self.current_task = None
        self.task_end_time = None
        self.utilization_ticks = 0
        self.total_tasks_done = 0

    def has_skill(self, skill):
        return skill in self.skills

    def is_available(self):
        return not self.is_busy

    def __repr__(self):
        return f"Human({self.human_id}, skills={self.skills})"


def create_robots():
    return [
        Robot('R1', skills=['inspection', 'transport'], battery=95.0, home_position=(2, 3)),
        Robot('R2', skills=['inspection', 'repair'], battery=90.0, home_position=(-1, 4)),
        Robot('R3', skills=['repair', 'transport'], battery=85.0, home_position=(3, -2)),
        Robot('R4', skills=['inspection', 'complex_repair'], battery=100.0, home_position=(-3, 1)),
        Robot('R5', skills=['transport', 'repair'], battery=80.0, home_position=(1, -3)),
        Robot('R6', skills=['complex_repair', 'repair'], battery=92.0, home_position=(-2, -1)),
    ]


def create_humans():
    return [
        Human('H1', skills=['transport']),
        Human('H2', skills=['repair', 'complex_repair']),
    ]
