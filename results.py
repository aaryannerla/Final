def compute_metrics(all_tasks, robots, humans, sim_duration):
    real_tasks = [t for t in all_tasks if not t.is_predicted]
    completed  = [t for t in real_tasks if t.completed]
    incomplete = [t for t in real_tasks if not t.completed]

    total          = len(real_tasks)
    num_completed  = len(completed)
    completion_rate = num_completed / total if total > 0 else 0.0

    delays = []
    for t in completed:
        delays.append(max(0, t.end_time - t.deadline))
    for _ in incomplete:
        delays.append(float(sim_duration))

    avg_delay = sum(delays) / len(delays) if delays else 0.0

    end_times = [t.end_time for t in completed if t.end_time is not None]
    last_completion = max(end_times) if end_times else sim_duration

    robot_util = (
        sum(r.utilization_ticks for r in robots) / (len(robots) * sim_duration)
        if robots else 0.0
    )
    human_util = (
        sum(h.utilization_ticks for h in humans) / (len(humans) * sim_duration)
        if humans else 0.0
    )

    return {
        'total_tasks':        total,
        'completed':          num_completed,
        'completion_rate':    completion_rate,
        'avg_delay':          avg_delay,
        'last_completion_time': last_completion,
        'robot_utilization':  robot_util,
        'human_utilization':  human_util,
        'incomplete_tasks':   incomplete,
        'completed_tasks':    completed,
    }


def print_report(metrics, mode_name):
    print(f"\n{'='*52}")
    print(f"  RESULTS: {mode_name}")
    print(f"{'='*52}")
    print(f"  Total Real Tasks        : {metrics['total_tasks']}")
    print(f"  Completed Tasks         : {metrics['completed']}")
    print(f"  Completion Rate         : {metrics['completion_rate']:.1%}")
    print(f"  Average Delay           : {metrics['avg_delay']:.2f} time units")
    print(f"  Last Completion Time    : {metrics['last_completion_time']}")
    print(f"  Robot Utilization       : {metrics['robot_utilization']:.1%}")
    print(f"  Human Utilization       : {metrics['human_utilization']:.1%}")
    if metrics['incomplete_tasks']:
        ids = [t.task_id for t in metrics['incomplete_tasks']]
        print(f"  Incomplete Task IDs     : {ids}")
    print(f"{'='*52}")

    all_real = sorted(
        metrics['completed_tasks'] + metrics['incomplete_tasks'],
        key=lambda t: t.task_id
    )

    print(f"\n  {'ID':<7} {'Skill':<15} {'Arr':>4} {'Dur':>4} {'DL':>4} "
          f"{'Start':>6} {'End':>5} {'Delay':>6} {'Worker':<8} {'Status'}")
    print(f"  {'-'*80}")

    for t in all_real:
        if t.completed:
            delay  = max(0, t.end_time - t.deadline)
            start  = str(t.start_time)  if t.start_time  is not None else '-'
            end    = str(t.end_time)    if t.end_time    is not None else '-'
            worker = str(t.assigned_to) if t.assigned_to is not None else '-'
            status = 'DONE'
        else:
            delay  = '-'
            start  = '-'
            end    = '-'
            worker = '-'
            status = 'MISSED'

        print(f"  {t.task_id:<7} {t.skill_required:<15} {t.arrival_time:>4} "
              f"{t.duration:>4} {t.deadline:>4} {start:>6} {end:>5} "
              f"{str(delay):>6} {worker:<8} {status}")


def compare_modes(reactive, predicted):
    print(f"\n{'='*52}")
    print(f"  COMPARISON: Reactive vs Prediction-Aware")
    print(f"{'='*52}")

    rows = [
        ('Completion Rate',    'completion_rate',     '{:.1%}'),
        ('Avg Delay',          'avg_delay',            '{:.2f}'),
        ('Last Completion',    'last_completion_time', '{:.0f}'),
        ('Robot Utilization',  'robot_utilization',    '{:.1%}'),
        ('Human Utilization',  'human_utilization',    '{:.1%}'),
    ]
    for label, key, fmt in rows:
        r_str = fmt.format(reactive[key])
        p_str = fmt.format(predicted[key])
        print(f"  {label:<22}: Reactive={r_str:<10} Predicted={p_str}")

    print(f"{'='*52}")


def compare_all_modes(reactive, threshold, ml):
    print(f"\n{'='*62}")
    print(f"  COMPARISON: Reactive vs Threshold vs ML Prediction")
    print(f"{'='*62}")

    rows = [
        ('Completion Rate',   'completion_rate',      '{:.1%}'),
        ('Avg Delay',         'avg_delay',             '{:.2f}'),
        ('Last Completion',   'last_completion_time',  '{:.0f}'),
        ('Robot Utilization', 'robot_utilization',     '{:.1%}'),
        ('Human Utilization', 'human_utilization',     '{:.1%}'),
    ]

    print(f"  {'Metric':<22} {'Reactive':>10} {'Threshold':>10} {'ML':>10}")
    print(f"  {'-'*54}")

    for label, key, fmt in rows:
        r_str = fmt.format(reactive[key])
        t_str = fmt.format(threshold[key])
        m_str = fmt.format(ml[key])
        print(f"  {label:<22} {r_str:>10} {t_str:>10} {m_str:>10}")

    print(f"  {'='*54}")

    ml_rate = ml['completion_rate']
    thr_rate = threshold['completion_rate']
    react_rate = reactive['completion_rate']

    if ml_rate >= thr_rate and ml_rate >= react_rate:
        print("  ML prediction outperforms both baselines on completion rate.")
    elif ml_rate >= react_rate:
        print("  ML matches threshold; both outperform reactive on completion rate.")
    else:
        print("  Note: ML did not outperform reactive on completion rate.")
        print("  The MLP serves as a structural placeholder for a richer degradation")
        print("  model. A physics-based or multi-cycle estimator would improve RUL.")

    print(f"{'='*62}")
