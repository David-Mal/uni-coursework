# Laboratory 2 — In-place 3×3 Convolution with O(m) Extra Memory

## Problem

Same convolution as Laboratory 1 (border replication: `f[-1][j] = f[0][j]`, `f[i][m] = f[i][m-1]`, …), with a new requirement:

- **Postcondition:** the initial matrix `F` contains the filtered image.
- **Constraint:** no result matrix and no temporary matrix may be allocated. Only temporary **vectors** are allowed, with space complexity **O(n)** (here, O(m), the length of one row).
- Compared to Lab 1, only these are required: **line-based (horizontal) distribution**, **kernel k = 3**, and **dynamic allocation in C++**.

## Quick start

**Requirements:** g++ (C++11), Java JDK, Python 3, PowerShell 5+ (or bash)

```powershell
python scripts/generate_input.py                 # creates inputs/<N>x<M>/date.txt
powershell -ExecutionPolicy Bypass -File scripts/benchmark.ps1     # compile + all tests
python scripts/analyze_results.py                # prints the tables below
```

Run one test case only: `powershell -File scripts/benchmark.ps1 1000x1000`.

## Project layout

```
lab02PPD/
  cpp/main.cpp           C++ implementation (dynamic allocation)
  java/Main.java         Java implementation
  inputs/<N>x<M>/date.txt  generated input (git-ignored)
  scripts/
    generate_input.py    random input generator (fixed seed 42)
    benchmark.ps1/.sh    full benchmark driver
    run_process.ps1/.sh  runs one configuration 10x and verifies each run
    analyze_results.py   builds the Markdown tables from the CSVs
  results/               cpp_results.csv, java_results.csv
  benchmark.log          full log of the last benchmark (every run's time)
```

## I/O format

**date.txt** (single input file, read from the working directory)
```
N M
<N rows of M integers>
3
<3 rows of 3 integers>
```

**output.txt**: `N M` followed by the filtered matrix.

### Command line
```
build\main.exe <sequential|horizontal> <threads>
java -Xmx3g -cp build\java Main <sequential|horizontal> <threads>
```
Both print `Execution time: X ms`. Only the computation is timed. Reading and writing are excluded, as in Lab 1.

---

## Algorithm

### Why in-place is not trivial

`v[i][j]` needs the **original** values of rows `i-1`, `i` and `i+1`. If row `i` is overwritten, the next row `i+1` can no longer see the original row `i`. This is solved with row buffers.

### Sequential: 2 row buffers

```
prev ← copy of row 0              // virtual row -1 = row 0
for i = 0 .. N-1:
    curr ← copy of row i          // original row i, saved before it is overwritten
    down ← row i+1 in F           // still original (not yet written)
           (or curr if i = N-1)   // virtual row N = row N-1
    F[i] ← filter(prev, curr, down)
    swap(prev, curr)              // original row i becomes "up" for row i+1
```

Row `i` of `F` is the output and never aliases `prev`, `curr` or `down`, so each cell is computed from original values only. Columns are clamped inside `filterRow` (`j-1 → 0` at the left edge, `j+1 → M-1` at the right edge). No extra column storage is needed.

**Extra memory:** 2 vectors of length M, so **O(M)**.

### Parallel: horizontal bands, 3 row buffers per thread and a barrier

Thread `t` gets rows `[lo, hi)` with `lo = t·N/p` and `hi = (t+1)·N/p`, so band sizes differ by at most one row (balanced).

Without coordination there would be two race conditions at band boundaries:
- the first row of band `t` needs original row `lo-1`, which thread `t-1` overwrites;
- the last row of band `t` needs original row `hi`, which thread `t+1` overwrites.

The fix:
1. **Phase 1, save halos.** Each thread copies row `max(lo-1, 0)` into `prev` and row `min(hi, N-1)` into `bottom`.
2. **Barrier.** No thread writes to `F` until *every* thread has saved its halos.
3. **Phase 2, compute.** Same loop as the sequential version. For the last row of the band, `down = bottom` (the saved halo) instead of `F[hi]`, which may already be overwritten.

Inside a band, row `r+1 < hi` is owned by the same thread and is written only after row `r`, so reading it directly from `F` is safe. The barrier is the only synchronization. After it, threads write disjoint rows and read only their own rows or private buffers.

- C++11 has no `std::barrier` (C++20), so `main.cpp` implements one with `mutex` + `condition_variable` (generation counter, reusable).
- Java uses `java.util.concurrent.CyclicBarrier`. Threads are created explicitly with `new Thread`, and no Executors are used.
- When `p > N` some bands are empty. Those threads still call the barrier so it doesn't deadlock. This was tested on 10×10 with p = 3, 7, 16.

**Extra memory:** 3 vectors of length M per thread, so **3·p·M = O(p·M)**. Since p is a constant that does not grow with the input, this is O(M).

### Correctness verification

1. **Benchmark (as required):** for each test case and language, the sequential version is run once to produce `expected.txt`. Then **each of the 10 runs** of every configuration (sequential included) reads the same `date.txt` and its `output.txt` is compared to `expected.txt` (MD5 in PowerShell, `cmp` in bash). Any mismatch aborts the benchmark. The last run had **240/240 runs verified** (see `benchmark.log`).
2. **Independent check:** the 10×10 and 1000×1000 outputs (sequential, p = 2, 3, 7, 16, both languages) were compared against a naive out-of-place Python implementation of the Lab 1 formula. All were identical. The 10000×10000 outputs of C++ and Java are identical as well (same MD5).

### Data type note

The matrix is `int` and the result is stored in the same `int` matrix (in place). With inputs and kernel in `[0, 9]` the maximum value is `9·9·9 = 729`, so there is no overflow. (Lab 1 used a separate `long long` / `long` result matrix, which is no longer allowed.)

---

## Space complexity

| | Lab 1 | Lab 2 (sequential) | Lab 2 (parallel, p threads) |
|---|---|---|---|
| Matrices | F (N·M int) + V (N·M long long) | F only (N·M int) | F only (N·M int) |
| Extra (auxiliary) memory | Θ(N·M) | 2·M ints, **O(M)** | 3·p·M ints, **O(p·M) = O(M)** for constant p |
| 10000×10000 concrete | 400 MB + 800 MB | 400 MB + 80 KB | 400 MB + 16·120 KB ≈ 1.9 MB |

The I/O code also uses only constant memory (64 KB read and write buffers; Java uses one line `StringBuilder`, which is O(M)). The input file is never loaded as a whole.

Total memory went from about **1.2 GB to about 0.4 GB** for the largest test. That is a 3× reduction, and the auxiliary part went from Θ(N·M) to O(M).

---

## Performance results

Hardware: Intel Core i7-6820HQ (4 cores / 8 hardware threads, 2.7 GHz), 32 GB RAM, Windows 10.
Toolchain: g++ 13.1 `-std=c++11 -O2 -pthread`; Java 21.0.8 (`-Xmx3g`).
Each value is the **arithmetic mean of 10 runs**. Speedup = T_seq / T_par within the same language.

### Java

| Matrix size | No threads | Execution Time (ms) | Speedup (Tseq/Tpar) |
|---|---:|---:|---:|
| 10x10 | sequential | 0.0295 | 1.00 |
| 10x10 | 2 | 9.3945 | 0.00 |
| 1000x1000 | sequential | 30.9457 | 1.00 |
| 1000x1000 | 2 | 36.6132 | 0.85 |
| 1000x1000 | 4 | 44.3156 | 0.70 |
| 1000x1000 | 8 | 44.3631 | 0.70 |
| 1000x1000 | 16 | 45.3860 | 0.68 |
| 10000x10000 | sequential | 568.5423 | 1.00 |
| 10000x10000 | 2 | 288.6661 | 1.97 |
| 10000x10000 | 4 | 184.5495 | 3.08 |
| 10000x10000 | 8 | 156.6727 | 3.63 |
| 10000x10000 | 16 | 428.6493 | 1.33 |

### C++ (dynamic allocation)

| Matrix size | Allocation Type | No threads | Execution Time (ms) | Speedup (Tseq/Tpar) |
|---|---|---:|---:|---:|
| 10x10 | dynamic | sequential | 0.0014 | 1.00 |
| 10x10 | dynamic | 2 | 1.6964 | 0.00 |
| 1000x1000 | dynamic | sequential | 3.5680 | 1.00 |
| 1000x1000 | dynamic | 2 | 4.7351 | 0.75 |
| 1000x1000 | dynamic | 4 | 2.8105 | 1.27 |
| 1000x1000 | dynamic | 8 | 3.8514 | 0.93 |
| 1000x1000 | dynamic | 16 | 5.7292 | 0.62 |
| 10000x10000 | dynamic | sequential | 353.5062 | 1.00 |
| 10000x10000 | dynamic | 2 | 185.5299 | 1.91 |
| 10000x10000 | dynamic | 4 | 124.9155 | 2.83 |
| 10000x10000 | dynamic | 8 | 101.7507 | 3.47 |
| 10000x10000 | dynamic | 16 | 101.7207 | 3.48 |

### Java vs C++

| Matrix size | No threads | C++ (ms) | Java (ms) | Java / C++ |
|---|---:|---:|---:|---:|
| 10x10 | sequential | 0.0014 | 0.0295 | 20.76x |
| 10x10 | 2 | 1.6964 | 9.3945 | 5.54x |
| 1000x1000 | sequential | 3.5680 | 30.9457 | 8.67x |
| 1000x1000 | 2 | 4.7351 | 36.6132 | 7.73x |
| 1000x1000 | 4 | 2.8105 | 44.3156 | 15.77x |
| 1000x1000 | 8 | 3.8514 | 44.3631 | 11.52x |
| 1000x1000 | 16 | 5.7292 | 45.3860 | 7.92x |
| 10000x10000 | sequential | 353.5062 | 568.5423 | 1.61x |
| 10000x10000 | 2 | 185.5299 | 288.6661 | 1.56x |
| 10000x10000 | 4 | 124.9155 | 184.5495 | 1.48x |
| 10000x10000 | 8 | 101.7507 | 156.6727 | 1.54x |
| 10000x10000 | 16 | 101.7207 | 428.6493 | 4.21x |

### Best variant per matrix size

| Matrix size | Language | No threads | Execution Time (ms) | Speedup |
|---|---|---:|---:|---:|
| 10x10 | C++ | sequential | 0.0014 | 1.00 |
| 1000x1000 | C++ | 4 | 2.8105 | 1.27 |
| 10000x10000 | C++ | 16 (8 is equivalent) | 101.72 | 3.48 |

---

## Analysis

### Performance per case

- **10×10, p = 2:** parallel execution is about 1000× slower than sequential. The whole convolution is 100 cells (around a microsecond). Creating 2 threads plus the barrier synchronization costs milliseconds. Parallelism is pointless at this size.
- **1000×1000:** about 1M cells (3.5 ms in C++) is still close to the cost of creating threads and synchronizing on the barrier. C++ gains a little only at p = 4 (1.27×, matching the 4 physical cores) and loses at 8 and 16. Java never gains: its 31 ms sequential time is dominated by the interpreter and JIT warm-up. In each worker thread `filterRow` starts interpreted, so splitting the work does not shorten the warm-up.
- **10000×10000:** here the computation dominates and the speedup is real. It scales almost linearly up to 4 threads (C++ 2.83×, Java 3.08×), then flattens. 8 threads use Hyper-Threading on 4 physical cores, and the kernel becomes **memory-bandwidth bound**: per cell it does 9 multiply-adds but streams 400 MB of input plus row copies. C++ at 16 threads equals 8 threads (3.48×). The 8 extra threads only time-share the same 8 hardware threads.
- **Java, 16 threads, 10000×10000 (428 ms, 1.33×):** this is consistent across all 10 runs (389–499 ms), so it is not noise. With 16 threads on 8 hardware threads, workers are preempted. Every thread must also reach the barrier before any can proceed, so the slowest thread to get scheduled delays everyone. JIT compilation of each thread's hot loop competes with the workers for CPU. **The best Java configuration is p = 8, which equals the number of hardware threads.**

### Java vs C++

- C++ is faster in every configuration.
- On small and medium inputs the gap is large (5–20×). That comes from JVM startup effects inside the timed region: interpreted code before JIT compiles it, and thread creation cost.
- On the large input, once the JIT has compiled the inner loop, the gap shrinks to about **1.5×**, from bounds checks and `int[][]` row indirection in Java versus a flat array in C++. The exception is p = 16, where Java degrades and C++ does not.

### Comparison with Lab 1

Lab 1 needed a second N·M result matrix. Lab 2 does the same work with one matrix and a few row vectors, and stays fast. The 10000×10000, k = 3 sequential C++ time is 354 ms. There is no extra matrix to allocate and page in, and the row copies (`memcpy`, sequential) are cheap. The price of the in-place approach is one barrier per parallel run and one extra row copy per row. For large matrices this cost is negligible.

### Conclusions

1. The in-place algorithm meets the constraint. Auxiliary memory is O(M) sequential and O(p·M) parallel, down from Θ(N·M) in Lab 1, with identical results.
2. A single barrier is enough to make horizontal partitioning race-free.
3. Parallelism only pays off for the large matrix. The best thread count is 4–8 (physical cores to hardware threads). Going beyond the hardware thread count gives nothing in C++ and hurts Java badly.
4. C++ is the faster implementation for every size, by about 1.5× for large inputs.
