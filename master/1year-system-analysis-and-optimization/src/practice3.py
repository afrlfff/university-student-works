"""
Практическая работа №3, вариант №7.

λ = 1/50, мест в очереди m = 2, вместимость системы — 3 заявки.
m выбрано округлением вверх максимальной средней очереди 1.242 из работы №2.
Для каждого режима: 10 независимых повторов, ДИ 95% по Стьюденту.
N — число поступлений; все принятые заявки дообслуживаются.

QM — максимум очереди; QA — средняя очередь; QZ — число без ожидания.
QT — ожидание среди принятых; QX — ожидание среди ожидавших.
FR — доля занятого времени; FT — среднее обслуживание принятых.
REJECTED — число отказов; P_REF — доля отказов среди всех поступлений.
ДИ оценивают средние характеристики по повторам, включая QM и счётчики.

Теория стационарная; моделирование начинается с пустой системы.
Для QT используется λ_пр = λ(1 − p_отк).
Для неэкспоненциального обслуживания QA, QT, QX, QZ, FR и отказы
сравниваются с приближением; FT задано законом обслуживания точно.
"""

from collections import deque
import csv
from pathlib import Path

import numpy as np

LAMBDA = 1 / 50
RHO_VALUES = (0.50, 0.65)
SAMPLE_SIZES = (2000, 50000)
QUEUE_CAPACITY = 2
EXPERIMENTS = 10
SEED = 42
T_STUDENT = 2.262  # Доверительная вероятность 0.95, 9 степеней свободы.

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output/practice3"
METRICS = ("QM", "QA", "QZ", "QT", "QX", "FR", "FT", "REJECTED", "P_REF")


class Distribution:
    UNIFORM = 0
    EXPONENTIAL = 1
    TRIANGULAR = 2


NAMES = ["Равномерное", "Экспоненциальное", "Треугольное"]
VARIATIONS = [1 / 3, 1, 1 / 2]


def generate_uniform(rng, n, mean):
    return 2 * mean * rng.random(n)


def generate_exponential(rng, n, mean):
    u = rng.random(n)
    return -mean * np.log1p(-u)


def generate_triangular(rng, n, mean):
    u = rng.random(n)
    return 3 * mean * (1 - np.sqrt(1 - u))


def generate_service_times(distribution, rng, n, mean):
    generators = {
        Distribution.UNIFORM: generate_uniform,
        Distribution.EXPONENTIAL: generate_exponential,
        Distribution.TRIANGULAR: generate_triangular,
    }
    return generators[distribution](rng, n, mean)


def simulate(distribution, rng, rho, n):
    arrivals = np.cumsum(generate_exponential(rng, n, 1 / LAMBDA))
    service = generate_service_times(distribution, rng, n, rho / LAMBDA)
    completions = deque()
    waits = []
    accepted_service = []
    rejected = 0
    queue_max = 0

    # Моменты завершения принятых заявок хранятся в порядке FIFO.
    for arrival, duration in zip(arrivals, service):
        while completions and completions[0] <= arrival:
            completions.popleft()

        if len(completions) == QUEUE_CAPACITY + 1:
            rejected += 1
            continue

        start = max(arrival, completions[-1]) if completions else arrival
        completions.append(start + duration)
        waits.append(start - arrival)
        accepted_service.append(duration)
        queue_max = max(queue_max, len(completions) - 1)

    # Время наблюдения включает простой до первого поступления и дообслуживание.
    end_time = max(arrivals[-1], completions[-1] if completions else 0.0)
    waits = np.array(waits)
    accepted_service = np.array(accepted_service)
    positive_waits = waits[waits > 0]
    stats = {
        "QM": queue_max,
        "QA": waits.sum() / end_time,
        "QZ": int(np.count_nonzero(waits == 0)),
        "QT": waits.mean(),
        "QX": positive_waits.mean() if len(positive_waits) else np.nan,
        "FR": accepted_service.sum() / end_time,
        "FT": accepted_service.mean(),
        "REJECTED": rejected,
        "P_REF": rejected / n,
    }
    return stats


def calculate_theory(distribution, rho, n):
    m = QUEUE_CAPACITY
    p_empty = (1 - rho) / (1 - rho ** (m + 2))
    p_refusal = p_empty * rho ** (m + 1)
    accepted_rate = LAMBDA * (1 - p_refusal)
    queue_mean = (
        rho**2 * (1 - rho**m * (m - m * rho + 1))
        * (1 + VARIATIONS[distribution])
        / (2 * (1 - rho ** (m + 2)) * (1 - rho))
    )
    wait_mean = queue_mean / accepted_rate
    p_wait_accepted = (1 - p_empty - p_refusal) / (1 - p_refusal)
    return {
        "QA": queue_mean,
        "QZ": n * p_empty,
        "QT": wait_mean,
        "QX": wait_mean / p_wait_accepted,
        "FR": rho * (1 - p_refusal),
        "FT": rho / LAMBDA,
        "REJECTED": n * p_refusal,
        "P_REF": p_refusal,
    }


def summarize_runs(runs, theory):
    rows = []
    for metric in METRICS:
        values = np.array([run[metric] for run in runs])
        mean = values.mean()
        std = values.std(ddof=1)
        half_width = T_STUDENT * std / np.sqrt(EXPERIMENTS)
        lower, upper = mean - half_width, mean + half_width
        theoretical = theory.get(metric)
        inside = None if theoretical is None else lower <= theoretical <= upper
        rows.append({
            "metric": metric,
            "mean": mean,
            "std": std,
            "ci_lower": lower,
            "ci_upper": upper,
            "theory": theoretical,
            "theory_in_ci": inside,
        })
    return rows


def print_results(distribution, rho, n, runs, summary):
    print(f"\n{NAMES[distribution]} обслуживание, ρ = {rho:.2f}, N = {n}")
    print(f"{'Опыт':>5} {'QM':>3} {'QA':>8} {'QZ':>7} {'QT':>9} "
          f"{'QX':>9} {'FR':>8} {'FT':>9} {'Отказы':>7} {'p_отк':>8}")
    for experiment, run in enumerate(runs, start=1):
        print(f"{experiment:5d} {run['QM']:3d} {run['QA']:8.3f} {run['QZ']:7d} "
              f"{run['QT']:9.3f} {run['QX']:9.3f} {run['FR']:8.3f} "
              f"{run['FT']:9.3f} {run['REJECTED']:7d} {run['P_REF']:8.4f}")

    exact = distribution == Distribution.EXPONENTIAL
    print("\nТеория: " + ("M/M/1/3, стационарные значения." if exact else
                           "приближение по формулам пособия для M/G/1/3."))
    print(f"{'Показатель':>10} {'Среднее':>11} {'СКО':>11} "
          f"{'ДИ 95%':>25} {'Теория':>11} {'В ДИ':>6}")
    for row in summary:
        interval = f"[{row['ci_lower']:.4f}; {row['ci_upper']:.4f}]"
        theoretical = "—" if row["theory"] is None else f"{row['theory']:.4f}"
        inside = "—" if row["theory_in_ci"] is None else (
            "да" if row["theory_in_ci"] else "нет"
        )
        print(f"{row['metric']:>10} {row['mean']:11.4f} {row['std']:11.4f} "
              f"{interval:>25} {theoretical:>11} {inside:>6}")


def run_experiments():
    distributions = (Distribution.UNIFORM, Distribution.EXPONENTIAL, Distribution.TRIANGULAR)
    total_runs = len(distributions) * len(RHO_VALUES) * len(SAMPLE_SIZES) * EXPERIMENTS
    seeds = iter(np.random.SeedSequence(SEED).spawn(total_runs))
    run_rows = []
    summary_rows = []

    for distribution in distributions:
        for rho in RHO_VALUES:
            for n in SAMPLE_SIZES:
                theory = calculate_theory(distribution, rho, n)
                runs = []
                for experiment in range(1, EXPERIMENTS + 1):
                    rng = np.random.default_rng(next(seeds))
                    stats = simulate(distribution, rng, rho, n)
                    runs.append(stats)
                    run_rows.append({
                        "distribution": NAMES[distribution],
                        "rho": rho,
                        "n": n,
                        "m": QUEUE_CAPACITY,
                        "experiment": experiment,
                        "accepted": n - stats["REJECTED"],
                        **stats,
                    })

                summary = summarize_runs(runs, theory)
                print_results(distribution, rho, n, runs, summary)
                for row in summary:
                    summary_rows.append({
                        "distribution": NAMES[distribution],
                        "rho": rho,
                        "n": n,
                        "m": QUEUE_CAPACITY,
                        "theory_approximate": distribution != Distribution.EXPONENTIAL,
                        **row,
                    })
    return run_rows, summary_rows


def save_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), delimiter=";")
        writer.writeheader()
        writer.writerows(rows)


def main():
    run_rows, summary_rows = run_experiments()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    save_csv(OUTPUT_DIR / "runs.csv", run_rows)
    save_csv(OUTPUT_DIR / "summary.csv", summary_rows)
    print(f"\nРезультаты сохранены: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
