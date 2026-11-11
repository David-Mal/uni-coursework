/* Dot product, variant 1.2: MPI_Scatterv, local sums sent with MPI_Send, received with non-blocking MPI_Irecv + MPI_Waitall. */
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

    long long local = 0;
    for (int i = 0; i < cnt; i++) local += la[i] * lb[i];

    if (rank == 0) {
        long long *parts = malloc(P * sizeof *parts);
        MPI_Request *reqs = malloc(P * sizeof *reqs);
        parts[0] = local;
        /* post all receives, then wait for all of them */
        for (int r = 1; r < P; r++)
            MPI_Irecv(&parts[r], 1, MPI_LONG_LONG, r, 0, MPI_COMM_WORLD, &reqs[r - 1]);
        MPI_Waitall(P - 1, reqs, MPI_STATUSES_IGNORE);

        long long total = 0, serial = 0;
        for (int r = 0; r < P; r++) total += parts[r];
        for (int i = 0; i < N; i++) serial += a[i] * b[i];
        printf("dot = %lld\n%s\n", total, total == serial ? "OK" : "FAIL");
        free(parts); free(reqs); free(a); free(b);
    } else {
        MPI_Send(&local, 1, MPI_LONG_LONG, 0, 0, MPI_COMM_WORLD);
    }

    free(la); free(lb); free(counts); free(displs);
    MPI_Finalize();
    return 0;
}
