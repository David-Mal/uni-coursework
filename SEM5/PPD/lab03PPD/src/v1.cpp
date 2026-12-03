// Variant 1 - MPI, blocking point-to-point. usage: mpirun -np P v1 <dir>
// Rank 0 never adds: it reads chunks on demand, sends them, receives result segments and writes them.
// Workers 1..p-1: Recv chunk -> Recv carry from id-1 -> add -> Send carry to id+1 -> Send segment to 0.
// Compile with -DUSE_SSEND to replace every MPI_Send with MPI_Ssend (deadlock-freedom proof).
// Compile with -DV1_OPT (see v1_opt.cpp) for Variant 1.1: add BEFORE the carry arrives, fix up afterwards.
#include <mpi.h>
#include <algorithm>
#include <fstream>
#include <string>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cstring>
typedef unsigned char byte_t;

#ifdef USE_SSEND
#define SEND MPI_Ssend
#else
#define SEND MPI_Send
#endif

enum { TAG_A = 1, TAG_B = 2, TAG_CARRY = 3, TAG_RES = 4 };

static int p;
static long long N;
// chunk of worker k (1..p-1): lsd range [lo,hi); remainder spread over first workers
static void chunk_range(int k, long long& lo, long long& hi) {
    long long w = p - 1, base = N / w, rem = N % w, kk = k - 1;
    lo = kk * base + std::min(kk, rem);
    hi = lo + base + (kk < rem ? 1 : 0);
}

// On-demand reader of one number file; digits are msd-first, so lsd range lives at the end.
struct Reader {
    std::ifstream f; long long n, off;
    bool open(const std::string& path) {
        f.open(path.c_str(), std::ios::binary);
        if (!f || !(f >> n)) return false;
        std::string rest; std::getline(f, rest);       // consume rest of header line
        off = (long long)f.tellg();
        return true;
    }
    // fills out[0..cnt) with lsd digits [lo,lo+cnt), zero-padded beyond n
    void chunk(long long lo, long long cnt, std::vector<byte_t>& out) {
        out.assign(cnt, 0);
        long long hi = std::min(lo + cnt, n);
        if (lo >= hi) return;
        long long len = hi - lo;
        std::string buf(len, '0');
        f.clear(); f.seekg(off + n - hi);
        f.read(&buf[0], len);
        for (long long i = 0; i < len; ++i) out[i] = (byte_t)(buf[len - 1 - i] - '0');
    }
};

static void master(const char* dir) {
    std::string d = dir;
    double t0 = MPI_Wtime();
    Reader A, B;
    if (!A.open(d + "/Numar1.txt") || !B.open(d + "/Numar2.txt")) { fprintf(stderr, "cannot read input\n"); MPI_Abort(MPI_COMM_WORLD, 1); }
    long long hdr[2] = { A.n, B.n };
    MPI_Bcast(hdr, 2, MPI_LONG_LONG, 0, MPI_COMM_WORLD);   // done before any other message
    N = std::max(A.n, B.n);
    // distribution: chunk by chunk, reading from file on demand
    std::vector<byte_t> ca, cb;
    for (int k = 1; k < p; ++k) {
        long long lo, hi; chunk_range(k, lo, hi);
        A.chunk(lo, hi - lo, ca);
        B.chunk(lo, hi - lo, cb);
        SEND(ca.data(), (int)(hi - lo), MPI_UNSIGNED_CHAR, k, TAG_A, MPI_COMM_WORLD);
        SEND(cb.data(), (int)(hi - lo), MPI_UNSIGNED_CHAR, k, TAG_B, MPI_COMM_WORLD);
    }
    // output assuming final length N: "N\n" + N digits + "\n"; segment [lo,hi) goes to offset h+N-hi
    std::string hs = std::to_string(N) + "\n";
    long long h = (long long)hs.size();
    std::fstream o((d + "/Numar3.txt").c_str(), std::ios::in | std::ios::out | std::ios::trunc | std::ios::binary);
    o.write(hs.data(), h);
    o.seekp(h + N); o.put('\n');                            // pre-size file
    int carry = 0;
    std::vector<byte_t> seg; std::string out;
    for (int k = 1; k < p; ++k) {
        long long lo, hi; chunk_range(k, lo, hi);
        int len = (int)(hi - lo) + (k == p - 1 ? 1 : 0);
        seg.resize(len);
        MPI_Recv(seg.data(), len, MPI_UNSIGNED_CHAR, k, TAG_RES, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        if (k == p - 1) carry = seg[len - 1];
        long long m = hi - lo;
        out.assign(m, '0');
        for (long long i = 0; i < m; ++i) out[m - 1 - i] = (char)('0' + seg[i]);
        o.seekp(h + N - hi); o.write(out.data(), m);       // written as soon as received
    }
    o.flush();
    // fix-up: only if a new msd digit appeared or leading zeros exist (rare; rewrites the file)
    char first = '1';
    if (N > 0) { o.seekg(h); o.get(first); }
    if (carry || first == '0') {
        std::string s(N, '0');
        o.seekg(h); o.read(&s[0], N);
        o.close();
        if (carry) s.insert(s.begin(), '1');
        size_t z = 0; while (z + 1 < s.size() && s[z] == '0') ++z;
        s.erase(0, z);
        std::ofstream w((d + "/Numar3.txt").c_str(), std::ios::binary | std::ios::trunc);
        w << s.size() << "\n" << s << "\n";
    } else o.close();
    printf("TIME_MS %.3f\n", (MPI_Wtime() - t0) * 1000.0);
}

static void worker(int id) {
    long long hdr[2];
    MPI_Bcast(hdr, 2, MPI_LONG_LONG, 0, MPI_COMM_WORLD);
    N = std::max(hdr[0], hdr[1]);
    long long lo, hi; chunk_range(id, lo, hi);
    int n = (int)(hi - lo);
    bool last = (id == p - 1);
    std::vector<byte_t> a(n), b(n), r(n + (last ? 1 : 0));
    MPI_Recv(a.data(), n, MPI_UNSIGNED_CHAR, 0, TAG_A, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
    MPI_Recv(b.data(), n, MPI_UNSIGNED_CHAR, 0, TAG_B, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
    int cin = 0, cout_ = 0;
#ifndef V1_OPT
    if (id > 1) MPI_Recv(&cin, 1, MPI_INT, id - 1, TAG_CARRY, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
    int c = cin;
    for (int i = 0; i < n; ++i) { int s = a[i] + b[i] + c; r[i] = (byte_t)(s % 10); c = s / 10; }
    cout_ = c;
#else
    // local sum assuming carry-in 0 (overlaps with waiting for the carry)
    int c = 0;
    for (int i = 0; i < n; ++i) { int s = a[i] + b[i] + c; r[i] = (byte_t)(s % 10); c = s / 10; }
    cout_ = c;
    if (id > 1) MPI_Recv(&cin, 1, MPI_INT, id - 1, TAG_CARRY, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
    if (cin) {                                   // fix-up: ripple increment
        int i = 0;
        while (i < n && r[i] == 9) r[i++] = 0;
        if (i < n) r[i]++; else cout_ = 1;       // overflow through whole segment (n==0 passes carry through)
    }
#endif
    if (!last) SEND(&cout_, 1, MPI_INT, id + 1, TAG_CARRY, MPI_COMM_WORLD);
    else r[n] = (byte_t)cout_;
    SEND(r.data(), (int)r.size(), MPI_UNSIGNED_CHAR, 0, TAG_RES, MPI_COMM_WORLD);
}

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);
    int id; MPI_Comm_rank(MPI_COMM_WORLD, &id); MPI_Comm_size(MPI_COMM_WORLD, &p);
    if (p < 2 || argc < 2) { if (id == 0) fprintf(stderr, "need p>=2 and a directory argument\n"); MPI_Finalize(); return 1; }
    MPI_Barrier(MPI_COMM_WORLD);
    if (id == 0) master(argv[1]); else worker(id);
    MPI_Finalize();
    return 0;
}
