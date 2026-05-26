import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from tasks import Task
from dataset import load_rul_dataset
from battery import TICK_DURATION

RUL_THRESHOLD = 350
PRED_PRIORITY = 2
PRED_SLACK = 8


class RULPredictor:

    def __init__(self):
        self.model = None
        self.scaler = None
        self.metrics = {}
        self._train()

    def _train(self):
        X, y = load_rul_dataset()

        X_tr, X_tmp, y_tr, y_tmp = train_test_split(X, y, test_size=0.30, random_state=42)
        X_val, X_test, y_val, y_test = train_test_split(X_tmp, y_tmp, test_size=0.50, random_state=42)

        scaler_eval = StandardScaler()
        X_tr_sc = scaler_eval.fit_transform(X_tr)

        model_eval = MLPRegressor(
            hidden_layer_sizes=(32, 16),
            solver='lbfgs',
            max_iter=5000,
            random_state=42,
        )
        model_eval.fit(X_tr_sc, y_tr)

        val_pred = model_eval.predict(scaler_eval.transform(X_val))
        test_pred = model_eval.predict(scaler_eval.transform(X_test))

        self.metrics = {
            'val_mae':    mean_absolute_error(y_val, val_pred),
            'val_rmse':   mean_squared_error(y_val, val_pred) ** 0.5,
            'val_r2':     r2_score(y_val, val_pred),
            'test_mae':   mean_absolute_error(y_test, test_pred),
            'test_rmse':  mean_squared_error(y_test, test_pred) ** 0.5,
            'test_r2':    r2_score(y_test, test_pred),
            'train_size': len(X_tr),
            'val_size':   len(X_val),
            'test_size':  len(X_test),
        }

        self.scaler = StandardScaler()
        X_sc = self.scaler.fit_transform(X)
        self.model = MLPRegressor(
            hidden_layer_sizes=(32, 16),
            solver='lbfgs',
            max_iter=5000,
            random_state=42,
        )
        self.model.fit(X_sc, y)

    def predict_rul(self, usage_time, battery_level, task_load):
        X = np.array([[usage_time, battery_level, task_load]])
        X_sc = self.scaler.transform(X)
        rul = float(self.model.predict(X_sc)[0])
        return max(0.0, rul)

    def print_metrics(self):
        m = self.metrics
        print(f"\n  MLP Model Evaluation  "
              f"({m['train_size']} train / {m['val_size']} val / {m['test_size']} test)")
        print(f"  {'':20} {'MAE (s)':>9} {'RMSE (s)':>9} {'R2':>7}")
        print(f"  {'Validation set':20} {m['val_mae']:>9.1f} {m['val_rmse']:>9.1f} {m['val_r2']:>7.3f}")
        print(f"  {'Test set':20} {m['test_mae']:>9.1f} {m['test_rmse']:>9.1f} {m['test_r2']:>7.3f}")
        if m['test_r2'] < 0.75:
            print(f"\n  Note: R2={m['test_r2']:.3f} — limited by the short telemetry window (~290 s).")
            print(f"  The MLP serves as a structural placeholder for a richer degradation model.")
            print(f"  A physics-based estimator would require multi-cycle discharge data.")


def generate_predicted_tasks(robots, predictor, current_time, existing_task_ids,
                             pending_tasks=None):
    skip_robots = set()
    if pending_tasks:
        for t in pending_tasks:
            if t.is_predicted and not t.completed:
                parts = t.task_id.split('_')
                if len(parts) >= 2:
                    skip_robots.add(parts[1])
    for robot in robots:
        ct = robot.current_task
        if ct is not None and ct.is_predicted and not ct.completed:
            parts = ct.task_id.split('_')
            if len(parts) >= 2:
                skip_robots.add(parts[1])

    predicted = []

    for robot in robots:
        rul = predictor.predict_rul(
            robot.usage_time,
            robot.battery,
            1.0 if robot.is_busy else 0.0,
        )

        robot.predicted_rul = rul
        robot.at_risk = (rul < RUL_THRESHOLD)

        if robot.at_risk and robot.robot_id not in skip_robots:
            pid = f"PRED_{robot.robot_id}_t{current_time}"
            if pid in existing_task_ids:
                continue

            duration = 4
            rul_ticks = int(rul / TICK_DURATION)
            raw_deadline = current_time + rul_ticks + PRED_SLACK
            deadline = max(raw_deadline, current_time + duration + 3)

            pred_task = Task(
                task_id=pid,
                skill_required=robot.skills[0],
                duration=duration,
                deadline=deadline,
                priority=PRED_PRIORITY,
                arrival_time=current_time,
                is_predicted=True,
            )
            predicted.append(pred_task)

    return predicted
