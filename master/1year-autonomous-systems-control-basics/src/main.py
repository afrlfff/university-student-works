from pathlib import Path

import numpy as np

import plots
from calculations import Link


OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"

# Коэффициенты исходных полиномов от старшей степени к младшей.
A_COEFFICIENTS = (-8, -8, -6)
B_COEFFICIENTS = (-8, -8, -4, -4)
CLOSED_LOOP_DENOMINATOR = np.polyadd(A_COEFFICIENTS, B_COEFFICIENTS)

# При R(s) = 1/s знаменатель замкнутой системы равен A(s) + sB(s).
REGULATED_CLOSED_LOOP_DENOMINATOR = np.polyadd(
    A_COEFFICIENTS, np.polymul((1, 0), B_COEFFICIENTS)
)


# Типовые звенья разомкнутой системы из пункта 2 отчёта.
OPEN_LOOP_LINKS = (
    Link("W₁ — усилительное", (1.5,)),
    Link("W₂ — обратное колебательное", (4 / 3, 4 / 3, 1.0),
         corner_frequency=3**0.5 / 2, slope_after_corner=40),
    Link("W₃ — апериодическое", (1.0,), (1.0, 1.0),
         corner_frequency=1.0, slope_after_corner=-20),
    Link("W₄ — колебательное (ξ = 0)", (1.0,), (2.0, 0.0, 1.0),
         corner_frequency=1 / 2**0.5, slope_after_corner=-40),
)

# Коэффициенты множителей знаменателя из пункта 4 отчёта.
CLOSED_REAL_FACTOR = 1.552436
CLOSED_QUADRATIC_LINEAR = 0.447564
CLOSED_QUADRATIC_CONSTANT = 0.805186

CLOSED_LOOP_LINKS = (
    Link("W₁ — усилительное", (0.6,)),
    Link("W₂ — обратное колебательное", (4 / 3, 4 / 3, 1.0),
         corner_frequency=3**0.5 / 2, slope_after_corner=40),
    Link("W₃ — апериодическое", (1.0,), (1 / CLOSED_REAL_FACTOR, 1.0),
         corner_frequency=CLOSED_REAL_FACTOR, slope_after_corner=-20),
    Link("W₄ — колебательное", (1.0,),
         (1 / CLOSED_QUADRATIC_CONSTANT,
          CLOSED_QUADRATIC_LINEAR / CLOSED_QUADRATIC_CONSTANT, 1.0),
         corner_frequency=CLOSED_QUADRATIC_CONSTANT**0.5, slope_after_corner=-40),
)


if __name__ == "__main__":
    for show_total in (False, True):
        plots.plot_links_lach(
            OPEN_LOOP_LINKS,
            "Асимптотическая ЛАЧХ разомкнутой системы",
            figsize=(10, 6),
            xlim=(1e-1, 1e1),
            ylim=(-50, 50),
            show_total=show_total,
            save_as=OUTPUT_DIR / "lach_open",
        )
        plots.plot_links_lach(
            CLOSED_LOOP_LINKS,
            "Асимптотическая ЛАЧХ замкнутой системы",
            figsize=(10, 6),
            xlim=(1e-1, 1e1),
            ylim=(-50, 50),
            show_total=show_total,
            save_as=OUTPUT_DIR / "lach_closed",
        )
        plots.plot_links_lfch(
            OPEN_LOOP_LINKS,
            "ЛФЧХ разомкнутой системы",
            figsize=(10, 6),
            xlim=(1e-1, 1e1),
            show_total=show_total,
            save_as=OUTPUT_DIR / "lfch_open",
        )
        plots.plot_links_lfch(
            CLOSED_LOOP_LINKS,
            "ЛФЧХ замкнутой системы",
            figsize=(10, 6),
            xlim=(1e-1, 1e1),
            show_total=show_total,
            save_as=OUTPUT_DIR / "lfch_closed",
        )

    plots.plot_exact_lach(
        A_COEFFICIENTS,
        B_COEFFICIENTS,
        "Частотные характеристики разомкнутой системы",
        save_as=OUTPUT_DIR / "lach_open",
    )
    plots.plot_exact_lach(
        A_COEFFICIENTS,
        CLOSED_LOOP_DENOMINATOR,
        "Частотные характеристики замкнутой системы",
        save_as=OUTPUT_DIR / "lach_closed",
    )
    plots.plot_exact_lach(
        A_COEFFICIENTS,
        REGULATED_CLOSED_LOOP_DENOMINATOR,
        "Частотные характеристики замкнутой системы с интегральным регулятором",
        save_as=OUTPUT_DIR / "lach_regulated",
    )
    plots.plot_step_response(A_COEFFICIENTS, CLOSED_LOOP_DENOMINATOR, save_as=OUTPUT_DIR / "step_error")
    plots.plot_step_response(
        A_COEFFICIENTS,
        REGULATED_CLOSED_LOOP_DENOMINATOR,
        title="Реакция системы с интегральным регулятором на единичную ступень",
        save_as=OUTPUT_DIR / "step_error_regulated",
    )
