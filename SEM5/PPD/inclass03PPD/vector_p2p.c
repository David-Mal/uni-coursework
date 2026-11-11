/* Element-wise product c[i] = a[i]*b[i], distributed with MPI_Send/MPI_Recv. */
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
    int cnt = N / P + (rank < N % P);

    if (rank == 0) {
        long long *a = malloc(N * sizeof *a), *b = malloc(N * sizeof *b), *c = malloc(N * sizeof *c);
        for (int i = 0; i < N; i++) { a[i] = i; b[i] = 2LL * i; }

        /* send segments to the other processes */
        for (int r = 1, off = cnt; r < P; r++) {
            int n = N / P + (r < N % P);
            MPI_Send(a + off, n, MPI_LONG_LONG, r, 0, MPI_COMM_WORLD);
            MPI_Send(b + off, n, MPI_LONG_LONG, r, 1, MPI_COMM_WORLD);
            off += n;
        }

        /* own segment */
        for (int i = 0; i < cnt; i++) c[i] = a[i] * b[i];

        /* collect partial results */
        for (int r = 1, off = cnt; r < P; r++) {
            int n = N / P + (r < N % P);
            MPI_Recv(c + off, n, MPI_LONG_LONG, r, 2, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
            off += n;
        }

        int ok = 1;
        for (int i = 0; i < N; i++) if (c[i] != a[i] * b[i]) ok = 0;
        printf("c =");
        for (int i = 0; i < N && i < 10; i++) printf(" %lld", c[i]);
        printf("%s\n%s\n", N > 10 ? " ..." : "", ok ? "OK" : "FAIL");
        free(a); free(b); free(c);
    } else {
        long long *a = malloc(cnt * sizeof *a), *b = malloc(cnt * sizeof *b), *c = malloc(cnt * sizeof *c);
        MPI_Recv(a, cnt, MPI_LONG_LONG, 0, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        MPI_Recv(b, cnt, MPI_LONG_LONG, 0, 1, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        for (int i = 0; i < cnt; i++) c[i] = a[i] * b[i];
        MPI_Send(c, cnt, MPI_LONG_LONG, 0, 2, MPI_COMM_WORLD);
        free(a); free(b); free(c);
    }

    MPI_Finalize();
    return 0;
}
