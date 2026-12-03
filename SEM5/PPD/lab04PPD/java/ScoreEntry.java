/** Immutable (studentId, score) pair read from a project file. */
public final class ScoreEntry {
    public final int studentId;
    public final int score;

    public ScoreEntry(int studentId, int score) {
        this.studentId = studentId;
        this.score = score;
    }
}
