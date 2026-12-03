import java.io.BufferedReader;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;

/**
 * Method B1: p threads in total, of which pr are readers (producers; the
 * main thread is one of them) and p - pr are workers (consumers).
 * No executors are used.
 */
public class ParallelRunner {

    private static final int PROJECT_COUNT = SequentialRunner.PROJECT_COUNT;

    private static final ScoreBuffer buffer = new ScoreBuffer();
    private static final SortedScoreList totals = new SortedScoreList();

    /** End marker: tells a worker that nothing else will arrive. */
    private static final ScoreEntry END_MARK = new ScoreEntry(-1, -1);

    /** Producer: handles files readerIndex+1, readerIndex+1+readerCount, ... */
    private static void produce(int readerIndex, int readerCount) {
        try {
            for (int n = readerIndex + 1; n <= PROJECT_COUNT; n += readerCount) {
                try (BufferedReader in = Files.newBufferedReader(
                        Paths.get("data", "project" + n + ".txt"), StandardCharsets.UTF_8)) {
                    String line;
                    while ((line = in.readLine()) != null) {
                        line = line.trim();
                        if (line.isEmpty()) continue;
                        String[] fields = line.split("\\s+");
                        buffer.enqueue(new ScoreEntry(
                                Integer.parseInt(fields[0]), Integer.parseInt(fields[1])));
                    }
                }
            }
        } catch (IOException | InterruptedException e) {
            throw new RuntimeException(e);
        }
    }

    /** Consumer: runs until it receives the end marker. */
    private static void consume() {
        try {
            for (;;) {
                ScoreEntry entry = buffer.dequeue();
                if (entry == END_MARK) {
                    return;
                }
                totals.accumulate(entry);
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    public static void main(String[] args) throws Exception {
        int p = Integer.parseInt(args[0]);
        int readerCount = Integer.parseInt(args[1]);
        int workerCount = p - readerCount;
        if (readerCount < 1 || workerCount < 1) {
            System.err.println("Need pr >= 1 and p > pr");
            System.exit(2);
        }

        long t0 = System.nanoTime();

        Thread[] workers = new Thread[workerCount];
        for (int i = 0; i < workerCount; i++) {
            workers[i] = new Thread(ParallelRunner::consume, "worker-" + i);
            workers[i].start();
        }

        Thread[] extraReaders = new Thread[readerCount - 1];
        for (int i = 0; i < extraReaders.length; i++) {
            final int index = i + 1;
            extraReaders[i] = new Thread(() -> produce(index, readerCount), "reader-" + index);
            extraReaders[i].start();
        }

        try {
            produce(0, readerCount); // the main thread is also a reader
            for (Thread t : extraReaders) {
                t.join();
            }
        } finally {
            // One end marker per worker, sent only after every reader is done
            // (an empty buffer alone does not mean the input is exhausted).
            for (int i = 0; i < workerCount; i++) {
                buffer.enqueue(END_MARK);
            }
        }

        for (Thread t : workers) {
            t.join();
        }

        totals.saveTo("output/Results.txt");

        System.out.println((System.nanoTime() - t0) / 1_000_000.0);
    }
}
