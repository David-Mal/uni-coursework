import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

public class FileUtil {
    public static final int PROJECTS = 10;

    public static String projectFile(int n) {
        return "data/project" + n + ".txt";
    }

    /** Reads all "id grade" lines of a file. */
    public static List<Entry> read(String fileName) throws IOException {
        List<Entry> result = new ArrayList<>();
        try (BufferedReader in = new BufferedReader(new FileReader(fileName))) {
            String line;
            while ((line = in.readLine()) != null) {
                line = line.trim();
                if (line.isEmpty()) continue;
                String[] parts = line.split("\\s+");
                result.add(new Entry(Integer.parseInt(parts[0]), Integer.parseInt(parts[1])));
            }
        }
        return result;
    }
}
