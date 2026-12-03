// Shared helpers. File format (Numar1.txt / Numar2.txt / Numar3.txt):
//   line 1: N (number of digits)
//   line 2: the N digits, MOST significant first, no spaces.
// In memory: t[0] = LEAST significant digit (byte values 0..9).
#pragma once
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include <fstream>
typedef unsigned char byte_t;

// Reads N from the header only. Leaves stream positioned at the first digit.
inline bool read_header(std::ifstream& f, long long& N) { return (bool)(f >> N); }

// Reads `cnt` digits that are the LEAST significant remaining ones, i.e. the file is
// consumed from its END towards its start so chunks come out in order lsd->msd.
// Implementation: whole digit string is memory-mapped as a std::string by the caller
// (see load_digits_string); chunk k covers lsd positions [k*cnt, (k+1)*cnt).
inline std::string load_digits_string(const char* path, long long& N) {
    std::ifstream f(path);
    if (!f || !(f >> N)) { fprintf(stderr, "cannot read %s\n", path); exit(1); }
    std::string s; f >> s;
    if ((long long)s.size() != N) { fprintf(stderr, "%s: header N=%lld but %zu digits\n", path, N, s.size()); exit(1); }
    return s;
}
// digit at lsd-position i (0 = least significant); 0 if i >= N (padding)
inline byte_t lsd_digit(const std::string& s, long long i) {
    long long N = (long long)s.size();
    return i < N ? (byte_t)(s[N - 1 - i] - '0') : 0;
}
// write result (lsd-first array r of length n) to path, stripping leading zeros (keep >=1 digit)
inline void write_number(const char* path, const std::vector<byte_t>& r) {
    long long n = (long long)r.size();
    while (n > 1 && r[n - 1] == 0) --n;
    std::string s(n, '0');
    for (long long i = 0; i < n; ++i) s[n - 1 - i] = char('0' + r[i]);
    std::ofstream o(path);
    o << n << "\n" << s << "\n";
}
