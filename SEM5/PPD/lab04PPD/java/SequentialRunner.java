import java.io.BufferedReader;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;

/** Method A: single-threaded computation of the final grades. */
public class SequentialRunner {

    static final int PROJECT_COUNT = 10;

    public static void main(String[] args) throws IOException {
        long t0 = System.nanoTime();

        SortedScoreList list = new SortedScoreList();

        for (int n = 1; n <= PROJECT_COUNT; n++) {
            try (BufferedReader in = Files.newBufferedReader(
                    Paths.get("data", "project" + n + ".txt"), StandardCharsets.UTF_8)) {
                String line;
                while ((line = in.readLine()) != null) {
                    line = line.trim();
                    if (line.isEmpty()) continue;
                    String[] fields = line.split("\\s+");
                    list.accumulate(new ScoreEntry(
                            Integer.parseInt(fields[0]), Integer.parseInt(fields[1])));
                }
            }
        }

        list.saveTo("output/Results.txt");

        System.out.println((System.nanoTime() - t0) / 1_000_000.0);
    }
}
