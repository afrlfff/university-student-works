from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCRIPT_DIR / "results"
RESULTS_FILE = OUTPUT_DIR / "raw.csv"
METRICS = ["sequential_time_seconds", "parallel_time_seconds", "speedup"]


def save_plot(data, x_column, group_column, metric, filename):
    plt.figure(figsize=(8, 5))

    for value, group in data.groupby(group_column, sort=True):
        group = group.sort_values(x_column)
        prefix = "p" if group_column == "processes" else "m"
        line, = plt.plot(
            group[x_column], group[f"{metric}_median"],
            marker="o", label=f"{prefix} = {value}",
        )
        plt.fill_between(
            group[x_column], group[f"{metric}_q25"], group[f"{metric}_q75"],
            color=line.get_color(), alpha=0.15,
        )

    if metric == "parallel_time_seconds":
        if x_column == "matrix_size":
            # Одна последовательная кривая для сравнения с MPI.
            sequential = data.groupby("matrix_size")["sequential_time_seconds_median"].median()
            plt.plot(
                sequential.index, sequential.values,
                color="black", linestyle="--", marker="o", label="Sequential",
            )
        plt.yscale("log", base=10)
        plt.ylabel("Time [s]")
        plt.title("Execution time")
    else:
        plt.axhline(1, color="black", linestyle="--", linewidth=1)
        plt.ylabel("Speedup")
        plt.title("Speedup")

    ticks = sorted(data[x_column].unique())
    if x_column == "matrix_size":
        plt.xscale("log", base=10)
        plt.xlabel("Matrix size")
    else:
        plt.xscale("log", base=2)
        plt.xlabel("Processes")
    plt.xticks(ticks, [str(value) for value in ticks])
    plt.grid(True, which="major", alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / filename, dpi=200)
    plt.close()


def save_table(df, summary):
    # Таблица для отчета: размер, последовательное время, время и ускорение при каждом p.
    table = df.groupby("matrix_size")["sequential_time_seconds"].median().to_frame()

    for processes, group in summary.groupby("processes", sort=True):
        group = group.set_index("matrix_size")
        table[f"p{processes}_time_seconds"] = group["parallel_time_seconds_median"]
        table[f"p{processes}_speedup"] = group["speedup_median"]

    table.to_csv(OUTPUT_DIR / "table.csv", index=True)


def main():
    df = pd.read_csv(RESULTS_FILE)
    if df.empty:
        raise ValueError("No measurements in raw.csv. Run benchmark.py first.")

    # Ускорение рассчитывается по двум временам из одного и того же запуска.
    df["speedup"] = df["sequential_time_seconds"] / df["parallel_time_seconds"]
    grouped = df.groupby(["matrix_size", "processes"], sort=True)
    summary = grouped.size().rename("runs").to_frame()

    for metric in METRICS:
        statistics = grouped[metric].agg(["mean", "median"])
        statistics["q25"] = grouped[metric].quantile(0.25)
        statistics["q75"] = grouped[metric].quantile(0.75)
        summary = summary.join(statistics.add_prefix(f"{metric}_"))

    summary = summary.reset_index()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUTPUT_DIR / "summary.csv", index=False)
    save_table(df, summary)

    # Линии показывают медианы, полупрозрачные области — диапазон 25–75%.
    save_plot(
        summary, "matrix_size", "processes", "parallel_time_seconds", "time_by_size.png",
    )
    save_plot(
        summary, "processes", "matrix_size", "parallel_time_seconds", "time_by_processes.png",
    )
    save_plot(
        summary, "matrix_size", "processes", "speedup", "speedup_by_size.png",
    )
    save_plot(
        summary, "processes", "matrix_size", "speedup", "speedup_by_processes.png",
    )


if __name__ == "__main__":
    main()
