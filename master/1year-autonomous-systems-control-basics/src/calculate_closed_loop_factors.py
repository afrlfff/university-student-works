import numpy as np


if __name__ == "__main__":
    # Знаменатель замкнутой системы: s³ + 2s² + 1.5s + 1.25.
    denominator = (1.0, 2.0, 1.5, 1.25)
    roots = np.roots(denominator)
    real_root = roots[np.isreal(roots)][0].real

    # В разложении (s + a)(s² + bs + c) имеем a + b = 2 и ac = 1.25.
    a = -real_root
    b = denominator[1] - a
    c = denominator[-1] / a

    print(f"a = {a:.6f}")
    print(f"b = {b:.6f}")
    print(f"c = {c:.6f}")
    