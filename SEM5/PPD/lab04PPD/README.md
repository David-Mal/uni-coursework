# Laboratory 4 – Producer-Consumer (Java, Windows 10)

Final grade of each of 100 students = sum of the grades from 10 optional
projects (`data/project1.txt` … `project10.txt`, lines `ID grade`) divided by 10.
The result is written to `output/Results.txt`, sorted by ID.

## Layout

| Path | Content |
|---|---|
| `java/ScoreEntry.java` | immutable (ID, grade) pair |
| `java/SortedScoreList.java` | linked list ordered by ID, unique IDs, one lock over the whole list |
| `java/ScoreBuffer.java` | unbounded linked queue written by hand, synchronised with semaphores only |
| `java/SequentialRunner.java` | Method A |
| `java/ParallelRunner.java` | Method B1: `p` threads, `pr` readers (main thread is one), `p - pr` workers; no executors |
| `tools/make_input.py` | generates the input files (100 students, 70–100 grades per file) |
| `tools/benchmark.py` | compiles, runs every configuration 10 times, checks each result against the sequential one |
| `tools/summarize.py` | averages and ratio `T_sequential / T_parallel` |
| `run_all.bat` | runs benchmark + summary |

## Design notes

* **Queue**: head/tail protected by a binary semaphore (`exclusive`); a counting
  semaphore (`filledSlots`) makes workers wait when the queue is empty. No
  condition variables and no built-in synchronised collection.
* **List**: `accumulate` locks the entire list, finds the sorted position and
  either adds the grade to the existing ID or inserts a new node.
* **Termination**: an empty queue does not mean the input is finished, so after
  all readers have been joined the main thread enqueues one `END_MARK` per
  worker; each worker stops when it dequeues one.
* The measured time includes reading the files and writing `Results.txt`.

## Running (Windows 10, JDK + Python on PATH)

```bat
run_all.bat
```

or manually, from this folder:

```bat
python tools\make_input.py
mkdir build output
javac -d build java\*.java
java -cp build SequentialRunner
java -cp build ParallelRunner 8 3
```

## Results (10 runs per configuration, average)

| Method | p | p_r | p_w | Avg (ms) | T_seq / T_par |
|---|---:|---:|---:|---:|---:|
| Sequential | 1 | – | – | 76.155 | 1.0000 |
| Parallel | 4 | 2 | 2 | 76.798 | 0.9916 |
| Parallel | 8 | 2 | 6 | 74.681 | 1.0197 |
| Parallel | 16 | 2 | 14 | 80.843 | 0.9420 |
| Parallel | 4 | 3 | 1 | 73.041 | 1.0426 |
| Parallel | 8 | 3 | 5 | 69.606 | 1.0941 |
| Parallel | 16 | 3 | 13 | 75.214 | 1.0125 |

Times were measured on Windows 10 and vary between machines and runs.

## Analysis

The ratio stays close to 1. The input is tiny (about 830 lines), so JVM
thread start-up and semaphore hand-offs cost about as much as the work saved.
More workers do not help because each insertion locks the whole list, so only
one worker modifies it at a time; with 16 threads the extra contention makes
the result slightly worse than with 8. Three readers do a little better than
two because reading is the part that really runs in parallel.
