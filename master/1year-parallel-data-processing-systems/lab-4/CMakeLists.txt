# lab-4

set(APP_NAME "mpi_app_4")

add_executable(${APP_NAME} main.cpp)

target_link_libraries(${APP_NAME} PRIVATE MPI::MPI_CXX)
