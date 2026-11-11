/* Dot product, variant 2: MPI_Scatterv, then a single MPI_Reduce (MPI_SUM) to process 0. */
#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    int rank, P;
    MPI_Init(&argc, &argv);
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &P);
    int N = argc > 1 ? atoi(argv[1]) : 100;

    /* first N%P processes get one extra element */
    int *counts = malloc(P * sizeof *counts), *displs = malloc(P * sizeof *displs);
    for (int r = 0, off = 0; r < P; r++) {
        counts[r] = N / P + (r < N % P);
        displs[r] = off;
        off += counts[r];
    }
    int cnt = counts[rank];

    long long *a = NULL, *b = NULL;
    if (rank == 0) {
        a = malloc(N * sizeof *a); b = malloc(N * sizeof *b);
        for (int i = 0; i < N; i++) { a[i] = i; b[i] = 2LL * i; }
    }

    long long *la = malloc(cnt * sizeof *la), *lb = malloc(cnt * sizeof *lb);
    MPI_Scatterv(a, counts, displs, MPI_LONG_LONG, la, cnt, MPI_LONG_LONG, 0, MPI_COMM_WORLD);
    MPI_Scatterv(b, counts, displs, MPI_LONG_LONG, lb, cnt, MPI_LONG_LONG, 0, MPI_COMM_WORLD);

    long long local = 0, total = 0;
    for (int i = 0; i < cnt; i++) local += la[i] * lb[i];

    MPI_Reduce(&local, &total, 1, MPI_LONG_LONG, MPI_SUM, 0, MPI_COMM_WORLD);

    if (rank == 0) {
        long long serial = 0;
        for (int i = 0; i < N; i++) serial += a[i] * b[i];
        printf("dot = %lld\n%s\n", total, total == serial ? "OK" : "FAIL");
        free(a); free(b);
    }

    free(la); free(lb); free(counts); free(displs);
    MPI_Finalize();
    return 0;
}
