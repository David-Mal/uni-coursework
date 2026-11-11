# problem 3
# Generalized Fermat’s algorithm. It will first consider k = 1. If not successful, then it will
# consider k = 2, 3, . . . until getting a factor.
#
# Idea: for an odd composite n and a small k, look for t, s with t^2 - k*n = s^2.
# Then k*n = (t - s)(t + s), so gcd(t - s, n) / gcd(t + s, n) may be a nontrivial factor of n.
# For each k we try t = [sqrt(kn)] + 1, [sqrt(kn)] + 2, ..., [sqrt(kn)] + B.
# If no factor is found for this k, we move on to k + 1.

from math import gcd, isqrt


def is_square(x):
    if x < 0:
        return False
    r = isqrt(x)
    return r * r == x


def generalized_fermat(n, bound=100, max_k=10000):
    if n < 4:
        return None
    if n % 2 == 0:
        return 2, n // 2, 0, 0, 0
    r = isqrt(n)
    if r * r == n:
        return r, r, 1, r, 0

    for k in range(1, max_k + 1):
        kn = k * n
        t0 = isqrt(kn) + 1
        for t in range(t0, t0 + bound):
            x = t * t - kn
            if is_square(x):
                s = isqrt(x)
                for cand in (t - s, t + s):
                    d = gcd(cand, n)
                    if 1 < d < n:
                        return d, n // d, k, t, s
    return None


def main():
    tests = [141467, 200819, 8051, 5959, 1342127, 10403, 999919, 2201]
    for n in tests:
        res = generalized_fermat(n, bound=10)
        if res is None:
            print(f"n = {n}: no factor found (n may be prime)")
        else:
            a, b, k, t, s = res
            print(f"n = {n} = {a} * {b}   (k = {k}, t = {t}, s = {s}, "
                  f"t^2 - {k}n = {s}^2)")

    try:
        n = int(input("\nEnter an odd composite n: "))
        b = int(input("Enter the bound B for t (per k): ") or "10")
        res = generalized_fermat(n, bound=b)
        if res is None:
            print("No factor found (n may be prime).")
        else:
            a, c, k, t, s = res
            print(f"{n} = {a} * {c}   (found at k = {k}, t = {t}, s = {s})")
    except (ValueError, EOFError):
        pass


if __name__ == "__main__":
    main()
