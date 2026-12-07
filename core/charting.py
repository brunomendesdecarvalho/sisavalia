"""Gráficos comuns a telas e relatórios, com padrão brasileiro."""
from __future__ import annotations

import io
import math
from typing import Any, Iterable, Optional, Sequence

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from .formatting import format_number

BG = "#FFFFFF"
GRID = "#E2E8F0"
PRIMARY = "#2563EB"
PRIMARY_DARK = "#1D4ED8"
ACCENT = "#0EA5E9"
GREEN = "#16A34A"
YELLOW = "#D97706"
RED = "#DC2626"
GRAY = "#64748B"
LIGHT = "#F8FAFC"
SERIES = ["#1D4ED8", "#16A34A", "#D97706", "#DC2626", "#0F766E", "#0891B2", "#B45309", "#475569"]

_current_font_pt = 12


def configure_matplotlib(font_pt: int = 12) -> None:
    global _current_font_pt
    _current_font_pt = max(8, int(font_pt))
    matplotlib.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Liberation Sans", "Noto Sans"],
        "font.size": _current_font_pt,
        "axes.titlesize": _current_font_pt + 2,
        "axes.titleweight": "bold",
        "axes.labelsize": _current_font_pt,
        "xtick.labelsize": _current_font_pt,
        "ytick.labelsize": _current_font_pt,
        "legend.fontsize": _current_font_pt,
        "figure.titlesize": _current_font_pt + 3,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.facecolor": BG,
        "axes.edgecolor": "#CBD5E1",
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linestyle": "--",
        "grid.linewidth": 0.8,
        "grid.alpha": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "legend.frameon": False,
        "lines.linewidth": 2.0,
        "figure.autolayout": False,
    })


configure_matplotlib(12)


def _decimals_for(values: np.ndarray) -> int:
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) == 0:
        return 2
    spread = float(np.nanmax(np.abs(values)))
    if spread >= 10000:
        return 0
    if spread >= 100:
        return 0
    if spread >= 10:
        return 1
    return 2


def br_formatter(values: Optional[Iterable[float]] = None, decimals: Optional[int] = None) -> FuncFormatter:
    data = np.asarray(list(values) if values is not None else [], dtype=float)
    dec = _decimals_for(data) if decimals is None else decimals

    def _fmt(value: float, _pos: Any = None) -> str:
        if not math.isfinite(value):
            return ""
        return format_number(value, dec)

    return FuncFormatter(_fmt)


def new_figure(figsize: tuple[float, float] = (7.2, 4.2), dpi: int = 100) -> tuple[Figure, Any]:
    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    return fig, ax


def tidy(ax: Any, *, title: str = "", xlabel: str = "", ylabel: str = "",
         x_values: Optional[Iterable[float]] = None, y_values: Optional[Iterable[float]] = None,
         grid_axis: str = "both") -> None:
    if title:
        ax.set_title(title, pad=12)
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.grid(True, axis=grid_axis, color=GRID, linestyle="--", linewidth=0.8, alpha=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if x_values is not None:
        ax.xaxis.set_major_formatter(br_formatter(x_values))
    if y_values is not None:
        ax.yaxis.set_major_formatter(br_formatter(y_values))


def scatter_xy(x: Sequence[float], y: Sequence[float], *, title: str,
               xlabel: str, ylabel: str,
               highlight_index: Optional[int] = None,
               highlight_label: Optional[str] = None) -> tuple[Figure, Any]:
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    fig, ax = new_figure()
    ax.scatter(x_arr, y_arr, s=55, color=PRIMARY, alpha=0.82, edgecolor="white", linewidth=0.9, zorder=3)
    if highlight_index is not None and 0 <= highlight_index < len(x_arr):
        ax.scatter([x_arr[highlight_index]], [y_arr[highlight_index]], s=170,
                   facecolor="none", edgecolor=RED, linewidth=2.4, zorder=5,
                   label=highlight_label or "Avaliando")
        ax.legend(loc="best")
    tidy(ax, title=title, xlabel=xlabel, ylabel=ylabel, x_values=x_arr, y_values=y_arr)
    fig.tight_layout()
    return fig, ax


def histogram(values: Sequence[float], *, title: str, xlabel: str,
              color: str = PRIMARY, bins: int = 12) -> tuple[Figure, Any]:
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    fig, ax = new_figure()
    if len(arr):
        bins = max(4, min(bins, max(4, int(math.sqrt(len(arr)) * 1.5))))
        ax.hist(arr, bins=bins, color=color, edgecolor="white", alpha=0.86, zorder=3)
    tidy(ax, title=title, xlabel=xlabel, ylabel="Quantidade",
         x_values=arr, y_values=None, grid_axis="y")
    fig.tight_layout()
    return fig, ax


def fit_scatter(observed: Sequence[float], estimated: Sequence[float], labels: Sequence[str],
                *, title: str = "Aderência: observado × estimado",
                ci_low: Optional[Sequence[float]] = None,
                ci_high: Optional[Sequence[float]] = None,
                arbitrio_pct: float = 15.0,
                show_ci: bool = True, show_arbitrio: bool = True) -> tuple[Figure, Any]:
    obs = np.asarray(observed, dtype=float)
    est = np.asarray(estimated, dtype=float)
    fig, ax = new_figure()
    ax.scatter(est, obs, s=58, color=PRIMARY, alpha=0.85, edgecolor="white", linewidth=0.9,
               zorder=4, label="Imóveis")
    finite = np.concatenate([obs[np.isfinite(obs)], est[np.isfinite(est)]])
    if len(finite):
        values = [finite]
        if ci_low is not None:
            values.append(np.asarray(ci_low, dtype=float)[np.isfinite(ci_low)])
        if ci_high is not None:
            values.append(np.asarray(ci_high, dtype=float)[np.isfinite(ci_high)])
        values = np.concatenate(values)
        low, high = float(np.min(values)), float(np.max(values))
        pad = (high - low) * 0.05 if high > low else max(abs(high) * 0.05, 1.0)
        line = np.array([low - pad, high + pad])
        ax.plot(line, line, color=RED, linestyle="--", linewidth=1.8, label="Reta de 45°")
        if show_ci and ci_low is not None and ci_high is not None:
            cl = np.asarray(ci_low, dtype=float)
            ch = np.asarray(ci_high, dtype=float)
            order = np.argsort(est)
            xs = est[order]
            lo, hi = cl[order], ch[order]
            valid = np.isfinite(xs) & np.isfinite(lo) & np.isfinite(hi)
            if valid.sum() >= 2:
                ax.fill_between(xs[valid], lo[valid], hi[valid], color=PRIMARY, alpha=0.14,
                                linewidth=0, label="IC 80% da média")
                ax.plot(xs[valid], lo[valid], color=PRIMARY, linewidth=1.1, alpha=0.75)
                ax.plot(xs[valid], hi[valid], color=PRIMARY, linewidth=1.1, alpha=0.75)
        if show_arbitrio and arbitrio_pct and arbitrio_pct > 0:
            factor = float(arbitrio_pct) / 100.0
            ax.plot(line, line * (1 - factor), color=YELLOW, linestyle=":", linewidth=1.5,
                    label=f"Campo de arbítrio ±{format_number(arbitrio_pct, 0)}%")
            ax.plot(line, line * (1 + factor), color=YELLOW, linestyle=":", linewidth=1.5)
            ax.fill_between(line, line * (1 - factor), line * (1 + factor),
                            color=YELLOW, alpha=0.06, linewidth=0)
            ax.set_ylim(min(line[0], line[0] * (1 - factor)), max(line[1], line[1] * (1 + factor)))
        ax.set_xlim(line)
        ax.set_ylim(line)
    tidy(ax, title=title, xlabel="Valor estimado pela equação (Ŷ)",
         ylabel="Valor observado (Y)", x_values=est, y_values=obs)
    ax.legend(loc="upper left", fontsize=max(8, _current_font_pt - 3))
    fig.tight_layout()
    return fig, ax


def residual_fitted(fitted: Sequence[float], residuals: Sequence[float], labels: Sequence[str],
                    *, standardized: Optional[Sequence[float]] = None,
                    show_bands: bool = True) -> tuple[Figure, Any]:
    est = np.asarray(fitted, dtype=float)
    res = np.asarray(standardized if standardized is not None else residuals, dtype=float)
    fig, ax = new_figure()
    ax.axhline(0, color=GRAY, linewidth=1.2, linestyle="-")
    if standardized is not None:
        colors = [PRIMARY for _ in res]
        if show_bands:
            ax.axhline(2, color=RED, linewidth=1.3, linestyle="--", label="±2 desvios-padrão")
            ax.axhline(-2, color=RED, linewidth=1.3, linestyle="--")
            colors = [RED if (math.isfinite(v) and abs(v) > 2) else PRIMARY for v in res]
        ax.scatter(est, res, s=58, c=colors, alpha=0.85, edgecolor="white", linewidth=0.9, zorder=3)
        tidy(ax, title="Resíduos padronizados × valores ajustados",
             xlabel="Valor ajustado", ylabel="Resíduo padronizado",
             x_values=est, y_values=res)
        if show_bands:
            ax.legend(loc="upper right")
    else:
        ax.scatter(est, res, s=58, color=PRIMARY, alpha=0.85, edgecolor="white",
                   linewidth=0.9, zorder=3)
        tidy(ax, title="Resíduos × valores ajustados", xlabel="Valor ajustado",
             ylabel="Resíduo (observado − ajustado)", x_values=est, y_values=res)
    fig.tight_layout()
    return fig, ax


def qq_plot(residuals: Sequence[float]) -> tuple[Figure, Any]:
    from scipy import stats
    res = np.asarray(residuals, dtype=float)
    res = res[np.isfinite(res)]
    fig, ax = new_figure()
    if len(res) >= 3:
        (osm, osr), (slope, intercept, _r) = stats.probplot(res, dist="norm")
        ax.scatter(osm, osr, s=52, color=PRIMARY, alpha=0.85, edgecolor="white", linewidth=0.8, zorder=3)
        ax.plot(osm, slope * osm + intercept, color=RED, linewidth=1.8)
        tidy(ax, title="Q-Q dos resíduos", xlabel="Quantil teórico normal",
             ylabel="Resíduo ordenado", x_values=osm, y_values=osr)
    else:
        tidy(ax, title="Q-Q dos resíduos", xlabel="Quantil teórico normal", ylabel="Resíduo ordenado")
        ax.text(0.5, 0.5, "Amostra pequena para o gráfico", transform=ax.transAxes,
                ha="center", va="center", color=GRAY, fontsize=max(12, _current_font_pt))
    fig.tight_layout()
    return fig, ax


def stem_plot(values: Sequence[float], labels: Sequence[str], threshold: float, *,
              title: str, ylabel: str, flag_color: str = RED) -> tuple[Figure, Any]:
    arr = np.asarray(values, dtype=float)
    n = len(arr)
    x = np.arange(1, n + 1)
    fig, ax = new_figure()
    colors = [flag_color if (math.isfinite(v) and v > threshold) else PRIMARY for v in arr]
    ax.vlines(x, 0, arr, colors=colors, linewidth=1.7, alpha=0.85)
    ax.scatter(x, arr, c=colors, s=26, zorder=3)
    if math.isfinite(threshold) and threshold > 0 and n:
        ax.axhline(threshold, color=YELLOW, linestyle="--", linewidth=1.3,
                   label=f"Corte = {format_number(threshold, 3)}")
        ax.legend(loc="upper right")
    tidy(ax, title=title, xlabel="Imóvel (ordem da tabela)", ylabel=ylabel,
         x_values=None, y_values=arr)
    fig.tight_layout()
    return fig, ax


def curve_plot(x: Sequence[float], y: Sequence[float], *, variable: str,
               point: Optional[tuple[float, float]] = None,
               warning: str = "",
               ci_low: Optional[Sequence[float]] = None,
               ci_high: Optional[Sequence[float]] = None,
               pi_low: Optional[Sequence[float]] = None,
               pi_high: Optional[Sequence[float]] = None,
               show_ci: bool = True, show_prediction: bool = True) -> tuple[Figure, Any]:
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    fig, ax = new_figure()
    if show_prediction and pi_low is not None and pi_high is not None:
        pl = np.asarray(pi_low, dtype=float)
        ph = np.asarray(pi_high, dtype=float)
        ax.fill_between(x_arr, pl, ph, color=YELLOW, alpha=0.12, linewidth=0,
                        label="Predição 80%")
        ax.plot(x_arr, pl, color=YELLOW, linestyle=":", linewidth=1.1)
        ax.plot(x_arr, ph, color=YELLOW, linestyle=":", linewidth=1.1)
    if show_ci and ci_low is not None and ci_high is not None:
        cl = np.asarray(ci_low, dtype=float)
        ch = np.asarray(ci_high, dtype=float)
        ax.fill_between(x_arr, cl, ch, color=PRIMARY, alpha=0.18, linewidth=0,
                        label="Confiança 80% da média")
        ax.plot(x_arr, cl, color=PRIMARY, linestyle="--", linewidth=1.1)
        ax.plot(x_arr, ch, color=PRIMARY, linestyle="--", linewidth=1.1)
    ax.plot(x_arr, y_arr, color=PRIMARY, linewidth=2.4, label="Efeito marginal")
    if point is not None:
        ax.scatter([point[0]], [point[1]], s=110, color=RED, zorder=5, label="Avaliando")
    title = f"Efeito marginal de {variable}"
    if warning:
        ax.text(0.015, 0.97, warning, transform=ax.transAxes, va="top", ha="left",
                color=RED, fontsize=max(8, _current_font_pt - 2),
                bbox=dict(boxstyle="round,pad=0.4", facecolor="#FEF2F2", edgecolor=RED))
    tidy(ax, title=title, xlabel=variable, ylabel="Valor estimado",
         x_values=x_arr, y_values=y_arr)
    if len(x_arr) >= 2:
        ax.legend(loc="best", fontsize=max(8, _current_font_pt - 3))
    fig.tight_layout()
    return fig, ax


def kmeans_scatter(scores: np.ndarray, labels: np.ndarray, *, axis_labels: tuple[str, str],
                   highlight_labels: Optional[Sequence[str]] = None) -> tuple[Figure, Any]:
    fig, ax = new_figure()
    labels = np.asarray(labels, dtype=int)
    for cluster in sorted(set(int(x) for x in labels)):
        mask = labels == cluster
        ax.scatter(scores[mask, 0], scores[mask, 1], s=62,
                   color=SERIES[cluster % len(SERIES)], alpha=0.85,
                   edgecolor="white", linewidth=0.8, label=f"Grupo {cluster + 1}", zorder=3)
    tidy(ax, title="Grupos encontrados", xlabel=axis_labels[0], ylabel=axis_labels[1],
         x_values=scores[:, 0], y_values=scores[:, 1])
    ax.legend(loc="best", ncol=2)
    fig.tight_layout()
    return fig, ax


def elbow_plot(ks: Sequence[int], inertia: Sequence[float]) -> tuple[Figure, Any]:
    ks_arr = np.asarray(ks, dtype=float)
    in_arr = np.asarray(inertia, dtype=float)
    fig, ax = new_figure()
    ax.plot(ks_arr, in_arr, marker="o", color=PRIMARY, markersize=7)
    tidy(ax, title="Cotovelo: quantos grupos fazem sentido", xlabel="Número de grupos",
         ylabel="Coesão interna (menor é melhor)", x_values=ks_arr, y_values=in_arr)
    ax.set_xticks(ks_arr[np.isfinite(ks_arr)])
    fig.tight_layout()
    return fig, ax


def pca_scree(explained: Sequence[float], cumulative: Sequence[float]) -> tuple[Figure, Any]:
    n = len(explained)
    x = np.arange(1, n + 1)
    fig, ax = new_figure()
    ax.bar(x, np.asarray(explained) * 100.0, color=PRIMARY, alpha=0.85, label="Por componente")
    ax.plot(x, np.asarray(cumulative) * 100.0, color=RED, marker="o", markersize=5,
            label="Acumulado")
    ax.set_ylim(0, 105)
    tidy(ax, title="Quanta variação cada componente explica", xlabel="Componente",
         ylabel="Percentual da variação", x_values=None, y_values=None, grid_axis="y")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: format_number(v, 0) + "%"))
    ax.legend(loc="best")
    fig.tight_layout()
    return fig, ax


def pca_biplot(scores: np.ndarray, loadings: np.ndarray, explained: Sequence[float],
               names: Sequence[str], labels: Optional[Sequence[str]] = None) -> tuple[Figure, Any]:
    fig, ax = new_figure(figsize=(7.6, 4.8))
    ax.scatter(scores[:, 0], scores[:, 1], s=52, color=PRIMARY, alpha=0.55,
               edgecolor="white", linewidth=0.7, zorder=2)
    scale = 0.85 * max(float(np.max(np.abs(scores[:, :2]))), 1e-9)
    max_load = max(float(np.max(np.abs(loadings))), 1e-9)
    for i, name in enumerate(names):
        dx = loadings[i, 0] / max_load * scale
        dy = loadings[i, 1] / max_load * scale
        ax.arrow(0, 0, dx, dy, color=RED, width=0.005, head_width=scale * 0.045,
                 length_includes_head=True, zorder=3)
        ax.text(dx * 1.08, dy * 1.08, str(name), color=RED, fontsize=max(12, _current_font_pt - 1))
    pc1 = format_number(float(explained[0]) * 100, 1) if len(explained) else "0"
    pc2 = format_number(float(explained[1]) * 100, 1) if len(explained) > 1 else "0"
    tidy(ax, title="Mapa das variáveis e dos imóveis",
         xlabel=f"CP1 ({pc1}% da variação)", ylabel=f"CP2 ({pc2}% da variação)",
         x_values=scores[:, 0], y_values=scores[:, 1])
    ax.axhline(0, color=GRAY, linewidth=0.8)
    ax.axvline(0, color=GRAY, linewidth=0.8)
    fig.tight_layout()
    return fig, ax


def simulation_hist(values: Sequence[float], *, distribution: str) -> tuple[Figure, Any]:
    arr = np.asarray(values, dtype=float)
    fig, ax = new_figure()
    ax.hist(arr, bins=30, color=ACCENT, edgecolor="white", alpha=0.88, zorder=3)
    tidy(ax, title=f"Valores simulados — {distribution}", xlabel="Valor",
         ylabel="Quantidade", x_values=arr, grid_axis="y")
    fig.tight_layout()
    return fig, ax


def shap_summary_plot(
    shap_values: Sequence[Sequence[float]],
    feature_values: Sequence[Sequence[float]],
    feature_names: Sequence[str],
    *,
    y_name: str = "Y",
    method: str = "",
) -> tuple[Figure, Any]:
    """Gráfico SHAP em dois painéis: importância média e direção do impacto."""
    from matplotlib.colors import LinearSegmentedColormap

    sv = np.asarray(shap_values, dtype=float)
    fv = np.asarray(feature_values, dtype=float)
    names = [str(n) for n in feature_names]
    k = len(names)
    height = max(4.4, 0.72 * k + 1.8)
    fig, (ax_bar, ax_bee) = plt.subplots(
        1, 2, figsize=(9.4, height), dpi=100,
        gridspec_kw={"width_ratios": [1.0, 1.45]},
        sharey=True,
        layout="constrained",
    )
    fig.patch.set_facecolor(BG)
    ax_bar.set_facecolor(BG)
    ax_bee.set_facecolor(BG)

    mean_abs = np.mean(np.abs(sv), axis=0)
    order = np.argsort(mean_abs)  # menor embaixo, maior no topo
    y_pos = np.arange(k)
    ordered_names = [names[i] for i in order]
    ordered_mean = mean_abs[order]

    # Painel esquerdo: importância média absoluta
    bars = ax_bar.barh(y_pos, ordered_mean, height=0.58, color=PRIMARY_DARK, alpha=0.88, zorder=3)
    max_bar = float(np.max(ordered_mean)) if len(ordered_mean) else 1.0
    pad = max_bar * 0.28 if max_bar > 0 else 1.0
    ax_bar.set_xlim(0, max_bar + pad)
    for bar, val in zip(bars, ordered_mean):
        ax_bar.text(
            float(val) + max_bar * 0.03,
            bar.get_y() + bar.get_height() / 2.0,
            format_number(float(val), 2),
            va="center", ha="left", color="#0F172A",
            fontsize=max(9, _current_font_pt - 1), fontweight="bold",
        )
    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(ordered_names, fontweight="bold")
    tidy(ax_bar, title="Importância média", xlabel="Impacto médio (|SHAP|)",
         ylabel="", x_values=ordered_mean, y_values=None, grid_axis="x")

    # Painel direito: direção do impacto (beeswarm simplificado)
    cmap = LinearSegmentedColormap.from_list("sisavalia_shap", ["#1D4ED8", "#94A3B8", "#DC2626"])
    rng = np.random.default_rng(0)
    ax_bee.axvline(0.0, color=GRAY, linestyle="--", linewidth=1.3, zorder=2)
    last_scatter = None
    for row_idx, feat_idx in enumerate(order):
        col_shap = sv[:, feat_idx]
        col_feat = fv[:, feat_idx]
        fmin, fmax = float(np.nanmin(col_feat)), float(np.nanmax(col_feat))
        if fmax > fmin:
            norm = (col_feat - fmin) / (fmax - fmin)
        else:
            norm = np.full_like(col_feat, 0.5)
        jitter = rng.uniform(-0.18, 0.18, size=len(col_shap))
        last_scatter = ax_bee.scatter(
            col_shap, np.full_like(col_shap, float(row_idx)) + jitter,
            c=norm, cmap=cmap, vmin=0.0, vmax=1.0,
            s=48, alpha=0.88, edgecolor="white", linewidth=0.6, zorder=3,
        )
    tidy(
        ax_bee,
        title=f"Direção do impacto em {y_name}",
        xlabel="← reduz a estimativa   |   aumenta a estimativa →",
        ylabel="",
        x_values=sv.ravel(),
        y_values=None,
        grid_axis="x",
    )
    if last_scatter is not None:
        cbar = fig.colorbar(last_scatter, ax=ax_bee, pad=0.03, fraction=0.045)
        cbar.set_ticks([0.0, 1.0])
        cbar.set_ticklabels(["Baixo", "Alto"])
        cbar.set_label("Valor da variável", fontsize=max(9, _current_font_pt - 1))
        cbar.outline.set_edgecolor("#CBD5E1")

    subtitle = f" ({method})" if method else ""
    fig.suptitle(f"Influência das variáveis na rede neural — SHAP{subtitle}", fontweight="bold")
    return fig, (ax_bar, ax_bee)


def figure_to_bytes(fig: Figure, dpi: int = 220) -> bytes:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=dpi, bbox_inches="tight", facecolor=BG)
    buffer.seek(0)
    return buffer.getvalue()


def figure_from_fit(fit: Any) -> tuple[Figure, Any]:
    return fit_scatter(fit.observed_original, fit.fitted_original, fit.labels)
