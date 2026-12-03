import java.util.concurrent.Semaphore;

/**
 * Unbounded FIFO queue written from scratch (no built-in synchronized
 * collection). Producer/consumer coordination uses semaphores only.
 */
public class ScoreBuffer {

    private static final class Link {
        final ScoreEntry value;
        Link next;

        Link(ScoreEntry value) {
            this.value = value;
        }
    }

    private Link front;
    private Link back;

    private final Semaphore exclusive = new Semaphore(1);   // protects front/back
    private final Semaphore filledSlots = new Semaphore(0); // number of queued items

    public void enqueue(ScoreEntry entry) throws InterruptedException {
        Link link = new Link(entry);

        exclusive.acquire();
        try {
            if (back == null) {
                front = link;
            } else {
                back.next = link;
            }
            back = link;
        } finally {
            exclusive.release();
        }

        filledSlots.release();
    }

    /** Blocks while the buffer is empty. */
    public ScoreEntry dequeue() throws InterruptedException {
        filledSlots.acquire();

        exclusive.acquire();
        try {
            Link link = front;
            front = link.next;
            if (front == null) {
                back = null;
            }
            return link.value;
        } finally {
            exclusive.release();
        }
    }
}
