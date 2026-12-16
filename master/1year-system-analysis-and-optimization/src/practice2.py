from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

LAMBDA = 1 / 50
RHO_VALUES = (0.50, 0.65)
SAMPLE_SIZES = (2000, 50000)
SEED = 42

TRANSIENT_SIZES = (500, 2000, 5000, 10000, 20000, 50000, 100000)
TRANSIENT_TOTAL = 1000000
TOLERANCE = 0.05
EXPERIMENTS = 10
T_STUDENT = 2.262  # вероятность 0.95, 9 степеней свободы
WAITING_STEP = 25
WAITING_BINS = 8

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output/practice2"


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
    starts = np.empty(n)
    free_at = 0.0

    for i in range(n):
        starts[i] = max(arrivals[i], free_at)
        free_at = starts[i] + service[i]

    waits = starts - arrivals
    positive_waits = waits[waits > 0]
    started = np.searchsorted(starts, arrivals, side="right")
    queue_lengths = np.arange(1, n + 1) - started

    # Сумма ожиданий равна площади под графиком длины очереди.
    stats = {
        "QM": int(queue_lengths.max()),
        "QA": waits.sum() / free_at,
        "QZ": int(np.count_nonzero(waits == 0)),
        "QT": waits.mean(),
        "QX": positive_waits.mean() if len(positive_waits) else np.nan,
        "FR": service.sum() / free_at,
        "FT": service.mean(),
    }
    return stats, waits


def calculate_theory(distribution, rho):
    queue_mean = rho**2 * (1 + VARIATIONS[distribution]) / (2 * (1 - rho))
    wait_mean = queue_mean / LAMBDA
    return {
        "QA": queue_mean,
        "QT": wait_mean,
        "QX": wait_mean / rho,
        "FR": rho,
        "FT": rho / LAMBDA,
    }


def print_header():
    print(f"{'N':>8} {'QM':>5} {'QA':>8} {'QZ':>8} "
          f"{'QT':>9} {'QX':>9} {'FR':>8} {'FT':>9}")


def run_main_experiments(distributions, rng):
    all_waits = {}
    for distribution in distributions:
        for rho in RHO_VALUES:
            theory = calculate_theory(distribution, rho)
            print(f"\n{NAMES[distribution]} обслуживание, ρ = {rho:.2f}")
            print_header()

            for n in SAMPLE_SIZES:
                stats, waits = simulate(distribution, rng, rho, n)
                print(f"{n:8d} {stats['QM']:5d} {stats['QA']:8.3f} {stats['QZ']:8d} "
                      f"{stats['QT']:9.3f} {stats['QX']:9.3f} "
                      f"{stats['FR']:8.3f} {stats['FT']:9.3f}")
                if n == max(SAMPLE_SIZES):
                    all_waits[distribution, rho] = waits

            print(f"{'Теория':>8} {'—':>5} {theory['QA']:8.3f} {'—':>8} "
                  f"{theory['QT']:9.3f} {theory['QX']:9.3f} "
                  f"{theory['FR']:8.3f} {theory['FT']:9.3f}")
            print("QZ ≈ N(1 − ρ): " + ", ".join(
                f"N={n}: {n * (1 - rho):.0f}" for n in SAMPLE_SIZES
            ))
    return all_waits


def show_waiting_distribution(distributions, all_waits):
    edges = np.arange(WAITING_BINS + 1) * WAITING_STEP
    table_edges = np.append(edges, np.inf)
    labels = ["= 0", f"(0; {edges[1]})"]
    labels += [f"[{edges[i]}; {edges[i + 1]})" for i in range(1, WAITING_BINS)]
    labels += [f"≥ {edges[-1]}"]
    fig, axes = plt.subplots(len(RHO_VALUES), len(distributions), figsize=(15, 8))

    for i, rho in enumerate(RHO_VALUES):
        print(f"\nКоличество заявок по времени ожидания, ρ = {rho:.2f}, "
              f"N = {max(SAMPLE_SIZES)}")
        print(f"{'Ожидание':>14}" + "".join(f"{NAMES[d]:>20}" for d in distributions))
        columns = []

        for j, distribution in enumerate(distributions):
            waits = all_waits[distribution, rho]
            zeros = int(np.count_nonzero(waits == 0))
            counts, _ = np.histogram(waits[waits > 0], bins=table_edges)
            columns.append([zeros] + counts.tolist())

            ax = axes[i, j]
            ax.bar(np.arange(len(counts)), counts, color="#a9c7e8", edgecolor="#415e7c")
            tick_labels = [str(edge) for edge in edges[:-1]] + [f"≥{edges[-1]}"]
            ax.set_xticks(np.arange(len(counts)), tick_labels, rotation=45)
            ax.set_title(f"{NAMES[distribution]}, ρ = {rho:.2f}\nБез ожидания: {zeros}")
            ax.set_xlabel("Левая граница интервала ожидания")
            ax.set_ylabel("Количество заявок")
            ax.grid(axis="y", alpha=0.2)

        for label, counts in zip(labels, zip(*columns)):
            print(f"{label:>14}" + "".join(f"{count:20d}" for count in counts))

    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "waiting.png", dpi=160, bbox_inches="tight")


def study_transient(distributions, rng):
    fig, axes = plt.subplots(1, len(RHO_VALUES), figsize=(12, 4.5), sharey=True)
    print("\nПриближённая оценка переходного процесса: среднее QT / теория")
    print(f"{'Обслуживание':>20} {'ρ':>6}" + "".join(
        f"{n:>10}" for n in TRANSIENT_SIZES
    ) + f"{'N_пер':>14}")

    for ax, rho in zip(axes, RHO_VALUES):
        for distribution, marker in zip(distributions, ["o", "s", "^"]):
            theory_wait = calculate_theory(distribution, rho)["QT"]
            ratios = []
            for n in TRANSIENT_SIZES:
                repetitions = max(1, TRANSIENT_TOTAL // n)
                values = [simulate(distribution, rng, rho, n)[0]["QT"]
                          for _ in range(repetitions)]
                ratios.append(np.mean(values) / theory_wait)

            # Условная оценка: все оставшиеся точки лежат в пределах 5% от теории.
            transition_n = None
            for i, n in enumerate(TRANSIENT_SIZES):
                if all(abs(ratio - 1) < TOLERANCE for ratio in ratios[i:]):
                    transition_n = n
                    break

            estimate = str(transition_n) if transition_n is not None else "не определено"
            print(f"{NAMES[distribution]:>20} {rho:6.2f}" + "".join(
                f"{ratio:10.3f}" for ratio in ratios
            ) + f"{estimate:>14}")
            ax.plot(TRANSIENT_SIZES, ratios, marker=marker, label=NAMES[distribution])

        ax.axhline(1, color="#c43e43", linestyle="--", label="Теория")
        ax.axhspan(1 - TOLERANCE, 1 + TOLERANCE, color="#a9c7e8", alpha=0.3)
        ax.set_xscale("log")
        ax.set_title(f"ρ = {rho:.2f}")
        ax.set_xlabel("Количество заявок N")
        ax.grid(alpha=0.2)
        ax.legend(fontsize=9)

    axes[0].set_ylabel("Среднее время ожидания / теория")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "transient.png", dpi=160, bbox_inches="tight")
    print("N_пер — приближённая оценка по выбранным N и допуску 5%,")
    print("а не точный момент окончания переходного процесса.")


def run_repeated_experiments(rng):
    distribution = Distribution.EXPONENTIAL
    n = max(SAMPLE_SIZES)
    for rho in RHO_VALUES:
        theory = calculate_theory(distribution, rho)
        runs = [simulate(distribution, rng, rho, n)[0] for _ in range(EXPERIMENTS)]
        print(f"\n10 экспериментов: экспоненциальное обслуживание, ρ = {rho:.2f}, N = {n}")
        print("QT по опытам: " + ", ".join(f"{run['QT']:.3f}" for run in runs))
        print(f"{'Показатель':>10} {'Среднее':>10} {'СКО':>10} "
              f"{'ДИ 0.95':>23} {'Теория':>10} {'В интервале':>12}")

        for metric in ("QA", "QT", "QX", "FR", "FT"):
            values = np.array([run[metric] for run in runs])
            mean = values.mean()
            std = values.std(ddof=1)
            half_width = T_STUDENT * std / np.sqrt(EXPERIMENTS)
            lower, upper = mean - half_width, mean + half_width
            inside = "да" if lower <= theory[metric] <= upper else "нет"
            interval = f"[{lower:.3f}; {upper:.3f}]"
            print(f"{metric:>10} {mean:10.3f} {std:10.3f} {interval:>23} "
                  f"{theory[metric]:10.3f} {inside:>12}")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    distributions = [Distribution.UNIFORM, Distribution.EXPONENTIAL, Distribution.TRIANGULAR]
    rng = np.random.default_rng(SEED)

    waits = run_main_experiments(distributions, rng)
    show_waiting_distribution(distributions, waits)
    study_transient(distributions, rng)
    run_repeated_experiments(rng)

    print(f"\nГрафики сохранены: {OUTPUT_DIR}")
    plt.show()


if __name__ == "__main__":
    main()
