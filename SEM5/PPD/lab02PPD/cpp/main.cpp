#include <algorithm>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

using namespace std;

// Lab 2 only requires a 3x3 kernel
const int KERNEL_DIM = 3;

// Dimensions read from file
int numRows, numCols;

// The ONLY matrix in the program: dynamically allocated, flattened row-major.
// The convolution is applied in place, so this ends up holding the result.
int* grid = nullptr;

// 3x3 kernel, kept in plain variables for a tight inner loop
int k00, k01, k02, k10, k11, k12, k20, k21, k22;


// ======================================================
// Barrier: C++11 has no std::barrier, so build one
// ======================================================

class Barrier {
public:
    explicit Barrier(int parties) : parties(parties), waiting(0), generation(0) {}

    void wait() {
        unique_lock<mutex> lock(mtx);
        int gen = generation;

        if (++waiting == parties) {
            generation++;
            waiting = 0;
            cv.notify_all();
        } else {
            cv.wait(lock, [&] { return gen != generation; });
        }
    }

private:
    mutex              mtx;
    condition_variable cv;
    int                parties;
    int                waiting;
    int                generation;
};


// ======================================================
// I/O: buffered integer reader (constant extra memory)
// ======================================================

class IntReader {
public:
    explicit IntReader(FILE* f) : file(f), pos(0), len(0) {}

    bool next(int& out) {
        int c = peekChar();
        while (c != EOF && (c < '0' || c > '9') && c != '-') { pos++; c = peekChar(); }
        if (c == EOF) return false;

        bool neg = false;
        if (c == '-') { neg = true; pos++; c = peekChar(); }

        int val = 0;
        while (c >= '0' && c <= '9') {
            val = val * 10 + (c - '0');
            pos++;
            c = peekChar();
        }

        out = neg ? -val : val;
        return true;
    }

private:
    static const size_t BUF_SIZE = 1 << 16;

    FILE*  file;
    char   buf[BUF_SIZE];
    size_t pos, len;

    int peekChar() {
        if (pos == len) {
            len = fread(buf, 1, BUF_SIZE, file);
            pos = 0;
            if (len == 0) return EOF;
        }
        return (unsigned char)buf[pos];
    }
};


// ======================================================
// I/O: read matrix and kernel from date.txt
// ======================================================

bool loadData() {
    FILE* f = fopen("date.txt", "rb");
    if (!f) {
        cout << "Cannot open date.txt\n";
        return false;
    }

    IntReader in(f);

    if (!in.next(numRows) || !in.next(numCols) || numRows <= 0 || numCols <= 0) {
        cout << "Invalid matrix dimensions.\n";
        fclose(f);
        return false;
    }

    grid = new int[(size_t)numRows * numCols];

    for (size_t idx = 0; idx < (size_t)numRows * numCols; idx++) {
        if (!in.next(grid[idx])) {
            cout << "Unexpected end of matrix data.\n";
            fclose(f);
            return false;
        }
    }

    int kernelSize;
    if (!in.next(kernelSize) || kernelSize != KERNEL_DIM) {
        cout << "Kernel size must be 3.\n";
        fclose(f);
        return false;
    }

    int* slots[9] = { &k00, &k01, &k02, &k10, &k11, &k12, &k20, &k21, &k22 };
    for (int i = 0; i < 9; i++) {
        if (!in.next(*slots[i])) {
            cout << "Unexpected end of kernel data.\n";
            fclose(f);
            return false;
        }
    }

    fclose(f);
    return true;
}


// ======================================================
// I/O: write the (now filtered) grid to output.txt
// ======================================================

void saveData() {
    FILE* f = fopen("output.txt", "wb");
    vector<char> buf(1 << 16);
    size_t used = 0;

    auto flushIfNeeded = [&](size_t need) {
        if (used + need > buf.size()) {
            fwrite(buf.data(), 1, used, f);
            used = 0;
        }
    };

    used += sprintf(buf.data(), "%d %d\n", numRows, numCols);

    for (int r = 0; r < numRows; r++) {
        const int* row = grid + (size_t)r * numCols;
        for (int c = 0; c < numCols; c++) {
            flushIfNeeded(16);
            if (c > 0) buf[used++] = ' ';

            long long v = row[c];
            if (v < 0) { buf[used++] = '-'; v = -v; }

            char digits[12];
            int  nd = 0;
            do { digits[nd++] = char('0' + v % 10); v /= 10; } while (v > 0);
            while (nd > 0) buf[used++] = digits[--nd];
        }
        flushIfNeeded(1);
        buf[used++] = '\n';
    }

    fwrite(buf.data(), 1, used, f);
    fclose(f);
}


// ======================================================
// Core: filter one row
//   up / mid / down hold ORIGINAL values of rows i-1, i, i+1
//   out is row i of the grid (never aliases up/mid/down)
//   Columns are clamped to the border (replication)
// ======================================================

inline void filterRow(const int* up, const int* mid, const int* down, int* out) {
    const int last = numCols - 1;

    for (int c = 0; c < numCols; c++) {
        int cl = c > 0    ? c - 1 : 0;
        int cr = c < last ? c + 1 : last;

        out[c] = k00 * up[cl]   + k01 * up[c]   + k02 * up[cr]
               + k10 * mid[cl]  + k11 * mid[c]  + k12 * mid[cr]
               + k20 * down[cl] + k21 * down[c] + k22 * down[cr];
    }
}

inline int* rowPtr(int r) {
    return grid + (size_t)r * numCols;
}

inline void copyRow(int r, vector<int>& dst) {
    memcpy(dst.data(), rowPtr(r), numCols * sizeof(int));
}


// ======================================================
// Strategy: sequential, in place, two row buffers O(m)
//   prev = original row i-1, curr = original row i
//   row i+1 is still untouched in the grid when row i is written
// ======================================================

void runSerial() {
    vector<int> prev(numCols), curr(numCols);

    copyRow(0, prev);   // virtual row -1 == row 0

    for (int r = 0; r < numRows; r++) {
        copyRow(r, curr);
        const int* down = (r + 1 < numRows) ? rowPtr(r + 1) : curr.data();
        filterRow(prev.data(), curr.data(), down, rowPtr(r));
        swap(prev, curr);
    }
}


// ======================================================
// Strategy: horizontal bands, in place, three row buffers per thread
//   Each thread first saves the halo rows bordering its band
//   (row lo-1 belongs to the thread above, row hi to the one below).
//   A barrier guarantees every halo is saved before anyone writes.
// ======================================================

void bandWorker(int lo, int hi, Barrier& barrier) {
    vector<int> prev(numCols), curr(numCols), bottom(numCols);

    if (lo < hi) {
        copyRow(max(lo - 1, 0),           prev);
        copyRow(min(hi, numRows - 1),     bottom);
    }

    barrier.wait();

    for (int r = lo; r < hi; r++) {
        copyRow(r, curr);
        const int* down = (r + 1 < hi) ? rowPtr(r + 1) : bottom.data();
        filterRow(prev.data(), curr.data(), down, rowPtr(r));
        swap(prev, curr);
    }
}

void distributeRows(int count) {
    Barrier barrier(count);
    vector<thread> pool;
    pool.reserve(count);

    for (int t = 0; t < count; t++) {
        int lo = (int)((long long)t       * numRows / count);
        int hi = (int)((long long)(t + 1) * numRows / count);
        pool.emplace_back(bandWorker, lo, hi, ref(barrier));
    }

    for (auto& th : pool)
        th.join();
}


// ======================================================
// Entry point
// ======================================================

int main(int argc, char* argv[]) {

    if (argc != 3) {
        cout << "Usage: main <method> <threads>\n";
        cout << "  method: sequential | horizontal\n";
        return 1;
    }

    string strategy = argv[1];
    int    threadCount;

    try {
        threadCount = stoi(argv[2]);
    } catch (...) {
        cout << "Thread count must be an integer.\n";
        return 1;
    }

    if (threadCount < 1) {
        cout << "Thread count must be at least 1.\n";
        return 1;
    }

    if (strategy != "sequential" && strategy != "horizontal") {
        cout << "Unknown method: " << strategy << "\n";
        return 1;
    }

    if (!loadData()) {
        delete[] grid;
        return 1;
    }

    auto t0 = chrono::high_resolution_clock::now();

    if (strategy == "sequential") runSerial();
    else                          distributeRows(threadCount);

    auto t1 = chrono::high_resolution_clock::now();

    double elapsed = chrono::duration<double, milli>(t1 - t0).count();

    saveData();

    cout << "Execution time: " << elapsed << " ms\n";

    delete[] grid;
    return 0;
}
