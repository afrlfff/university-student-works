#include <mpi.h>
#include <iostream>
#include <iomanip>
#include <string>


int main(int argc, char* argv[])
{
    MPI_Init(&argc, &argv);

    int rank = 0;
    int size = 0;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    std::string errorMessage;
    if (size != 8 && size != 12) {
        errorMessage = "The number of processes must be 8 or 12.";
    } else if (argc > 2 || (argc == 2 && std::string(argv[1]) != "--benchmark")) {
        errorMessage = "Incorrect arguments. Usage: program.exe [--benchmark]";
    }

    if (!errorMessage.empty()) {
        if (rank == 0) {
            std::cerr << errorMessage << '\n';
        }

        MPI_Finalize();
        return 1;
    }

    bool isBenchmark = (argc == 2);


    double value = rank + 1.5;
    double product = 0.0;

    int dims[3] = {2, 2, size / 4};
    int periods[3] = {0, 0, 0};
    int coords[3];
    MPI_Comm gridComm;
    MPI_Cart_create(MPI_COMM_WORLD, 3, dims, periods, 0, &gridComm);
    MPI_Cart_coords(gridComm, rank, 3, coords);

    int remainDims[3] = {0, 1, 0};
    MPI_Comm columnComm;
    MPI_Cart_sub(gridComm, remainDims, &columnComm);

    int columnRank = 0;
    MPI_Comm_rank(columnComm, &columnRank);

    int repetitions = isBenchmark ? 1'000'000 : 1;
    double sequentialTime = 0.0;

    // Замер последовательного выполнения

    if (isBenchmark && rank == 0) {
        // volatile чтобы компилятор не заменил весь код на одно умножение (т.к. products всегда одинаковый)
        // (без volatile время выполнения будет практически нулевым)
        volatile double values[12];
        volatile double products[6];
        for (int i = 0; i < size; ++i) {
            values[i] = i + 1.5;
        }

        int columns = size / 4;
        double sequentialStart = MPI_Wtime();
        for (int repeat = 0; repeat < repetitions; ++repeat) {
            for (int matrix = 0; matrix < 2; ++matrix) {
                int offset = matrix * 2 * columns;
                for (int column = 0; column < columns; ++column) {
                    products[matrix * columns + column] =
                        values[offset + column] * values[offset + columns + column];
                }
            }
        }
        sequentialTime = (MPI_Wtime() - sequentialStart) / repetitions;
    }

    // Ограничиваем число редукций между барьерами, чтобы процессы не уходили далеко вперед и не накапливали сообщения во внутренних очередях MPI.
    // (при миллионе повторов программа падает с ошибкой "Out of memory" из-за накоплнения внутренних сообщений MPI)

    int batchSize = 1000;
    double elapsed = 0.0;
    for (int first = 0; first < repetitions; first += batchSize) {
        int count = repetitions - first;
        if (count > batchSize) {
            count = batchSize;
        }

        double start = 0.0;
        if (isBenchmark) {
            MPI_Barrier(MPI_COMM_WORLD);
            start = MPI_Wtime();
        }

        for (int repeat = 0; repeat < count; ++repeat) {
            MPI_Reduce(&value, &product, 1, MPI_DOUBLE, MPI_PROD, 0, columnComm);
        }

        if (isBenchmark) {
            elapsed += MPI_Wtime() - start;
        }
    }

    // Параллельное выполнение

    if (isBenchmark) {
        elapsed /= repetitions;
        double totalTime = 0.0;
        MPI_Reduce(&elapsed, &totalTime, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

        if (rank == 0) {
            std::cout << std::setprecision(12) << sequentialTime << ' ' << totalTime << '\n';
        }
    } else {
        for (int p = 0; p < size; ++p) {
            if (rank == p) {
                std::cout << "Process " << rank
                          << ", coords (" << coords[0] << ", " << coords[1] << ", " << coords[2] << ")"
                          << ", value = " << value;

                if (columnRank == 0) {
                    std::cout << ", column product = " << product;
                }

                std::cout << std::endl;
            }

            MPI_Barrier(MPI_COMM_WORLD);
        }
    }

    MPI_Comm_free(&columnComm);
    MPI_Comm_free(&gridComm);

    MPI_Finalize();
    return 0;
}
