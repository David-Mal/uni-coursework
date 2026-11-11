import csv
from pathlib import Path


project_dir = Path(__file__).resolve().parent.parent
results_dir = project_dir / "results"

MATRIX_ORDER = ["10x10", "1000x1000", "10000x10000"]


def read_csv(filename):
    with open(results_dir / filename, newline="") as file:
        return list(csv.DictReader(file))


def print_table(title, rows, with_alloc):
    print(f"\n### {title}\n")

    if with_alloc:
        print("| Matrix size | Allocation Type | No threads | Execution Time (ms) | Speedup (Tseq/Tpar) |")
        print("|---|---|---:|---:|---:|")
    else:
        print("| Matrix size | No threads | Execution Time (ms) | Speedup (Tseq/Tpar) |")
        print("|---|---:|---:|---:|")

    for row in rows:
        threads = "sequential" if row["Method"] == "sequential" else row["No threads"]
        time = float(row["Execution Time"])
        speedup = float(row["Speedup"])

        if with_alloc:
            print(f"| {row['Matrix size']} | {row['Allocation Type']} | {threads} | {time:.4f} | {speedup:.2f} |")
        else:
            print(f"| {row['Matrix size']} | {threads} | {time:.4f} | {speedup:.2f} |")


def print_comparison(cpp, java):
    print("\n### Java vs C++\n")
    print("| Matrix size | No threads | C++ (ms) | Java (ms) | Java / C++ |")
    print("|---|---:|---:|---:|---:|")

    java_by_key = {(r["Matrix size"], r["Method"], r["No threads"]): r for r in java}

    for row in cpp:
        key = (row["Matrix size"], row["Method"], row["No threads"])
        if key not in java_by_key:
            continue

        c = float(row["Execution Time"])
        j = float(java_by_key[key]["Execution Time"])
        threads = "sequential" if row["Method"] == "sequential" else row["No threads"]
        ratio = j / c if c > 0 else 0.0

        print(f"| {row['Matrix size']} | {threads} | {c:.4f} | {j:.4f} | {ratio:.2f}x |")


def print_best(cpp, java):
    print("\n### Best variant per matrix size\n")
    print("| Matrix size | Language | No threads | Execution Time (ms) | Speedup |")
    print("|---|---|---:|---:|---:|")

    for row in cpp:
        row["Language"] = "C++"
    for row in java:
        row["Language"] = "Java"

    for matrix in MATRIX_ORDER:
        rows = [r for r in cpp + java if r["Matrix size"] == matrix]
        if not rows:
            continue

        best = min(rows, key=lambda r: float(r["Execution Time"]))
        threads = "sequential" if best["Method"] == "sequential" else best["No threads"]

        print(f"| {matrix} | {best['Language']} | {threads} | "
              f"{float(best['Execution Time']):.4f} | {float(best['Speedup']):.2f} |")


def main():
    cpp = read_csv("cpp_results.csv")
    java = read_csv("java_results.csv")

    print_table("Java", java, with_alloc=False)
    print_table("C++", cpp, with_alloc=True)
    print_comparison(cpp, java)
    print_best(cpp, java)


if __name__ == "__main__":
    main()
