#!/bin/bash

set -e

project_dir="$(cd "$(dirname "$0")/.." && pwd)"
results_dir="$project_dir/results"

mkdir -p "$results_dir" "$project_dir/build/java" "$project_dir/build/cpp"

cpp_csv="$results_dir/cpp_results.csv"
java_csv="$results_dir/java_results.csv"

# CSV headers
echo "Matrix size,Allocation Type,Method,No threads,Execution Time,Speedup" > "$cpp_csv"
echo "Matrix size,Method,No threads,Execution Time,Speedup" > "$java_csv"

# Compile C++
echo "Compiling C++..."
g++ -std=c++11 -O2 -pthread \
    "$project_dir/cpp/main.cpp" \
    -o "$project_dir/build/main"

# Compile Java
echo "Compiling Java..."
javac -d "$project_dir/build/java" \
    "$project_dir/java/Main.java"

# Matrix configurations (kernel is always 3x3)
tests=(
    "10x10"
    "1000x1000"
    "10000x10000"
)

# Allow running only one selected test
if [ -n "$1" ]; then
    tests=("$1")
fi

# Stage date.txt and produce expected.txt with one sequential run
prepare_reference() {
    local language=$1
    local test_name=$2
    local work_dir="$project_dir/build/$language"

    cp "$project_dir/inputs/$test_name/date.txt" "$work_dir/"

    if [ "$language" = "cpp" ]; then
        (cd "$work_dir" && "$project_dir/build/main" sequential 1) > /dev/null
    else
        (cd "$work_dir" && java -Xmx3g -cp "$project_dir/build/java" Main sequential 1) > /dev/null
    fi

    mv "$work_dir/output.txt" "$work_dir/expected.txt"
}

calculate_speedup() {
    awk -v seq="$1" -v par="$2" \
        'BEGIN {
            if (par > 0)
                printf "%.4f", seq/par
            else
                printf "0"
        }'
}

for test_name in "${tests[@]}"; do

    echo ""
    echo "===================================="
    echo "Testing $test_name (k = 3)"
    echo "===================================="

    if [ "$test_name" = "10x10" ]; then
        thread_counts=(2)
    else
        thread_counts=(2 4 8 16)
    fi

    for language in cpp java; do

        echo ""
        echo "$language"
        echo "Producing sequential reference..."
        prepare_reference "$language" "$test_name"

        echo "Running sequential..."
        seq_time=$(bash "$project_dir/scripts/run_process.sh" "$language" sequential 1)

        if [ "$language" = "cpp" ]; then
            echo "$test_name,dynamic,sequential,1,$seq_time,1.0000" >> "$cpp_csv"
        else
            echo "$test_name,sequential,1,$seq_time,1.0000" >> "$java_csv"
        fi

        for threads in "${thread_counts[@]}"; do

            echo "Running horizontal with $threads threads..."

            par_time=$(bash "$project_dir/scripts/run_process.sh" "$language" horizontal "$threads")
            speedup=$(calculate_speedup "$seq_time" "$par_time")

            if [ "$language" = "cpp" ]; then
                echo "$test_name,dynamic,horizontal,$threads,$par_time,$speedup" >> "$cpp_csv"
            else
                echo "$test_name,horizontal,$threads,$par_time,$speedup" >> "$java_csv"
            fi
        done
    done

done

echo ""
echo "===================================="
echo "Benchmark completed!"
echo "===================================="
echo "C++ results: $cpp_csv"
echo "Java results: $java_csv"
