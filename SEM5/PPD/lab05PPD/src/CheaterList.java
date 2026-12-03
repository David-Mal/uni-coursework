import java.io.IOException;
import java.io.PrintWriter;
import java.util.TreeSet;
import java.util.concurrent.locks.ReentrantLock;

/** Ids of the students that did not respect the rules (grade -1). */
public class CheaterList {
    private final TreeSet<Integer> ids = new TreeSet<>();
    private final ReentrantLock lock = new ReentrantLock();

    public void add(int id) {
        lock.lock();
        try {
            ids.add(id);
        } finally {
            lock.unlock();
        }
    }

    public boolean contains(int id) {
        lock.lock();
        try {
            return ids.contains(id);
        } finally {
            lock.unlock();
        }
    }

    public void writeToFile(String fileName) throws IOException {
        try (PrintWriter out = new PrintWriter(fileName)) {
            for (int id : ids) {
                out.print(id + "\n");
            }
        }
    }
}
