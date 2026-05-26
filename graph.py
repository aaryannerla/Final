import matplotlib.pyplot as plt
from main import run_simulation
from prediction import RULPredictor


def main():
    predictor = RULPredictor()

    reactive_m   = run_simulation(mode='reactive')
    threshold_m  = run_simulation(mode='threshold')
    ml_m         = run_simulation(mode='ml', predictor=predictor)

    labels  = ["Reactive", "Threshold", "ML Prediction"]
    colors  = ["tab:red", "tab:orange", "tab:blue"]

    def vals(key, scale=1):
        return [reactive_m[key] * scale, threshold_m[key] * scale, ml_m[key] * scale]

    fig, ax = plt.subplots()
    ax.bar(labels, vals('completion_rate', 100), color=colors)
    ax.set_title("Completion Rate by Scheduling Mode")
    ax.set_xlabel("Mode")
    ax.set_ylabel("Completion Rate (%)")
    plt.tight_layout()
    plt.savefig("completion_rate.png")
    plt.close()

    fig, ax = plt.subplots()
    ax.bar(labels, vals('avg_delay'), color=colors)
    ax.set_title("Average Delay by Scheduling Mode")
    ax.set_xlabel("Mode")
    ax.set_ylabel("Average Delay (time units)")
    plt.tight_layout()
    plt.savefig("average_delay.png")
    plt.close()

    fig, ax = plt.subplots()
    ax.bar(labels, vals('robot_utilization', 100), color=colors)
    ax.set_title("Robot Utilization by Scheduling Mode")
    ax.set_xlabel("Mode")
    ax.set_ylabel("Robot Utilization (%)")
    plt.tight_layout()
    plt.savefig("robot_utilization.png")
    plt.close()

    fig, ax = plt.subplots()
    ax.bar(labels, vals('human_utilization', 100), color=colors)
    ax.set_title("Human Utilization by Scheduling Mode")
    ax.set_xlabel("Mode")
    ax.set_ylabel("Human Utilization (%)")
    plt.tight_layout()
    plt.savefig("human_utilization.png")
    plt.close()

    print("Graphs saved: completion_rate.png, average_delay.png, "
          "robot_utilization.png, human_utilization.png")


if __name__ == "__main__":
    main()
