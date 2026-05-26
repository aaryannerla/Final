from dataset import generate_dataset_tasks
from workers import create_robots, create_humans
from battery import (consume_battery_tick, charge_tick, needs_charging,
                     send_to_charge, time_to_charge, can_complete_task,
                     IDLE_CHARGE_THRESHOLD, PROACTIVE_CHARGE_THRESHOLD)
from prediction import RULPredictor, generate_predicted_tasks
from scheduler import schedule_tasks
from results import compute_metrics, print_report, compare_all_modes

SIM_DURATION = 60


def _apply_assignments(assignments, current_time):
    for _, worker, task in assignments:
        worker_id = getattr(worker, 'robot_id', None) or worker.human_id
        task.assigned_to = worker_id
        task.start_time = current_time
        task.end_time = current_time + task.duration
        worker.is_busy = True
        worker.current_task = task
        worker.task_end_time = task.end_time


def _complete_worker(worker, pending, done, current_time):
    task = worker.current_task
    if task is None:
        return
    task.completed = True
    task.end_time = current_time
    done.append(task)
    if task in pending:
        pending.remove(task)

    worker.is_busy = False
    worker.current_task = None
    worker.task_end_time = None
    worker.total_tasks_done += 1
    if hasattr(worker, 'task_load'):
        worker.task_load = worker.total_tasks_done


def run_simulation(mode='ml', n_tasks=36, predictor=None):
    robots = create_robots()
    humans = create_humans()
    all_tasks = generate_dataset_tasks(SIM_DURATION, n_tasks=n_tasks)

    if mode == 'ml' and predictor is None:
        predictor = RULPredictor()

    pending = []
    done_tasks = []
    seen_ids = set(t.task_id for t in all_tasks)

    for current_time in range(SIM_DURATION):

        for t in all_tasks:
            if t.arrival_time == current_time and t not in pending and not t.completed:
                pending.append(t)

        if mode == 'ml' and predictor:
            pred_tasks = generate_predicted_tasks(
                robots, predictor, current_time, seen_ids, pending
            )
            for pt in pred_tasks:
                seen_ids.add(pt.task_id)
                pending.append(pt)
                all_tasks.append(pt)
        elif mode == 'threshold':
            for robot in robots:
                robot.at_risk = robot.battery < PROACTIVE_CHARGE_THRESHOLD
                robot.predicted_rul = None

        for robot in robots:
            if not robot.is_busy or robot.charging:
                continue

            consume_battery_tick(robot)

            if needs_charging(robot) and robot.task_end_time > current_time:
                task = robot.current_task

                charge_ticks = time_to_charge(robot)
                finish_time = current_time + charge_ticks + task.duration
                if finish_time > task.deadline:
                    task.force_human = True

                task.interrupted = True
                task.assigned_to = None
                task.start_time = None
                task.end_time = None
                if task not in pending:
                    pending.append(task)

                robot.current_task = None
                robot.task_end_time = None
                robot.is_busy = False
                send_to_charge(robot)

        for robot in robots:
            if robot.is_available() and not robot.charging:

                waiting = [
                    t for t in pending
                    if not t.is_predicted
                    and not t.completed
                    and t.assigned_to is None
                    and robot.has_skill(t.skill_required)
                    and can_complete_task(robot, t, current_time)
                    and current_time + t.duration <= t.deadline
                ]

                if robot.battery < IDLE_CHARGE_THRESHOLD:
                    if not waiting:
                        send_to_charge(robot)

                elif mode != 'reactive' and getattr(robot, 'at_risk', False) \
                        and robot.battery < PROACTIVE_CHARGE_THRESHOLD:
                    if not waiting:
                        send_to_charge(robot)

        for robot in robots:
            if robot.charging:
                charge_tick(robot, current_time)

        for robot in robots:
            if robot.is_busy and robot.task_end_time == current_time:
                _complete_worker(robot, pending, done_tasks, current_time)

        for human in humans:
            if human.is_busy and human.task_end_time == current_time:
                _complete_worker(human, pending, done_tasks, current_time)

        expired = [
            t for t in pending
            if t.deadline < current_time
            and not t.completed
            and t.assigned_to is None
        ]
        for t in expired:
            pending.remove(t)

        schedulable = [t for t in pending if not t.completed and t.assigned_to is None]
        assignments = schedule_tasks(schedulable, robots, humans, current_time, SIM_DURATION)
        # print(f"t={current_time}: {len(assignments)} assignments")
        _apply_assignments(assignments, current_time)

        for _, _, task in assignments:
            if task in pending:
                pending.remove(task)

        for robot in robots:
            if robot.is_busy:
                robot.utilization_ticks += 1
        for human in humans:
            if human.is_busy:
                human.utilization_ticks += 1

    return compute_metrics(all_tasks, robots, humans, SIM_DURATION)


def main():
    predictor = RULPredictor()
    predictor.print_metrics()

    print("\nRunning Reactive Simulation...")
    reactive = run_simulation(mode='reactive')
    print_report(reactive, "Reactive")

    print("\nRunning Threshold Simulation (50% battery, no MLP)...")
    threshold = run_simulation(mode='threshold')
    print_report(threshold, "Threshold Baseline")

    print("\nRunning ML Prediction Simulation...")
    ml = run_simulation(mode='ml', predictor=predictor)
    print_report(ml, "ML Prediction")

    compare_all_modes(reactive, threshold, ml)


if __name__ == "__main__":
    main()
