import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.ReentrantLock;

/**
 * Queue with a maximum capacity, implemented as a circular array.
 * Producer-consumer synchronization with one lock and two condition variables.
 */
public class BoundedQueue {
    private final Entry[] items;
    private int first = 0;   // index of the next element to take
    private int last = 0;    // index where the next element is put
    private int count = 0;   // number of elements currently in the queue

    private final ReentrantLock lock = new ReentrantLock();
    private final Condition notFull = lock.newCondition();
    private final Condition notEmpty = lock.newCondition();

    public BoundedQueue(int capacity) {
        items = new Entry[capacity];
    }

    /** Producer: waits while the queue is full. */
    public void put(Entry e) throws InterruptedException {
        lock.lock();
        try {
            while (count == items.length) {
                notFull.await();
            }
            items[last] = e;
            last = (last + 1) % items.length;
            count++;
            notEmpty.signal();
        } finally {
            lock.unlock();
        }
    }

    /** Consumer: waits while the queue is empty. */
    public Entry take() throws InterruptedException {
        lock.lock();
        try {
            while (count == 0) {
                notEmpty.await();
            }
            Entry e = items[first];
            items[first] = null;
            first = (first + 1) % items.length;
            count--;
            notFull.signal();
            return e;
        } finally {
            lock.unlock();
        }
    }
}
