import java.io.*;
import java.util.concurrent.BrokenBarrierException;
import java.util.concurrent.CyclicBarrier;

public class Main {

    // Lab 2 only requires a 3x3 kernel
    static final int KERNEL_DIM = 3;

    // Grid dimensions
    static int height, width;

    // The ONLY matrix in the program. The convolution is applied in place,
    // so this ends up holding the filtered image.
    static int[][] grid;

    // 3x3 kernel, kept in plain fields for a tight inner loop
    static int k00, k01, k02, k10, k11, k12, k20, k21, k22;


    // ======================================================
    // I/O: buffered integer reader (constant extra memory)
    // ======================================================

    static class IntReader implements Closeable {
        private final InputStream in;
        private final byte[] buf = new byte[1 << 16];
        private int pos = 0, len = 0;

        IntReader(String path) throws FileNotFoundException {
            in = new FileInputStream(path);
        }

        private int peek() throws IOException {
            if (pos == len) {
                len = in.read(buf, 0, buf.length);
                pos = 0;
                if (len <= 0) return -1;
            }
            return buf[pos];
        }

        int nextInt() throws IOException {
            int c = peek();
            while (c != -1 && (c < '0' || c > '9') && c != '-') { pos++; c = peek(); }
            if (c == -1) throw new EOFException("Unexpected end of date.txt");

            boolean neg = false;
            if (c == '-') { neg = true; pos++; c = peek(); }

            int val = 0;
            while (c >= '0' && c <= '9') {
                val = val * 10 + (c - '0');
                pos++;
                c = peek();
            }
            return neg ? -val : val;
        }

        @Override
        public void close() throws IOException {
            in.close();
        }
    }


    // ======================================================
    // I/O: read matrix and kernel from date.txt
    // ======================================================

    static void parseInputs() throws IOException {
        try (IntReader in = new IntReader("date.txt")) {
            height = in.nextInt();
            width  = in.nextInt();

            if (height <= 0 || width <= 0)
                throw new IllegalArgumentException("Invalid matrix dimensions.");

            grid = new int[height][width];
            for (int r = 0; r < height; r++)
                for (int c = 0; c < width; c++)
                    grid[r][c] = in.nextInt();

            if (in.nextInt() != KERNEL_DIM)
                throw new IllegalArgumentException("Kernel size must be 3.");

            k00 = in.nextInt(); k01 = in.nextInt(); k02 = in.nextInt();
            k10 = in.nextInt(); k11 = in.nextInt(); k12 = in.nextInt();
            k20 = in.nextInt(); k21 = in.nextInt(); k22 = in.nextInt();
        }
    }


    // ======================================================
    // I/O: write the (now filtered) grid to output.txt
    // ======================================================

    static void flushOutput() throws IOException {
        try (PrintWriter out = new PrintWriter(
                new BufferedWriter(new FileWriter("output.txt"), 1 << 16))) {

            out.print(height + " " + width + "\n");

            StringBuilder line = new StringBuilder();
            for (int r = 0; r < height; r++) {
                line.setLength(0);
                for (int c = 0; c < width; c++) {
                    if (c > 0) line.append(' ');
                    line.append(grid[r][c]);
                }
                line.append('\n');
                out.write(line.toString());
            }
        }
    }


    // ======================================================
    // Core: filter one row
    //   up / mid / down hold ORIGINAL values of rows i-1, i, i+1
    //   out is row i of the grid (never aliases up/mid/down)
    //   Columns are clamped to the border (replication)
    // ======================================================

    static void filterRow(int[] up, int[] mid, int[] down, int[] out) {
        final int last = width - 1;

        for (int c = 0; c < width; c++) {
            int cl = c > 0    ? c - 1 : 0;
            int cr = c < last ? c + 1 : last;

            out[c] = k00 * up[cl]   + k01 * up[c]   + k02 * up[cr]
                   + k10 * mid[cl]  + k11 * mid[c]  + k12 * mid[cr]
                   + k20 * down[cl] + k21 * down[c] + k22 * down[cr];
        }
    }

    static void copyRow(int r, int[] dst) {
        System.arraycopy(grid[r], 0, dst, 0, width);
    }


    // ======================================================
    // Strategy: sequential, in place, two row buffers O(m)
    //   prev = original row i-1, curr = original row i
    //   row i+1 is still untouched in the grid when row i is written
    // ======================================================

    static void serialPass() {
        int[] prev = new int[width];
        int[] curr = new int[width];

        copyRow(0, prev);   // virtual row -1 == row 0

        for (int r = 0; r < height; r++) {
            copyRow(r, curr);
            int[] down = (r + 1 < height) ? grid[r + 1] : curr;
            filterRow(prev, curr, down, grid[r]);

            int[] tmp = prev; prev = curr; curr = tmp;
        }
    }


    // ======================================================
    // Strategy: horizontal bands, in place, three row buffers per thread
    //   Each thread first saves the halo rows bordering its band
    //   (row lo-1 belongs to the thread above, row hi to the one below).
    //   A barrier guarantees every halo is saved before anyone writes.
    // ======================================================

    static void bandWorker(int lo, int hi, CyclicBarrier barrier) {
        int[] prev   = new int[width];
        int[] curr   = new int[width];
        int[] bottom = new int[width];

        if (lo < hi) {
            copyRow(Math.max(lo - 1, 0),      prev);
            copyRow(Math.min(hi, height - 1), bottom);
        }

        try {
            barrier.await();
        } catch (InterruptedException | BrokenBarrierException e) {
            throw new RuntimeException(e);
        }

        for (int r = lo; r < hi; r++) {
            copyRow(r, curr);
            int[] down = (r + 1 < hi) ? grid[r + 1] : bottom;
            filterRow(prev, curr, down, grid[r]);

            int[] tmp = prev; prev = curr; curr = tmp;
        }
    }

    static void launchRowWorkers(int nThreads) throws InterruptedException {
        CyclicBarrier barrier = new CyclicBarrier(nThreads);
        Thread[] workers = new Thread[nThreads];

        for (int t = 0; t < nThreads; t++) {
            final int lo = (int) ((long) t       * height / nThreads);
            final int hi = (int) ((long) (t + 1) * height / nThreads);
            workers[t] = new Thread(() -> bandWorker(lo, hi, barrier));
            workers[t].start();
        }

        for (Thread w : workers)
            w.join();
    }


    // ======================================================
    // Entry point
    // ======================================================

    public static void main(String[] args) throws Exception {

        if (args.length != 2) {
            System.out.println("Usage: java Main <method> <threads>");
            System.out.println("  method: sequential | horizontal");
            return;
        }

        String strategy    = args[0];
        int    threadCount = Integer.parseInt(args[1]);

        if (threadCount < 1) {
            System.out.println("Thread count must be at least 1.");
            return;
        }

        if (!strategy.equals("sequential") && !strategy.equals("horizontal")) {
            System.out.println("Unknown method: " + strategy);
            return;
        }

        parseInputs();

        long t0 = System.nanoTime();

        if (strategy.equals("sequential")) serialPass();
        else                               launchRowWorkers(threadCount);

        long t1 = System.nanoTime();

        double elapsed = (t1 - t0) / 1_000_000.0;

        flushOutput();

        System.out.println("Execution time: " + elapsed + " ms");
    }
}
