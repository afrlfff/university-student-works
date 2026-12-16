#include <mpi.h>
#include <iostream>
#include <iomanip>
#include <vector>
#include <string>
#include <limits>
#include <random>
#include <algorithm>


template <typename T>
void printMatrix(const std::vector<T>& matrix, int m)
{
    for (int i = 0; i < m; ++i) {
        for (int j = 0; j < m; ++j) {
            std::cout << matrix[i * m + j] << ' ';
        }
        std::cout << '\n';
    }
}


int main(int argc, char* argv[])
{
    MPI_Init(&argc, &argv);

    int rank = 0;
    int size = 0;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    int m = 0;
    bool isBenchmark = (argc == 3 && std::string(argv[2]) == "--benchmark");
    std::string errorMessage;

    // Проверка аргументов командной строки.

    if (argc < 2 || argc > 3 || (argc == 3 && !isBenchmark)) {
        errorMessage = "Incorrect arguments. Usage: program.exe <matrix-size> [--benchmark]";
    } else {
        try {
            size_t end = 0;
            m = std::stoi(argv[1], &end);
            if (argv[1][end] != '\0' || m <= 0) {
                errorMessage = "Matrix size must be a positive integer.";
            } else if (m > std::numeric_limits<int>::max() / m) {
                errorMessage = "Matrix is too large for MPI counts of type int.";
            }
        } catch (const std::exception&) {
            errorMessage = "Matrix size must be a positive integer.";
        }
    }

    if (!errorMessage.empty()) {
        if (rank == 0) {
            std::cerr << errorMessage << '\n';
        }
        MPI_Finalize();
        return 1;
    }

    std::vector<int> a, b;
    std::vector<long long> c, sequentialC;
    int inputValid = 1;

    // Создание матриц A и B (только на процессе 0).

    if (rank == 0) {
        a.resize(m * m);
        b.resize(m * m);
        c.resize(m * m);
        sequentialC.resize(m * m);

        if (isBenchmark) {
            std::mt19937 generator(42);
            std::uniform_int_distribution<int> values(0, 9);
            for (int i = 0; i < m * m; ++i) {
                a[i] = values(generator);
                b[i] = values(generator);
            }
        } else {
            std::cout << "Enter matrix A row by row (" << m << " x " << m << "):\n";
            for (int i = 0; i < m * m; ++i) {
                if (!(std::cin >> a[i])) {
                    inputValid = 0;
                    break;
                }
            }

            if (inputValid) {
                std::cout << "Enter matrix B row by row (" << m << " x " << m << "):\n";
                for (int i = 0; i < m * m; ++i) {
                    if (!(std::cin >> b[i])) {
                        inputValid = 0;
                        break;
                    }
                }
            }
        }
    }

    // Проверка корректности ввода

    MPI_Bcast(&inputValid, 1, MPI_INT, 0, MPI_COMM_WORLD);
    if (!inputValid) {
        if (rank == 0) {
            std::cerr << "Each matrix must contain m * m integers.\n";
        }
        MPI_Finalize();
        return 1;
    }

    // Последовательное умножение на одном процессе.
    
    double sequentialTime = 0.0;
    if (rank == 0) {
        double start = MPI_Wtime();
        for (int i = 0; i < m; ++i) {
            for (int j = 0; j < m; ++j) {
                long long sum = 0;
                for (int k = 0; k < m; ++k) {
                    sum += static_cast<long long>(a[i * m + k]) * b[k * m + j];
                }
                sequentialC[i * m + j] = sum;
            }
        }
        sequentialTime = MPI_Wtime() - start;
    }

    // Создание кольцевой топологии для обмена полосами B.

    int dims[1] = {size};
    int periods[1] = {1};
    MPI_Comm ringComm;
    MPI_Cart_create(MPI_COMM_WORLD, 1, dims, periods, 0, &ringComm);

    int source = 0;
    int destination = 0;
    MPI_Cart_shift(ringComm, 0, -1, &source, &destination);

    // Первые m % size процессов получают на одну строку/столбец больше.
    
    std::vector<int> stripeSizes(size);
    std::vector<int> offsets(size);
    std::vector<int> counts(size);
    std::vector<int> displacements(size);
    int offset = 0;
    for (int p = 0; p < size; ++p) {
        stripeSizes[p] = m / size + (p < m % size ? 1 : 0);
        offsets[p] = offset;
        counts[p] = stripeSizes[p] * m;
        displacements[p] = offset * m;
        offset += stripeSizes[p];
    }

    int localRows = stripeSizes[rank];
    int maxColumns = m / size + (m % size != 0 ? 1 : 0);

    // Создаем локальные буферы для полос A и B, а также для результата C
    // Процесс 0 дополнительно создает буфер для раздачи полос матрицы B.

    std::vector<int> localA(std::max(1, localRows * m));
    std::vector<int> localB(maxColumns * m);
    std::vector<int> nextB(maxColumns * m);
    std::vector<long long> localC(std::max(1, localRows * m));
    std::vector<int> packedB;
    if (rank == 0) {
        packedB.resize(m * m);
    }

    // Синхронизация

    MPI_Barrier(ringComm);
    double parallelStart = MPI_Wtime();

    // Процесс 0 упаковывает полосы матрицы B в один буфер для раздачи.

    if (rank == 0) {
        for (int p = 0; p < size; ++p) {
            int columns = stripeSizes[p];
            for (int i = 0; i < m; ++i) {
                for (int j = 0; j < columns; ++j) {
                    packedB[displacements[p] + i * columns + j] =
                        b[i * m + offsets[p] + j];
                }
            }
        }
    }

    // Раздача полос матриц A и B всем процессам.
    
    MPI_Scatterv(a.data(), counts.data(), displacements.data(), MPI_INT,
                 localA.data(), counts[rank], MPI_INT, 0, ringComm);
    MPI_Scatterv(packedB.data(), counts.data(), displacements.data(), MPI_INT,
                 localB.data(), counts[rank], MPI_INT, 0, ringComm);

    // Каждый процесс вычисляет свои строки C
    // полоса A остается на месте, полосы B последовательно обходят кольцо.

    int owner = rank;
    for (int step = 0; step < size; ++step) {
        int columns = stripeSizes[owner];
        int firstColumn = offsets[owner];

        for (int i = 0; i < localRows; ++i) {
            for (int j = 0; j < columns; ++j) {
                long long sum = 0;
                for (int k = 0; k < m; ++k) {
                    sum += static_cast<long long>(localA[i * m + k]) * localB[k * columns + j];
                }
                localC[i * m + firstColumn + j] = sum;
            }
        }

        // После последнего вычисления обмен уже не нужен (всего size - 1 обменов).
        if (step < size - 1) {
            int nextOwner = (owner + 1) % size;
            MPI_Sendrecv(localB.data(), counts[owner], MPI_INT, destination, 0,
                         nextB.data(), counts[nextOwner], MPI_INT, source, 0,
                         ringComm, MPI_STATUS_IGNORE);
            localB.swap(nextB);
            owner = nextOwner;
        }
    }

    // Сбор результатов на процессе 0 и измерение времени выполнения.

    MPI_Gatherv(localC.data(), counts[rank], MPI_LONG_LONG_INT,
                c.data(), counts.data(), displacements.data(), MPI_LONG_LONG_INT, 0, ringComm);

    double elapsed = MPI_Wtime() - parallelStart;
    double parallelTime = 0.0;
    MPI_Reduce(&elapsed, &parallelTime, 1, MPI_DOUBLE, MPI_MAX, 0, ringComm);

    // Проверка корректности результатов и вывод времени выполнения.
    
    int resultValid = 1;
    if (rank == 0) {
        resultValid = (c == sequentialC);
        if (!resultValid) {
            std::cerr << "Error: parallel and sequential results differ.\n";
        } else if (isBenchmark) {
            std::cout << std::setprecision(12) << sequentialTime << ' ' << parallelTime << '\n';
        } else {
            std::cout << "\nMatrix A:\n";
            printMatrix(a, m);
            std::cout << "\nMatrix B:\n";
            printMatrix(b, m);
            std::cout << "\nMatrix C = A * B:\n";
            printMatrix(c, m);

            double speedup = parallelTime > 0.0 ? sequentialTime / parallelTime : 0.0;
            std::cout << std::endl
                      << std::setprecision(8)
                      << "Sequential time: " << sequentialTime << " s\n"
                      << "Parallel time: " << parallelTime << " s\n"
                      << "Speedup: " << speedup << '\n'
                      << "Efficiency: " << speedup / size << '\n';
        }
    }

    // Завершение работы

    MPI_Bcast(&resultValid, 1, MPI_INT, 0, ringComm);
    MPI_Comm_free(&ringComm);
    MPI_Finalize();
    return resultValid ? 0 : 1;
}
