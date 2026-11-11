import random
from pathlib import Path


# Matrix dimensions (kernel is always 3x3 in Lab 2)
tests = [
    (10, 10),
    (1000, 1000),
    (10000, 10000),
]

KERNEL_SIZE = 3

# Main project directory
project_dir = Path(__file__).resolve().parent.parent
inputs_dir = project_dir / "inputs"

DIGITS = "0123456789"


def generate_date_file(folder, n, m, k):
    # Single input file: "N M", N rows of the matrix, then "k" and the kernel
    file_path = folder / "date.txt"

    with open(file_path, "w") as file:
        file.write(f"{n} {m}\n")

        for _ in range(n):
            file.write(" ".join(random.choices(DIGITS, k=m)) + "\n")

        file.write(f"{k}\n")

        for _ in range(k):
            file.write(" ".join(random.choices(DIGITS, k=k)) + "\n")


def main():
    random.seed(42)

    for n, m in tests:
        folder = inputs_dir / f"{n}x{m}"
        folder.mkdir(parents=True, exist_ok=True)

        print(f"Generating {n}x{m}...")

        generate_date_file(folder, n, m, KERNEL_SIZE)

        print(f"Saved in inputs/{n}x{m}/date.txt")

    print("All input files generated!")


if __name__ == "__main__":
    main()
