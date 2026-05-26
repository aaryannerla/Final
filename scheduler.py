from battery import can_complete_task, TICK_DURATION, ROBOT_SPEED, DOCK_POSITION
from tasks import compute_distance

ROBOT_RESERVATION = 0.30
LONG_TASK_THRESHOLD = 5


def sort_tasks_edf(tasks):
    return sorted(tasks, key=lambda t: (t.deadline, -t.priority))


def has_urgent_real_task_conflict(pred_task, all_pending, robots, current_time):
    urgent_real = [
        t for t in all_pending
        if not t.is_predicted
        and t.is_urgent(current_time)
        and t.skill_required == pred_task.skill_required
    ]
    if not urgent_real:
        return False

    capable_free = [
        r for r in robots
        if r.has_skill(pred_task.skill_required) and r.is_available()
    ]
    return len(capable_free) <= 1


def _rul_feasible(robot, task):
    rul = getattr(robot, 'predicted_rul', None)
    if rul is None:
        return True

    task_loc = getattr(task, 'start_location', DOCK_POSITION)
    end_loc = getattr(task, 'end_location', DOCK_POSITION)

    d_to_task = compute_distance(robot.home_position, task_loc)
    d_to_dock = compute_distance(end_loc, DOCK_POSITION)

    travel_ticks = d_to_task / ROBOT_SPEED
    return_ticks = d_to_dock / ROBOT_SPEED

    required_seconds = (travel_ticks + task.duration + return_ticks) * TICK_DURATION
    return rul >= required_seconds


def _find_robot(task, robots, current_time, busy_ids):
    is_long = task.duration > LONG_TASK_THRESHOLD
    task_loc = getattr(task, 'start_location', (0.0, 0.0))

    capable = [
        r for r in robots
        if r.has_skill(task.skill_required)
        and r.is_available()
        and r.robot_id not in busy_ids
        and can_complete_task(r, task, current_time)
        and current_time + task.duration <= task.deadline
        and _rul_feasible(r, task)
        and not (getattr(r, 'at_risk', False) and is_long)
    ]
    if not capable:
        capable = [
            r for r in robots
            if r.has_skill(task.skill_required)
            and r.is_available()
            and r.robot_id not in busy_ids
            and can_complete_task(r, task, current_time)
            and current_time + task.duration <= task.deadline
        ]
    if not capable:
        return None

    return max(capable, key=lambda r: (
        0 if getattr(r, 'at_risk', False) else 1,
        -compute_distance(r.home_position, task_loc),
        r.battery,
    ))


def _find_human(task, humans, current_time, busy_ids):
    capable = [
        h for h in humans
        if h.has_skill(task.skill_required)
        and h.is_available()
        and h.human_id not in busy_ids
        and current_time + task.duration <= task.deadline
    ]
    return capable[0] if capable else None


def schedule_tasks(pending_tasks, robots, humans, current_time, sim_duration):
    sorted_tasks = sort_tasks_edf(pending_tasks)
    assignments = []
    done_ids = set()
    busy_ids = set()

    reserve = max(1, int(len(robots) * ROBOT_RESERVATION))

    for task in sorted_tasks:
        if task.task_id in done_ids:
            continue

        if task.is_predicted:
            if has_urgent_real_task_conflict(task, pending_tasks, robots, current_time):
                continue
            robot = _find_robot(task, robots, current_time, busy_ids)
            if robot:
                assignments.append(('robot', robot, task))
                done_ids.add(task.task_id)
                busy_ids.add(robot.robot_id)
            continue

        is_urgent = task.is_urgent(current_time)

        if task.force_human:
            human = _find_human(task, humans, current_time, busy_ids)
            if human:
                assignments.append(('human', human, task))
                done_ids.add(task.task_id)
                busy_ids.add(human.human_id)
            continue

        free_robots = sum(1 for r in robots if r.is_available() and r.robot_id not in busy_ids)
        if not is_urgent and free_robots <= reserve:
            human = _find_human(task, humans, current_time, busy_ids)
            if human:
                assignments.append(('human', human, task))
                done_ids.add(task.task_id)
                busy_ids.add(human.human_id)
            continue

        robot = _find_robot(task, robots, current_time, busy_ids)
        if robot:
            assignments.append(('robot', robot, task))
            done_ids.add(task.task_id)
            busy_ids.add(robot.robot_id)
            continue

        if not is_urgent:
            charging_capable = [
                r for r in robots
                if r.has_skill(task.skill_required)
                and r.charging
                and r.robot_id not in busy_ids
            ]
            if charging_capable:
                continue

        human = _find_human(task, humans, current_time, busy_ids)
        if human:
            assignments.append(('human', human, task))
            done_ids.add(task.task_id)
            busy_ids.add(human.human_id)

    return assignments
