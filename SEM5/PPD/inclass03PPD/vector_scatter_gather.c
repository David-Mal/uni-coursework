/* Element-wise product c[i] = a[i]*b[i], distributed with MPI_Scatterv/MPI_Gatherv. */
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

    long long *a = NULL, *b = NULL, *c = NULL;
    if (rank == 0) {
        a = malloc(N * sizeof *a); b = malloc(N * sizeof *b); c = malloc(N * sizeof *c);
        for (int i = 0; i < N; i++) { a[i] = i; b[i] = 2LL * i; }
    }

    long long *la = malloc(cnt * sizeof *la), *lb = malloc(cnt * sizeof *lb), *lc = malloc(cnt * sizeof *lc);
    MPI_Scatterv(a, counts, displs, MPI_LONG_LONG, la, cnt, MPI_LONG_LONG, 0, MPI_COMM_WORLD);
    MPI_Scatterv(b, counts, displs, MPI_LONG_LONG, lb, cnt, MPI_LONG_LONG, 0, MPI_COMM_WORLD);

    for (int i = 0; i < cnt; i++) lc[i] = la[i] * lb[i];

    MPI_Gatherv(lc, cnt, MPI_LONG_LONG, c, counts, displs, MPI_LONG_LONG, 0, MPI_COMM_WORLD);

    if (rank == 0) {
        int ok = 1;
        for (int i = 0; i < N; i++) if (c[i] != a[i] * b[i]) ok = 0;
        printf("c =");
        for (int i = 0; i < N && i < 10; i++) printf(" %lld", c[i]);
        printf("%s\n%s\n", N > 10 ? " ..." : "", ok ? "OK" : "FAIL");
        free(a); free(b); free(c);
    }

    free(la); free(lb); free(lc); free(counts); free(displs);
    MPI_Finalize();
    return 0;
}
