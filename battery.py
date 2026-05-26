import math

ACTIVE_DRAIN_RATE = 0.11
IDLE_DRAIN_RATE = 0.001
TICK_DURATION = 27.3
ROBOT_SPEED = 5.0

DOCK_POSITION = (0, 0)
BATTERY_CONSUME_RATE = round(ACTIVE_DRAIN_RATE * TICK_DURATION, 1)
TRAVEL_CONSUME_RATE = 1.0
TASK_TRAVEL_RATE = 0.2
CHARGE_RATE = 10.0
MAX_BATTERY = 100.0
LOW_BATTERY_THRESHOLD = 25.0
IDLE_CHARGE_THRESHOLD = 28.0
PROACTIVE_CHARGE_THRESHOLD = 50.0


def _euclidean(p1, p2):
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def travel_distance(robot):
    return _euclidean(robot.home_position, DOCK_POSITION)


def travel_cost(robot):
    return travel_distance(robot) * TRAVEL_CONSUME_RATE


def can_reach_dock(robot):
    return robot.battery >= travel_cost(robot) + 5.0


def can_complete_task(robot, task, current_time):
    start_loc = getattr(task, 'start_location', DOCK_POSITION)
    end_loc = getattr(task, 'end_location', DOCK_POSITION)

    d_to_task = _euclidean(robot.home_position, start_loc)
    d_to_dock = _euclidean(end_loc, DOCK_POSITION)

    approach_cost = d_to_task * TASK_TRAVEL_RATE
    execution_cost = task.duration * BATTERY_CONSUME_RATE
    return_cost = d_to_dock * TRAVEL_CONSUME_RATE

    return robot.battery >= approach_cost + execution_cost + return_cost + 5.0


def consume_battery_tick(robot):
    if robot.is_busy and not robot.charging:
        robot.battery = max(0.0, robot.battery - BATTERY_CONSUME_RATE)
        robot.usage_time += 1


def charge_tick(robot, current_time):
    if robot.charging:
        robot.battery = min(MAX_BATTERY, robot.battery + CHARGE_RATE)
        if robot.battery >= MAX_BATTERY:
            robot.battery = MAX_BATTERY
            robot.charging = False


def needs_charging(robot):
    return robot.battery <= LOW_BATTERY_THRESHOLD


def time_to_charge(robot):
    deficit = MAX_BATTERY - robot.battery
    return math.ceil(deficit / CHARGE_RATE)


def send_to_charge(robot):
    cost = travel_cost(robot)
    robot.battery = max(0.0, robot.battery - cost)
    robot.charging = True
    robot.is_busy = False
