import csv
import math
import subprocess
from pathlib import Path


PROCESS_COUNTS = [8, 12]
REPEATS = 30
WARMUP_RUNS = 3

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
EXECUTABLE = PROJECT_DIR / ".build/lab-4/Release/mpi_app_4.exe"
RESULTS_FILE = SCRIPT_DIR / "results/raw.csv"


def main():
    if not EXECUTABLE.is_file():
        raise FileNotFoundError(f"Build the Release executable first: {EXECUTABLE}")

    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    with RESULTS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "processes",
            "repeat",
            "sequential_time_seconds",
            "parallel_time_seconds",
            "speedup",
        ])
        file.flush()

        for processes in PROCESS_COUNTS:
            for iteration in range(1, WARMUP_RUNS + REPEATS + 1):
                command = [
                    "mpiexec",
                    "-n",
                    str(processes),
                    str(EXECUTABLE),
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
                        f"MPI failed: p={processes}, iteration={iteration}, "
                        f"exit code={error.returncode}\n"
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
                    raise ValueError(f"Times must be finite and positive: {result.stdout!r}")

                if iteration <= WARMUP_RUNS:
                    print(f"p={processes}, warmup={iteration}/{WARMUP_RUNS}")
                    continue

                repeat = iteration - WARMUP_RUNS
                speedup = sequential_time / parallel_time
                writer.writerow([
                    processes,
                    repeat,
                    sequential_time,
                    parallel_time,
                    speedup,
                ])
                file.flush()

                print(
                    f"p={processes}, repeat={repeat}/{REPEATS}: "
                    f"sequential={sequential_time:.6e} s, "
                    f"parallel={parallel_time:.6e} s, "
                    f"speedup={speedup:.6f}"
                )


if __name__ == "__main__":
    main()
