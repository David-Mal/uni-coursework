#!/bin/bash

# Runs one configuration 10 times inside build/<lang>/ and prints the mean time.
# The caller must have staged date.txt and expected.txt (the sequential output)
# in that directory beforehand.

set -e

language=$1
method=$2
threads=$3
runs=10

project_dir="$(cd "$(dirname "$0")/.." && pwd)"
work_dir="$project_dir/build/$language"

if [ "$language" = "cpp" ]; then
    command=("$project_dir/build/main" "$method" "$threads")
elif [ "$language" = "java" ]; then
    command=(java -Xmx3g -cp "$project_dir/build/java" Main "$method" "$threads")
else
    echo "Invalid language!" >&2
    exit 1
fi

total=0

for ((i=1; i<=runs; i++)); do

    result=$(cd "$work_dir" && "${command[@]}")

    time=$(echo "$result" | awk '/Execution time:/ {print $3}')

    if [ -z "$time" ]; then
        echo "Could not read execution time!" >&2
        exit 1
    fi

    # Verify correctness against the sequential reference
    if ! cmp -s "$work_dir/expected.txt" "$work_dir/output.txt"; then
        echo "Incorrect result: $language $method $threads" >&2
        exit 1
    fi

    total=$(awk -v a="$total" -v b="$time" 'BEGIN {print a+b}')

    echo "  Run $i: $time ms (verified)" >&2
done

average=$(awk -v total="$total" -v runs="$runs" \
    'BEGIN {printf "%.6f", total/runs}')

echo "$average"
