// Variant 2 - MPI_Scatter / MPI_Gather, process 0 also participates in the addition.
// usage: mpirun -np P v2 <dir>   (reads dir/Numar1.txt, Numar2.txt; writes dir/Numar3.txt)
#include "common.h"
#include <mpi.h>
#include <algorithm>
#include <cstring>

#ifdef USE_SSEND
#define SEND MPI_Ssend
#else
#define SEND MPI_Send
#endif

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);
    int rank, p;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &p);
    std::string d = argc > 1 ? argv[1] : ".";

    MPI_Barrier(MPI_COMM_WORLD);
    double t0 = MPI_Wtime();

    long long Np = 0;  // padded length (multiple of p)
    std::vector<byte_t> A, B;
    if (rank == 0) {
        long long n1, n2;
        std::string a = load_digits_string((d + "/Numar1.txt").c_str(), n1);
        std::string b = load_digits_string((d + "/Numar2.txt").c_str(), n2);
        long long N = std::max(n1, n2);
        Np = (N + p - 1) / p * p;
        A.assign(Np, 0); B.assign(Np, 0);   // zero padding (shorter number + round-up)
        for (long long i = 0; i < n1; ++i) A[i] = lsd_digit(a, i);
        for (long long i = 0; i < n2; ++i) B[i] = lsd_digit(b, i);
    }
    MPI_Bcast(&Np, 1, MPI_LONG_LONG, 0, MPI_COMM_WORLD);
    int blk = (int)(Np / p);

    std::vector<byte_t> la(blk), lb(blk);
    MPI_Scatter(A.data(), blk, MPI_UNSIGNED_CHAR, la.data(), blk, MPI_UNSIGNED_CHAR, 0, MPI_COMM_WORLD);
    MPI_Scatter(B.data(), blk, MPI_UNSIGNED_CHAR, lb.data(), blk, MPI_UNSIGNED_CHAR, 0, MPI_COMM_WORLD);

    // local sum with carry-in 0
    std::vector<byte_t> lr(blk);
    int c = 0;
    for (int i = 0; i < blk; ++i) { int s = la[i] + lb[i] + c; lr[i] = (byte_t)(s % 10); c = s / 10; }
    int carry_out = c;   // local overflow

    // chain: receive carry-in from rank-1 (acyclic: rank i waits only on i-1), fix up, send on
    if (rank > 0) {
        int cin = 0;
        MPI_Recv(&cin, 1, MPI_INT, rank - 1, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        if (cin) {
            int i = 0;
            while (i < blk && lr[i] == 9) { lr[i] = 0; ++i; }
            if (i < blk) lr[i]++;
            else carry_out = 1;   // ripple through whole block (then local overflow was 0)
        }
    }
    int top = 0;
    if (rank < p - 1) SEND(&carry_out, 1, MPI_INT, rank + 1, 0, MPI_COMM_WORLD);
    else if (p > 1) SEND(&carry_out, 1, MPI_INT, 0, 1, MPI_COMM_WORLD);  // top carry to rank 0 (extra message)
    else top = carry_out;
    // rank 0 sent to rank 1 above, so it is now free to receive the top carry (no cycle)
    if (rank == 0 && p > 1)
        MPI_Recv(&top, 1, MPI_INT, p - 1, 1, MPI_COMM_WORLD, MPI_STATUS_IGNORE);

    std::vector<byte_t> R;
    if (rank == 0) R.assign(Np + 1, 0);
    MPI_Gather(lr.data(), blk, MPI_UNSIGNED_CHAR, R.data(), blk, MPI_UNSIGNED_CHAR, 0, MPI_COMM_WORLD);

    if (rank == 0) {
        R[Np] = (byte_t)top;
        write_number((d + "/Numar3.txt").c_str(), R);
        double ms = (MPI_Wtime() - t0) * 1000.0;
        printf("TIME_MS %.3f\n", ms);
    }
    MPI_Finalize();
    return 0;
}
