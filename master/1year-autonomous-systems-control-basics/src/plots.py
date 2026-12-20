from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import calculations


def _frequency_limits(xlim):
    low, high = sorted(xlim)
    if low <= 0:
        raise ValueError("Для логарифмической шкалы частоты должны быть положительными")
    return low, high


def _save_plot(fig, filename):
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)


def _format_frequency_axes(ax, xlim, ylabel, *, ylim=None):
    ax.set_xscale("log")
    ax.set_xlim(xlim)
    if ylim is not None:
        ax.set_ylim(ylim)
    ax.set_ylabel(ylabel)
    ax.grid(True, which="both", linestyle=":", alpha=0.7)


def _plot_link_curves(
    links,
    omega,
    curves,
    title,
    ylabel,
    total_label,
    *,
    figsize,
    linewidth,
    xlim,
    ylim,
    show_guides,
    show_total,
    save_as,
):
    low, high = sorted(xlim)
    fig, ax = plt.subplots(figsize=figsize)
    for link, curve in zip(links, curves):
        frequency = link.corner_frequency
        line, = ax.plot(omega, curve, linewidth=linewidth, label=link.label)

        if show_guides and frequency is not None and low <= frequency <= high:
            ax.axvline(
                frequency,
                color=line.get_color(),
                linewidth=1.5,
                linestyle="--",
                alpha=0.6,
                label=rf"$\omega_0 = {frequency:.3f}$ рад/с",
            )

    if show_total and curves:
        ax.plot(
            omega,
            np.sum(curves, axis=0),
            color="black",
            linewidth=2 * linewidth,
            label=total_label,
        )

    _format_frequency_axes(ax, xlim, ylabel, ylim=ylim)
    ax.set_title(title)
    ax.set_xlabel("ω, рад/с")
    if links:
        ax.legend(loc="upper left")

    fig.tight_layout()

    if save_as is not None:
        suffix = "with_total" if show_total else "links"
        _save_plot(fig, f"{save_as}_{suffix}.png")

    return fig, ax


def plot_links_lach(
    links,
    title,
    *,
    figsize=(12, 7),
    linewidth=2,
    xlim=(1e-2, 1e2),
    ylim=None,
    show_guides=True,
    show_total=False,
    save_as=None,
):
    links = tuple(links)
    low, high = _frequency_limits(xlim)
    corners = sorted({
        link.corner_frequency
        for link in links
        if link.corner_frequency is not None and low < link.corner_frequency < high
    })
    # На логарифмической шкале достаточно соединить границы диапазона и изломы.
    omega = np.array([low, *corners, high])
    levels = [calculations.calculate_link_lach(link, omega) for link in links]
    return _plot_link_curves(
        links, omega, levels, title, "L(ω), дБ", "Суммарная ЛАЧХ",
        figsize=figsize, linewidth=linewidth, xlim=xlim, ylim=ylim,
        show_guides=show_guides, show_total=show_total, save_as=save_as,
    )


def plot_links_lfch(
    links,
    title,
    *,
    figsize=(12, 7),
    linewidth=2,
    xlim=(1e-2, 1e2),
    ylim=None,
    show_guides=True,
    show_total=False,
    save_as=None,
):
    links = tuple(links)
    low, high = _frequency_limits(xlim)
    omega, phases = calculations.calculate_phase_curves(links, np.geomspace(low, high, num=2000))
    return _plot_link_curves(
        links, omega, phases, title, "φ(ω), градусы", "Суммарная ЛФЧХ",
        figsize=figsize, linewidth=linewidth, xlim=xlim, ylim=ylim,
        show_guides=show_guides, show_total=show_total, save_as=save_as,
    )


def plot_exact_lach(
    numerator,
    denominator,
    title,
    *,
    xlim=(1e-2, 1e2),
    figsize=(10, 7),
    linewidth=2,
    save_as=None,
):
    low, high = _frequency_limits(xlim)
    omega, magnitude, phase, cutoffs = calculations.calculate_exact_frequency_response(
        numerator, denominator, np.geomspace(low, high, num=2000)
    )

    fig, (ax_lach, ax_lfch) = plt.subplots(2, 1, sharex=True, figsize=figsize)
    fig.suptitle(title)
    _format_frequency_axes(ax_lach, xlim, "L(ω), дБ")
    _format_frequency_axes(ax_lfch, xlim, "φ(ω), градусы")
    ax_lfch.set_xlabel("ω, рад/с")

    ax_lach.plot(omega, magnitude, color="black", linewidth=linewidth)
    ax_lfch.plot(omega, phase, color="black", linewidth=linewidth)
    ax_lach.axhline(0, color="gray", linestyle=":", label="0 дБ")
    for frequency in cutoffs:
        index = np.searchsorted(omega, frequency)
        if not np.isfinite(magnitude[index]):
            continue
        cutoff_label = rf"$\omega_c = {frequency:.3f}$ рад/с"
        ax_lach.axvline(frequency, color="tab:blue", linestyle="--", label=cutoff_label)
        ax_lfch.axvline(frequency, color="tab:blue", linestyle="--")
        ax_lach.plot(frequency, 0, marker="o", color="tab:blue")
        ax_lfch.plot(frequency, phase[index], marker="o", color="tab:blue")
        ax_lfch.annotate(
            f"{phase[index]:.1f}°",
            xy=(frequency, phase[index]),
            xytext=(8, -8),
            textcoords="offset points",
            va="top",
            color="tab:blue",
        )
    ax_lach.legend()
    fig.tight_layout()

    if save_as is not None:
        _save_plot(fig, f"{save_as}.png")

    return fig, (ax_lach, ax_lfch)


def plot_step_response(
    numerator,
    denominator,
    *,
    title="Реакция на единичную ступень",
    duration=31.25,
    figsize=(10, 5.1),
    linewidth=2,
    save_as=None,
):
    t = np.linspace(0, duration, num=1000)
    response, steady_output = calculations.calculate_step_response(t, numerator, denominator)

    fig, ax = plt.subplots(figsize=figsize)
    ax.plot(t, response, color="#1b4b89", linewidth=linewidth, label="Выход y(t)")
    ax.axhline(1, color="#ab402a", linestyle="--", label="Вход x(t) = 1")
    if steady_output is not None:
        ax.axhline(
            steady_output,
            color="gray",
            linestyle=":",
            label=f"y(∞) = {steady_output:.3g}",
        )
    ax.set_title(title)
    ax.set_xlabel("t, с")
    ax.set_ylabel("y(t)")
    ax.set_xlim(0, duration)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left")
    fig.tight_layout()

    if save_as is not None:
        _save_plot(fig, f"{save_as}.png")

    return fig, ax
