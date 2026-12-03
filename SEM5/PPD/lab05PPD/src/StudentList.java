import java.io.IOException;
import java.io.PrintWriter;
import java.util.concurrent.locks.ReentrantLock;

/**
 * Linked list ordered by id, with no duplicate ids.
 * Fine-grained synchronization: every node has its own lock and the list is
 * traversed hand-over-hand (lock the next node, then release the previous one).
 * Two sentinel nodes (head and tail) hold no data and are never removed.
 */
public class StudentList {

    private static class Node {
        final int id;
        int total;
        Node next;
        final ReentrantLock lock = new ReentrantLock();

        Node(int id, int total) {
            this.id = id;
            this.total = total;
        }
    }

    private final Node head = new Node(Integer.MIN_VALUE, 0);
    private final Node tail = new Node(Integer.MAX_VALUE, 0);
    private final CheaterList cheaters;

    public StudentList(CheaterList cheaters) {
        this.cheaters = cheaters;
        head.next = tail;
    }

    /**
     * Processes one (id, grade) pair.
     *  - grade == -1: the id goes into the cheater list and its node is deleted
     *  - id already a cheater: the grade is ignored
     *  - node exists: the grade is added to it
     *  - otherwise: a new node is inserted at its sorted position
     */
    public void process(Entry e) {
        Node pred = head;
        pred.lock.lock();
        Node curr = pred.next;
        curr.lock.lock();
        try {
            // hand-over-hand: move until curr.id >= e.id
            while (curr.id < e.id) {
                pred.lock.unlock();
                pred = curr;
                curr = curr.next;
                curr.lock.lock();
            }

            // Here pred and curr are locked and pred.id < e.id <= curr.id.
            // Every operation for this id must pass through the same place,
            // so two workers with the same id cannot interfere.

            if (e.grade == -1) {
                cheaters.add(e.id);
                if (curr.id == e.id) {
                    pred.next = curr.next; // delete
                }
                return;
            }

            if (cheaters.contains(e.id)) {
                return;
            }

            if (curr.id == e.id) {
                curr.total += e.grade; // set
            } else {
                Node node = new Node(e.id, e.grade); // insert
                node.next = curr;
                pred.next = node;
            }
        } finally {
            curr.lock.unlock();
            pred.lock.unlock();
        }
    }

    /** Called after all threads have finished, so no locking is needed. */
    public void writeToFile(String fileName) throws IOException {
        try (PrintWriter out = new PrintWriter(fileName)) {
            for (Node n = head.next; n != tail; n = n.next) {
                out.print(n.id + " " + (n.total / 10.0) + "\n");
            }
        }
    }
}
