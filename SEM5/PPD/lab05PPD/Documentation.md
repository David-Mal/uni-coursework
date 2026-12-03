# Laboratory 5 – Fine-grained list, bounded queue, condition variables

## Problem

Same problem as Laboratory 4: 10 files `project1.txt … project10.txt` with lines
`id grade`. The final grade of a student is the sum of the grades divided by 10,
and the result is a list sorted by id with no duplicate ids.

New in Laboratory 5:

* A grade of **-1** means improper AI use. That student must not appear in the
  result (the node is deleted if it already exists) and the id goes into a
  special list of students that did not respect the rules.
* The list uses **fine-grained** (node-level) synchronization.
* The queue has a maximum capacity **MAX**.
* The producer-consumer pattern uses **condition variables**.

Output files: `output/Results.txt` (`id finalGrade`) and `output/Cheaters.txt`
(one id per line).

## Project structure

```
lab05PPD/
  src/
    Entry.java          one (id, grade) pair
    BoundedQueue.java   queue with capacity MAX (lock + 2 condition variables)
    StudentList.java    sorted linked list, one lock per node, sentinel nodes
    CheaterList.java    ids of the students with grade -1
    FileUtil.java       reads a project file
    Sequential.java     sequential version (reference)
    Parallel.java       parallel version: pr readers, pw workers
  scripts/
    generate_data.py    creates the 10 input files
    benchmark.py        compiles, runs all tests, checks results, measures time
  run.bat               runs benchmark.py on Windows
```

## The code

### Entry

A simple class with two fields: `id` and `grade`.

### BoundedQueue – producer-consumer with condition variables

The queue is a circular array of size `MAX`:

* `first` is the position of the next element to take,
* `last` is the position where the next element is put,
* `count` is the number of elements in the queue.

There is one `ReentrantLock` and two condition variables made from it:
`notFull` and `notEmpty`.

* `put(e)` (used by readers): takes the lock; **while** the queue is full it
  waits on `notFull`; puts the element, increments `count` and signals
  `notEmpty`, because a worker may be waiting for an element.
* `take()` (used by workers): takes the lock; **while** the queue is empty it
  waits on `notEmpty`; removes the element, decrements `count` and signals
  `notFull`, because a reader may be waiting for free space.

`await()` is inside a `while`, not an `if`, because after waking up the thread
has to check the condition again (another thread may have taken the place or
the element first, and spurious wake-ups are possible).

### StudentList – fine-grained synchronization

Every node contains the data (`id`, `total`), the reference `next` and its own
lock `ReentrantLock lock`.

The list has two sentinel nodes without information:

* `head` with id `Integer.MIN_VALUE`,
* `tail` with id `Integer.MAX_VALUE`.

Because of them every real node always has a node before and after it, so
insertion and deletion never need special cases for the start or the end of
the list.

The only method is `process(Entry e)`. It walks through the list using
**hand-over-hand locking**:

1. lock `head` (`pred`) and the next node (`curr`);
2. while `curr.id < e.id`: unlock `pred`, move forward by one node
   (`pred = curr`, `curr = curr.next`) and lock the new `curr`.

So a thread always holds at most two locks, `pred` and `curr`, and other
threads can work at the same time in other parts of the list. When the loop
stops, `pred.id < e.id <= curr.id`, and both nodes are locked. Then:

| Situation | Action |
|---|---|
| `grade == -1` | add id to `CheaterList`; if `curr.id == id`, delete it: `pred.next = curr.next` |
| id is already in `CheaterList` | ignore the grade |
| `curr.id == id` | add the grade to `curr.total` |
| otherwise | create a new node between `pred` and `curr` |

At the end the two locks are released in `finally`.

**Two workers with the same id.** Every operation for an id stops at the same
place in the list: just before the position of that id. To get there, a thread
must hold the lock of `pred`, the node right before the position. So two
workers with the same id cannot be at that place at the same time; the second
one waits until the first one releases the locks. Because of this:

* two grades for a new id cannot create two nodes with that id;
* two grades for the same id cannot lose one of the additions;
* if one worker processes `-1` and another one a normal grade for the same id,
  either the node is added first and then deleted, or the id is already in
  `CheaterList` when the normal grade comes and the grade is ignored. In both
  cases the student does not appear in the result.

The id is added to `CheaterList` **while** the locks are held, so no other
worker can insert the id again after it was deleted.

A deleted node cannot be locked by another thread: to lock a node a thread
first needs the lock of the node before it, and that is `pred`, which is held
during the deletion.

`writeToFile` is called only after all workers have finished, so it does not
need locks. It skips the two sentinels.

### CheaterList

A sorted set (`TreeSet`) protected by one lock. It has `add`, `contains` and
`writeToFile`. It is small and used rarely, so a single lock is enough.

### Sequential

Reads the 10 files one after another and calls `list.process(e)` for every
line, then writes both files. It is used as the reference result and for
`T_sequential`.

### Parallel

Run with `java -cp build Parallel <pr> <pw> <MAX>`.

1. Creates the queue with capacity `MAX`, the cheater list and the student list.
2. Starts `pw` worker threads. A worker takes an element from the queue and
   calls `list.process(e)` until it receives `STOP`.
3. Starts `pr - 1` reader threads; the **main thread is also a reader**.
   Reader `k` reads files `k+1, k+1+pr, k+1+2·pr, …`, so the 10 files are split
   between readers.
4. The main thread waits (`join`) for the other readers.
5. An empty queue does not mean the work is finished (a reader may still be
   reading), so after **all** readers are done the main thread puts one `STOP`
   element in the queue for every worker.
6. Waits for the workers, then writes `Results.txt` and `Cheaters.txt`.

The measured time includes reading the files and writing the results.

No executors are used, only `Thread`.

## Testing

* `generate_data.py`: 300 students, each file has between 250 and 300 entries,
  about 1% of the grades are -1 (fixed seed, so the data is always the same).
* `benchmark.py`:
  * compiles the code and runs the sequential version once to get the reference
    `Results.txt` and `Cheaters.txt`;
  * runs every configuration 10 times: MAX = 20, 50; pr = 2, 4, 6; pw = 2, 4, 12;
  * after **every** run it compares both output files with the reference;
    all 180 parallel runs gave the correct result;
  * computes the average time and `T_sequential / T_parallel`.

The generated data has 26 grades of -1 for 25 different students, so the
result contains 300 − 25 = 275 students.

## Results (Windows 10, Java 21, average of 10 runs)

Sequential: **119.265 ms**

| MAX | pr | pw | Avg (ms) | T_seq / T_par |
|---:|---:|---:|---:|---:|
| 20 | 2 | 2 | 124.483 | 0.958 |
| 20 | 2 | 4 | 120.964 | 0.986 |
| 20 | 2 | 12 | 127.274 | 0.937 |
| 20 | 4 | 2 | 127.037 | 0.939 |
| 20 | 4 | 4 | 117.853 | 1.012 |
| 20 | 4 | 12 | 123.635 | 0.965 |
| 20 | 6 | 2 | 128.507 | 0.928 |
| 20 | 6 | 4 | 134.159 | 0.889 |
| 20 | 6 | 12 | 125.819 | 0.948 |
| 50 | 2 | 2 | 126.578 | 0.942 |
| 50 | 2 | 4 | 120.108 | 0.993 |
| 50 | 2 | 12 | 122.093 | 0.977 |
| 50 | 4 | 2 | 120.099 | 0.993 |
| 50 | 4 | 4 | 121.237 | 0.984 |
| 50 | 4 | 12 | 126.232 | 0.945 |
| 50 | 6 | 2 | 127.026 | 0.939 |
| 50 | 6 | 4 | 122.255 | 0.976 |
| 50 | 6 | 12 | 124.394 | 0.959 |

## Analysis

The parallel version is about as fast as the sequential one (ratio between 0.89
and 1.01). The reasons:

* The input is small (about 2,800 lines), so most of the time is JVM start-up,
  thread creation and file reading, not the work on the list.
* Hand-over-hand locking takes and releases a lock for every node it passes.
  With about 275 nodes, one insertion can mean hundreds of lock operations, so
  it costs more than a simple walk through the list.
* Workers start from `head` and go through the same first nodes, so they wait
  for each other there.
* More threads than CPU cores (pr = 6, pw = 12) only add context switches.
* MAX = 50 is a bit more stable than MAX = 20: with a larger queue readers wait
  less often on `notFull`.

Fine-grained locking would help more with a much longer list and more work per
element, where several workers could really modify different parts of the list
at the same time.

## How to run (Windows 10, JDK and Python in PATH)

Everything (generate data, compile, test, measure):

```
run.bat
```

Manually, from the `lab05PPD` folder:

```
python scripts\generate_data.py
mkdir build output
javac -d build src\*.java
java -cp build Sequential
java -cp build Parallel 4 4 50
```

In IntelliJ IDEA: open the `lab05PPD` folder, mark `src` as *Sources Root*,
set the *Working directory* of the run configuration to the `lab05PPD` folder,
and for `Parallel` set *Program arguments*, for example `4 4 50` (pr pw MAX).
