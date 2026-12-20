from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Link:
    label: str
    numerator: tuple[float, ...]
    denominator: tuple[float, ...] = (1.0,)
    corner_frequency: float | None = None
    slope_after_corner: int = 0


def calculate_link_lach(link: Link, omega: np.ndarray) -> np.ndarray:
    """Вычисляет асимптотическую ЛАЧХ звена в дБ."""
    gain = abs(link.numerator[-1] / link.denominator[-1])
    level = np.full_like(omega, 20 * np.log10(gain), dtype=float)
    if link.corner_frequency is not None:
        decades = np.maximum(0, np.log10(omega / link.corner_frequency))
        level += link.slope_after_corner * decades
    return level


def _on_imaginary_axis(roots):
    return np.isclose(roots.real, 0, atol=1e-10 * np.abs(roots))


def _polynomial_phase(coefficients, omega):
    trimmed = np.trim_zeros(coefficients, trim="b")
    if not len(trimmed):
        return np.zeros_like(omega, dtype=float)
    phase = np.full_like(omega, np.angle(complex(trimmed[-1])), dtype=float)

    roots = np.roots(coefficients)
    for root, on_axis in zip(roots, _on_imaginary_axis(roots)):
        real_part = 0.0 if on_axis else root.real
        # Правый корень уменьшает фазу множителя. Осевой корень
        # при обходе справа увеличивает её на π.
        direction = -1 if real_part > 0 else 1
        factor_phase = np.arctan2(omega - root.imag, abs(real_part))
        phase_at_zero = np.arctan2(-root.imag, abs(real_part))
        phase += direction * (factor_phase - phase_at_zero)
    return phase


def calculate_link_lfch(link: Link, omega: np.ndarray) -> np.ndarray:
    """Вычисляет фазу звена в градусах с развёрткой по частоте."""
    numerator_phase = _polynomial_phase(link.numerator, omega)
    denominator_phase = _polynomial_phase(link.denominator, omega)
    return np.rad2deg(numerator_phase - denominator_phase)


def _imaginary_axis_frequencies(polynomial):
    roots = np.roots(polynomial)
    return roots.imag[_on_imaginary_axis(roots)]


def calculate_phase_curves(links, omega):
    breaks = [
        np.concatenate((
            _imaginary_axis_frequencies(link.numerator),
            _imaginary_axis_frequencies(link.denominator),
        ))
        for link in links
    ]
    omega = np.union1d(
        omega,
        [frequency for frequencies in breaks for frequency in frequencies
         if omega[0] <= frequency <= omega[-1]],
    )
    phases = []
    for link, frequencies in zip(links, breaks):
        phase = calculate_link_lfch(link, omega)
        # В нуле или полюсе на мнимой оси фаза не определена.
        visible_breaks = frequencies[(omega[0] <= frequencies) & (frequencies <= omega[-1])]
        phase[np.searchsorted(omega, visible_breaks)] = np.nan
        phases.append(phase)
    return omega, phases


def _gain_crossover_frequencies(numerator, denominator):
    # На мнимой оси произведение P(s)P(-s) равно |P(jω)|².
    numerator_mirror = numerator * (-1) ** np.arange(len(numerator) - 1, -1, -1)
    denominator_mirror = denominator * (-1) ** np.arange(len(denominator) - 1, -1, -1)
    unity_gain = np.polysub(
        np.polymul(numerator, numerator_mirror),
        np.polymul(denominator, denominator_mirror),
    )
    return _imaginary_axis_frequencies(unity_gain)


def calculate_exact_frequency_response(numerator, denominator, omega):
    cutoffs = _gain_crossover_frequencies(numerator, denominator)
    cutoffs = np.unique(cutoffs[(omega[0] <= cutoffs) & (cutoffs <= omega[-1])])
    omega = np.union1d(omega, cutoffs)
    transfer_function = Link("", tuple(numerator), tuple(denominator))
    omega, (phase,) = calculate_phase_curves((transfer_function,), omega)

    s = 1j * omega
    with np.errstate(divide="ignore", invalid="ignore"):
        response = np.polyval(numerator, s) / np.polyval(denominator, s)
        magnitude = 20 * np.log10(np.abs(response))
    magnitude[np.isnan(phase)] = np.nan
    return omega, magnitude, phase, cutoffs


def calculate_step_response(
    t: np.ndarray, numerator, denominator
) -> tuple[np.ndarray, float | None]:
    """Возвращает выход при единичной ступени и предел для устойчивой системы."""
    system_poles = np.roots(denominator)
    poles = np.append(system_poles, 0)
    # Множитель s в знаменателе добавляет единичная ступень.
    step_denominator = np.polymul((1, 0), denominator)

    denominator_derivative = np.polyder(step_denominator)
    residues = np.polyval(numerator, poles) / np.polyval(denominator_derivative, poles)
    response = np.real(residues @ np.exp(np.outer(poles, t)))
    steady_output = None
    if np.all(system_poles.real < 0):
        steady_output = numerator[-1] / denominator[-1]
    return response, steady_output
