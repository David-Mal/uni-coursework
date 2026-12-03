// Variant 0 - sequential. usage: seq [dir]   (reads dir/Numar1.txt, Numar2.txt; writes dir/Numar3.txt)
#include "common.h"
#include <chrono>
#include <algorithm>
int main(int argc, char** argv) {
    std::string d = argc > 1 ? argv[1] : ".";
    auto t0 = std::chrono::steady_clock::now();
    long long n1, n2;
    std::string a = load_digits_string((d + "/Numar1.txt").c_str(), n1);
    std::string b = load_digits_string((d + "/Numar2.txt").c_str(), n2);
    long long n = std::max(n1, n2);
    std::vector<byte_t> r(n + 1);
    int c = 0;
    for (long long i = 0; i < n; ++i) { int s = lsd_digit(a, i) + lsd_digit(b, i) + c; r[i] = s % 10; c = s / 10; }
    r[n] = c;
    write_number((d + "/Numar3.txt").c_str(), r);
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    printf("TIME_MS %.3f\n", ms);
}
