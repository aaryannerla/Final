import matplotlib.pyplot as plt
from main import run_simulation
from prediction import RULPredictor


def run_sweep():
    task_counts = list(range(20, 65, 5))

    predictor = RULPredictor()

    reactive_rates  = []
    threshold_rates = []
    ml_rates        = []

    print(f"\n{'='*60}")
    print(f"  Sensitivity Sweep: Task Count vs Completion Rate")
    print(f"{'='*60}")
    print(f"  {'n_tasks':>8} {'Reactive':>10} {'Threshold':>10} {'ML':>10}")
    print(f"  {'-'*44}")

    for n in task_counts:
        r = run_simulation(mode='reactive',   n_tasks=n)
        t = run_simulation(mode='threshold',  n_tasks=n)
        m = run_simulation(mode='ml',         n_tasks=n, predictor=predictor)

        reactive_rates.append(r['completion_rate'])
        threshold_rates.append(t['completion_rate'])
        ml_rates.append(m['completion_rate'])

        print(f"  {n:>8} {r['completion_rate']:>10.1%} "
              f"{t['completion_rate']:>10.1%} {m['completion_rate']:>10.1%}")

    print(f"{'='*60}")

    plt.figure(figsize=(9, 5))
    plt.plot(task_counts, [x * 100 for x in reactive_rates],
             'o-',  label='Reactive',         color='tab:red')
    plt.plot(task_counts, [x * 100 for x in threshold_rates],
             's--', label='Threshold (50%)',  color='tab:orange')
    plt.plot(task_counts, [x * 100 for x in ml_rates],
             '^-',  label='ML Prediction',    color='tab:blue')

    plt.xlabel('Number of Tasks')
    plt.ylabel('Completion Rate (%)')
    plt.title('Sensitivity Sweep: Task Count vs Completion Rate')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('sensitivity_sweep.png', dpi=120)
    plt.close()

    print("  Saved: sensitivity_sweep.png")


if __name__ == '__main__':
    run_sweep()
