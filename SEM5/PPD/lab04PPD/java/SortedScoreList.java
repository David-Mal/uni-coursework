import java.io.IOException;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.concurrent.locks.ReentrantLock;

/**
 * Singly linked list ordered by student id, with unique ids.
 * Thread-safe through a single lock that covers the whole list.
 */
public class SortedScoreList {

    private static final class Cell {
        final int studentId;
        int total;
        Cell next;

        Cell(int studentId, int total) {
            this.studentId = studentId;
            this.total = total;
        }
    }

    private Cell first;
    private final ReentrantLock listLock = new ReentrantLock();

    /** Adds the score to an existing student or inserts a new one in order. */
    public void accumulate(ScoreEntry entry) {
        listLock.lock();
        try {
            Cell before = null;
            Cell cursor = first;

            while (cursor != null && cursor.studentId < entry.studentId) {
                before = cursor;
                cursor = cursor.next;
            }

            if (cursor != null && cursor.studentId == entry.studentId) {
                cursor.total += entry.score;
                return;
            }

            Cell created = new Cell(entry.studentId, entry.score);
            created.next = cursor;
            if (before == null) {
                first = created;
            } else {
                before.next = created;
            }
        } finally {
            listLock.unlock();
        }
    }

    /** Writes "id finalGrade" lines (total / 10) in id order. */
    public void saveTo(String path) throws IOException {
        listLock.lock();
        try (PrintWriter out = new PrintWriter(
                Files.newBufferedWriter(Paths.get(path), StandardCharsets.UTF_8))) {
            for (Cell c = first; c != null; c = c.next) {
                out.print(c.studentId + " " + (c.total / 10.0) + "\n");
            }
        } finally {
            listLock.unlock();
        }
    }
}
