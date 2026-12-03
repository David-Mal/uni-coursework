/** Sequential version, used as reference for correctness and time. */
public class Sequential {
    public static void main(String[] args) throws Exception {
        long start = System.nanoTime();

        CheaterList cheaters = new CheaterList();
        StudentList list = new StudentList(cheaters);

        for (int n = 1; n <= FileUtil.PROJECTS; n++) {
            for (Entry e : FileUtil.read(FileUtil.projectFile(n))) {
                list.process(e);
            }
        }

        list.writeToFile("output/Results.txt");
        cheaters.writeToFile("output/Cheaters.txt");

        System.out.println((System.nanoTime() - start) / 1_000_000.0);
    }
}
