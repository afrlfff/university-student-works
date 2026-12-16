from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCRIPT_DIR / "results"
RESULTS_FILE = OUTPUT_DIR / "raw.csv"
METRICS = ["sequential_time_seconds", "parallel_time_seconds", "speedup"]


def save_time_plot(data):
    plt.figure(figsize=(6, 4))

    for metric, label in [
        ("sequential_time_seconds", "Sequential"),
        ("parallel_time_seconds", "MPI"),
    ]:
        # CSV stores seconds; microseconds make these short times easier to read.
        median = data[f"{metric}_median"] * 1_000_000
        lower = data[f"{metric}_q25"] * 1_000_000
        upper = data[f"{metric}_q75"] * 1_000_000
        line, = plt.plot(data["processes"], median, marker="o", label=label)
        plt.fill_between(
            data["processes"], lower, upper,
            color=line.get_color(), alpha=0.2,
        )

    plt.yscale("log", base=10)
    plt.xlabel("Number of MPI processes")
    plt.ylabel("Time [mсs]")
    plt.title("Time and 25-75% range (Sequential VS MPI)")
    plt.xticks(
        data["processes"],
        [f"{p}  " for p in data["processes"]],
    )
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "time.png", dpi=200)
    plt.close()


def save_speedup_plot(data):
    plt.figure(figsize=(6, 4))
    # Ratios are calculated for matching data within each individual run.
    plt.plot(
        data["processes"], data["speedup_median"],
        marker="o", label="Median T_seq / T_MPI",
    )
    plt.axhline(1, color="red", linestyle="--", label="Equal execution time")
    plt.yscale("log", base=10)
    plt.xlabel("Number of MPI processes")
    plt.ylabel("Speedup")
    plt.title("Speedup (Sequential VS MPI)")
    plt.xticks(
        data["processes"],
        [f"{p}" for p in data["processes"]],
    )
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "speedup.png", dpi=200)
    plt.close()


def main():
    df = pd.read_csv(RESULTS_FILE)
    if df.empty:
        raise ValueError("No measurements in raw.csv. Run benchmark.py first.")

    # Keep the sequential baseline paired with the MPI time from the same run.
    df["speedup"] = df["sequential_time_seconds"] / df["parallel_time_seconds"]
    grouped = df.groupby("processes", sort=True)
    summary = grouped.size().rename("runs").to_frame()

    for metric in METRICS:
        statistics = grouped[metric].agg(["mean", "median"])
        statistics["q25"] = grouped[metric].quantile(0.25)
        statistics["q75"] = grouped[metric].quantile(0.75)
        summary = summary.join(statistics.add_prefix(f"{metric}_"))

    summary = summary.reset_index()
    summary["column_products"] = summary["processes"] // 2
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUTPUT_DIR / "summary.csv", index=False)
    save_time_plot(summary)
    save_speedup_plot(summary)


if __name__ == "__main__":
    main()
