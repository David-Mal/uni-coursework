/**
 * Parallel version.
 * Usage: java Parallel <pr> <pw> <MAX>
 *   pr  = reader threads (the main thread is one of them)
 *   pw  = worker threads
 *   MAX = capacity of the queue
 */
public class Parallel {

    // marks the end of the input for a worker
    private static final Entry STOP = new Entry(-100, -100);

    private static BoundedQueue queue;
    private static CheaterList cheaters;
    private static StudentList list;

    /** Reader number k reads files k+1, k+1+pr, k+1+2*pr, ... */
    private static void reader(int k, int pr) {
        try {
            for (int n = k + 1; n <= FileUtil.PROJECTS; n += pr) {
                for (Entry e : FileUtil.read(FileUtil.projectFile(n))) {
                    queue.put(e);
                }
            }
        } catch (Exception ex) {
            throw new RuntimeException(ex);
        }
    }

    private static void worker() {
        try {
            while (true) {
                Entry e = queue.take();
                if (e == STOP) {
                    break;
                }
                list.process(e);
            }
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
        }
    }

    public static void main(String[] args) throws Exception {
        int pr = Integer.parseInt(args[0]);
        int pw = Integer.parseInt(args[1]);
        int max = Integer.parseInt(args[2]);

        long start = System.nanoTime();

        queue = new BoundedQueue(max);
        cheaters = new CheaterList();
        list = new StudentList(cheaters);

        Thread[] workers = new Thread[pw];
        for (int i = 0; i < pw; i++) {
            workers[i] = new Thread(Parallel::worker);
            workers[i].start();
        }

        Thread[] readers = new Thread[pr - 1];
        for (int i = 0; i < pr - 1; i++) {
            int k = i + 1;
            readers[i] = new Thread(() -> reader(k, pr));
            readers[i].start();
        }

        reader(0, pr); // the main thread is also a reader

        for (Thread t : readers) {
            t.join();
        }

        // An empty queue does not mean the work is done, so the workers
        // stop only when they receive STOP, sent after all readers finished.
        for (int i = 0; i < pw; i++) {
            queue.put(STOP);
        }

        for (Thread t : workers) {
            t.join();
        }

        list.writeToFile("output/Results.txt");
        cheaters.writeToFile("output/Cheaters.txt");

        System.out.println((System.nanoTime() - start) / 1_000_000.0);
    }
}
