import csv
import math
import subprocess
from pathlib import Path


MATRIX_SIZES = [10, 50, 100, 200, 500, 1000, 10_000]
PROCESS_COUNTS = [1, 2, 4, 8, 16, 32, 64]
REPEATS = 5
WARMUP_RUNS = 1

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
EXECUTABLE = PROJECT_DIR / ".build/lab-5/Release/mpi_app_5.exe"
RESULTS_FILE = SCRIPT_DIR / "results/raw.csv"


def main():
    if not EXECUTABLE.is_file():
        raise FileNotFoundError(f"Build the Release executable first: {EXECUTABLE}")

    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    with RESULTS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "matrix_size",
            "processes",
            "repeat",
            "sequential_time_seconds",
            "parallel_time_seconds",
            "speedup",
        ])
        file.flush()

        for matrix_size in MATRIX_SIZES:
            # Умножение имеет сложность O(m^3). Для 10000 x 10000
            # оставляем один замер без прогрева, чтобы не повторять долгий расчет.
            repeats = 1 if matrix_size == 10_000 else REPEATS
            warmup_runs = 0 if matrix_size == 10_000 else WARMUP_RUNS

            for processes in PROCESS_COUNTS:
                for iteration in range(1, warmup_runs + repeats + 1):
                    command = [
                        "mpiexec",
                        "-n",
                        str(processes),
                        str(EXECUTABLE),
                        str(matrix_size),
                        "--benchmark",
                    ]

                    try:
                        result = subprocess.run(
                            command,
                            capture_output=True,
                            text=True,
                            check=True,
                        )
                    except subprocess.CalledProcessError as error:
                        raise RuntimeError(
                            f"MPI failed: m={matrix_size}, p={processes}, "
                            f"iteration={iteration}, exit code={error.returncode}\n"
                            f"{error.stdout}\n{error.stderr}"
                        ) from error

                    try:
                        sequential_time, parallel_time = map(float, result.stdout.split())
                    except ValueError as error:
                        raise ValueError(
                            f"Expected two times from the executable, got: {result.stdout!r}"
                        ) from error

                    if not all(
                        math.isfinite(value) and value > 0
                        for value in (sequential_time, parallel_time)
                    ):
                        raise ValueError(
                            f"Times must be finite and positive: {result.stdout!r}"
                        )

                    if iteration <= warmup_runs:
                        print(
                            f"m={matrix_size}, p={processes}, "
                            f"warmup={iteration}/{warmup_runs}"
                        )
                        continue

                    repeat = iteration - warmup_runs
                    speedup = sequential_time / parallel_time
                    writer.writerow([
                        matrix_size,
                        processes,
                        repeat,
                        sequential_time,
                        parallel_time,
                        speedup,
                    ])
                    file.flush()

                    print(
                        f"m={matrix_size}, p={processes}, repeat={repeat}/{repeats}: "
                        f"sequential={sequential_time:.6e} s, "
                        f"parallel={parallel_time:.6e} s, "
                        f"speedup={speedup:.6f}"
                    )


if __name__ == "__main__":
    main()
