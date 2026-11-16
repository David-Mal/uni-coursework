// Variant 3 - non-blocking communication (MPI_Isend / MPI_Irecv).
// usage: mpirun -np P ./v3 <dir>   (reads dir/Numar1.txt, Numar2.txt; writes dir/Numar3.txt)
// Rank 0 only reads/sends/receives/writes; ranks 1..p-1 add.
#include "common.h"
#include <mpi.h>
#include <algorithm>

enum { TAG_DATA = 1, TAG_CARRY = 2, TAG_RESULT = 3 };

// Lazily reads lsd-aligned chunks of one number (file is msd-first -> seek near the end).
struct Src {
    std::ifstream f;
    long long n, hdr;
    void open(const std::string& path) {
        f.open(path.c_str(), std::ios::binary);
        std::string line;
        if (!f || !std::getline(f, line)) { fprintf(stderr, "cannot read %s\n", path.c_str()); MPI_Abort(MPI_COMM_WORLD, 1); }
        n = atoll(line.c_str());
        hdr = (long long)f.tellg();
    }
    // writes `len` lsd-first digit values for lsd positions [s, s+len) into out (0 padded)
    void chunk(long long s, long long len, byte_t* out) {
        std::fill(out, out + len, (byte_t)0);
        long long e = std::min(s + len, n);
        long long m = e - s;
        if (m <= 0) return;
        std::string buf((size_t)m, '0');
        f.clear();
        f.seekg(hdr + (n - e));            // msd-first: lsd position e-1 sits at offset n-e
        f.read(&buf[0], m);
        for (long long k = 0; k < m; ++k) out[k] = (byte_t)(buf[(size_t)(m - 1 - k)] - '0');
    }
};

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);
    int id, p;
    MPI_Comm_rank(MPI_COMM_WORLD, &id);
    MPI_Comm_size(MPI_COMM_WORLD, &p);
    if (p < 2) { if (id == 0) fprintf(stderr, "need p >= 2\n"); MPI_Finalize(); return 1; }
    std::string d = argc > 1 ? argv[1] : ".";
    int W = p - 1;

    MPI_Barrier(MPI_COMM_WORLD);
    double t0 = MPI_Wtime();

    Src A, B;
    long long nn[2] = {0, 0};
    if (id == 0) {
        A.open(d + "/Numar1.txt");
        B.open(d + "/Numar2.txt");
        nn[0] = A.n; nn[1] = B.n;
    }
    MPI_Bcast(nn, 2, MPI_LONG_LONG, 0, MPI_COMM_WORLD);
    long long N = std::max(nn[0], nn[1]);
    long long c = (N + W - 1) / W;                 // chunk size (ceil); trailing workers may be empty
    // worker i (1..W): lsd positions [start, start+len)
    #define START(i) std::min((long long)((i) - 1) * c, N)
    #define LEN(i)   (std::min((long long)(i) * c, N) - START(i))

    if (id == 0) {
        // ---- send phase: read on demand, one private buffer per chunk, Isend ----
        std::vector<std::vector<byte_t> > sbuf(W);
        std::vector<MPI_Request> sreq(W, MPI_REQUEST_NULL);
        for (int i = 1; i <= W; ++i) {
            long long len = LEN(i), s = START(i);
            if (len == 0) continue;
            std::vector<byte_t>& b = sbuf[i - 1];
            b.resize((size_t)(2 * len));
            A.chunk(s, len, &b[0]);
            B.chunk(s, len, &b[0] + len);
            MPI_Isend(&b[0], (int)(2 * len), MPI_UNSIGNED_CHAR, i, TAG_DATA, MPI_COMM_WORLD, &sreq[i - 1]);
        }
        // ---- receive phase: Irecv per worker straight into its slice of the result ----
        std::vector<byte_t> res((size_t)(N + 1), 0);
        std::vector<MPI_Request> rreq(W);
        for (int i = 1; i <= W; ++i) {
            long long len = LEN(i) + (i == W ? 1 : 0);   // last worker also returns the top carry digit
            MPI_Irecv(&res[(size_t)START(i)], (int)len, MPI_UNSIGNED_CHAR, i, TAG_RESULT, MPI_COMM_WORLD, &rreq[i - 1]);
        }
        // process segments as they complete
        int remaining = W;
        long long digits_received = 0;
        while (remaining > 0) {
            int idx;
            MPI_Waitany(W, rreq.data(), &idx, MPI_STATUS_IGNORE);
            if (idx == MPI_UNDEFINED) break;
            digits_received += LEN(idx + 1) + (idx + 1 == W ? 1 : 0);
            --remaining;
        }
        MPI_Waitall(W, sreq.data(), MPI_STATUSES_IGNORE);
        if (digits_received != N + 1) { fprintf(stderr, "digit count mismatch\n"); MPI_Abort(MPI_COMM_WORLD, 2); }
        // all segments are in place (lsd-first); write msd-first with stripped zeros
        write_number((d + "/Numar3.txt").c_str(), res);
        double ms = (MPI_Wtime() - t0) * 1000.0;
        printf("TIME_MS %.3f\n", ms);
    } else {
        long long len = LEN(id);
        std::vector<byte_t> data((size_t)(2 * len + 1)), out((size_t)(len + 1));
        MPI_Request rd = MPI_REQUEST_NULL, rc = MPI_REQUEST_NULL;
        byte_t cin = 0;
        if (len > 0) MPI_Irecv(&data[0], (int)(2 * len), MPI_UNSIGNED_CHAR, 0, TAG_DATA, MPI_COMM_WORLD, &rd);
        if (id > 1) MPI_Irecv(&cin, 1, MPI_UNSIGNED_CHAR, id - 1, TAG_CARRY, MPI_COMM_WORLD, &rc);
        MPI_Wait(&rd, MPI_STATUS_IGNORE);
        // local sum with carry-in 0 while the real carry may still be in flight
        int carry = 0;
        for (long long k = 0; k < len; ++k) {
            int s = data[(size_t)k] + data[(size_t)(len + k)] + carry;
            out[(size_t)k] = (byte_t)(s % 10);
            carry = s / 10;
        }
        int local_over = carry;
        MPI_Wait(&rc, MPI_STATUS_IGNORE);
        int ripple_over = 0;
        if (cin) {
            long long k = 0;
            while (k < len && out[(size_t)k] == 9) { out[(size_t)k] = 0; ++k; }
            if (k < len) ++out[(size_t)k]; else ripple_over = 1;
        }
        // for an empty block the incoming carry passes straight through
        byte_t cout = (byte_t)(len == 0 ? cin : (local_over | ripple_over));
        MPI_Request sc = MPI_REQUEST_NULL, sr;
        if (id < W) MPI_Isend(&cout, 1, MPI_UNSIGNED_CHAR, id + 1, TAG_CARRY, MPI_COMM_WORLD, &sc);
        int rlen = (int)len;
        if (id == W) { out[(size_t)len] = cout; rlen = (int)len + 1; }
        MPI_Isend(&out[0], rlen, MPI_UNSIGNED_CHAR, 0, TAG_RESULT, MPI_COMM_WORLD, &sr);
        MPI_Wait(&sc, MPI_STATUS_IGNORE);
        MPI_Wait(&sr, MPI_STATUS_IGNORE);
    }
    MPI_Finalize();
    return 0;
}
