"""Génère les illustrations scientifiques de la galerie (img/fig-*.jpg).

Chaque figure est calculée ici, à partir des méthodes utilisées dans les
publications (méthode des solutions fondamentales, régularisation
évanescente, fonctions de Green...). Aucune figure d'éditeur n'est copiée.

Usage : python3 outils/generer_figures.py   (numpy, scipy, matplotlib, pillow)
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from scipy.special import hankel1, k0

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img")
W, H, DPI = 16.0, 6.4, 100          # 1600 x 640 px, format bandeau 2,5:1
BG = "#111116"
FG = "#ececf1"
ORANGE = "#e67e22"
MINT = "#21e0ac"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": FG,
                     "axes.labelcolor": FG, "xtick.color": "#a6adc8",
                     "ytick.color": "#a6adc8", "axes.edgecolor": "#3c3c44"})


def canvas():
    fig = plt.figure(figsize=(W, H), dpi=DPI, facecolor=BG)
    return fig


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=DPI, facecolor=BG, pil_kwargs={"quality": 85, "optimize": True, "progressive": True})
    plt.close(fig)
    print("écrit", os.path.relpath(path))


# --------------------------------------------------------------------------
# Stokeslet 2D (viscosité 1) : G_ij(x, y) = (-δ_ij ln r + r_i r_j / r²) / 4π
def stokeslet(x, y, s):
    """Matrice (2n, 2m) : vitesse aux points x (n,2) due à des forces en s (m,2)."""
    d = x[:, None, :] - s[None, :, :]
    r2 = (d ** 2).sum(-1)
    lr = 0.5 * np.log(r2)
    G = np.empty((x.shape[0], 2, s.shape[0], 2))
    G[:, 0, :, 0] = -lr + d[..., 0] ** 2 / r2
    G[:, 1, :, 1] = -lr + d[..., 1] ** 2 / r2
    G[:, 0, :, 1] = G[:, 1, :, 0] = d[..., 0] * d[..., 1] / r2
    return G.reshape(2 * x.shape[0], 2 * s.shape[0]) / (4 * np.pi)


# --------------------------------------------------------------------------
def fig_stokes_mfs():
    """Écoulement de Stokes dans une cavité, résolu par la MFS."""
    def shape(t, R=1.0):
        r = R * (1 + 0.18 * np.cos(3 * t))
        return np.c_[r * np.cos(t), r * np.sin(t)]
    m, n = 240, 90
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    xb = shape(t)
    dx = np.gradient(xb, axis=0); tang = dx / np.linalg.norm(dx, axis=1)[:, None]
    g = (np.exp(-((t - np.pi / 2) / 0.45) ** 2) - 0.7 * np.exp(-((t - 7 * np.pi / 6) / 0.45) ** 2)
         + 0.7 * np.exp(-((t - 11 * np.pi / 6) / 0.45) ** 2))
    ub = tang * g[:, None]
    ts = np.linspace(0, 2 * np.pi, n, endpoint=False)
    src = shape(ts, 1.9)
    A = stokeslet(xb, src, src)
    c, *_ = np.linalg.lstsq(A, ub.reshape(-1), rcond=1e-12)

    xs = np.linspace(-1.35, 1.35, 260); X, Y = np.meshgrid(xs, xs)
    th = np.arctan2(Y, X); inside = np.hypot(X, Y) < 1 + 0.18 * np.cos(3 * th)
    P = np.c_[X.ravel(), Y.ravel()]
    U = (stokeslet(P, src, src) @ c).reshape(-1, 2)
    Ux = np.where(inside, U[:, 0].reshape(X.shape), np.nan)
    Uy = np.where(inside, U[:, 1].reshape(X.shape), np.nan)
    sp = np.hypot(Ux, Uy)

    fig = canvas(); ax = fig.add_axes([0, 0, 1, 1]); ax.set_facecolor(BG)
    ax.contourf(X, Y, sp, 40, cmap="magma", alpha=0.9)
    ax.streamplot(xs, xs, Ux, Uy, color="#ffffff", linewidth=0.7, density=2.2, arrowsize=0.7)
    tt = np.linspace(0, 2 * np.pi, 400); bb = shape(tt)
    ax.plot(bb[:, 0], bb[:, 1], color=FG, lw=1.6)
    ax.plot(xb[::4, 0], xb[::4, 1], "o", ms=2.5, color=MINT)
    ax.plot(src[:, 0], src[:, 1], "o", ms=4, color=ORANGE)
    ax.set_xlim(-2.5 * 1.25 * 1.0, 2.5 * 1.25); ax.set_ylim(-1.25 * 1.0 - 0.15, 1.25 + 0.15)
    ax.set_aspect("equal"); ax.axis("off")
    save(fig, "fig-stokes-mfs.jpg")


# --------------------------------------------------------------------------
def fig_frm_cauchy():
    """Versions française et anglaise de la figure de convergence."""
    for lang in ("fr", "en"):
        _fig_frm_cauchy(lang)


TXT = {
    "fr": dict(acc="bord accessible\n(données bruitées)", inacc="bord inaccessible\n(reconstruction)",
               data="données de Cauchy bruitées (1 %)", it="itération", exact="solution exacte",
               xl="angle sur le bord (degrés)", f="fig-regularisation-evanescente.jpg"),
    "en": dict(acc="accessible boundary\n(noisy data)", inacc="inaccessible boundary\n(reconstruction)",
               data="noisy Cauchy data (1%)", it="iteration", exact="exact solution",
               xl="angle along the boundary (degrees)", f="fig-regularisation-evanescente-en.jpg"),
}


def _fig_frm_cauchy(lang):
    """Problème de Cauchy pour le Laplacien : régularisation évanescente + MFS."""
    T = TXT[lang]
    m, n = 120, 150
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    xb = np.c_[np.cos(t), np.sin(t)]; nb = xb.copy()
    ts = np.linspace(0, 2 * np.pi, n, endpoint=False); src = 2.2 * np.c_[np.cos(ts), np.sin(ts)]
    d = xb[:, None, :] - src[None]; r2 = (d ** 2).sum(-1)
    Au = -np.log(r2) / (4 * np.pi)
    Aq = -(d * nb[:, None, :]).sum(-1) / (2 * np.pi * r2)
    ex = lambda p: np.exp(p[:, 0]) * np.cos(p[:, 1]) + 0.5 * (p[:, 0] ** 2 - p[:, 1] ** 2)
    def dn(p):
        gx = np.exp(p[:, 0]) * np.cos(p[:, 1]) + p[:, 0]
        gy = -np.exp(p[:, 0]) * np.sin(p[:, 1]) - p[:, 1]
        return gx * p[:, 0] + gy * p[:, 1]
    u_ex, q_ex = ex(xb), dn(xb)
    acc = t < np.pi * 1.5          # données de Cauchy sur les 3/4 du bord
    rng = np.random.default_rng(1)
    f = u_ex[acc] * (1 + 0.01 * rng.standard_normal(acc.sum()))
    g = q_ex[acc] * (1 + 0.01 * rng.standard_normal(acc.sum()))
    M = np.r_[Au, Aq]
    # régularisation évanescente : min ||M c - U_k||² + ||données - C c||²/eps, U_k ← M c
    uk = np.r_[np.where(acc, 0, 0.0), np.where(acc, 0, 0.0)]
    uk[:m][acc] = f; uk[m:][acc] = g
    lam = 1e-10
    K = M.T @ M + lam * np.eye(n)
    hist = {}
    for k in range(1, 3001):
        rhs = uk.copy(); rhs[:m][acc] = f; rhs[m:][acc] = g
        c = np.linalg.solve(K, M.T @ rhs)
        uk = M @ c
        if k in (1, 10, 100, 3000):
            hist[k] = uk[:m].copy()
    fig = canvas(); ax = fig.add_axes([0.07, 0.16, 0.9, 0.76]); ax.set_facecolor(BG)
    ang = np.degrees(t)
    YT = u_ex.max() + 0.35
    ax.axvspan(0, 270, color="#ffffff", alpha=0.04)
    ax.text(135, YT, T["acc"], ha="center", color="#a6adc8", fontsize=13)
    ax.text(315, YT, T["inacc"], ha="center", color="#a6adc8", fontsize=13)
    ax.plot(ang[acc], f, "o", ms=4, color=MINT, label=T["data"])
    cols = {1: "#5b5b6a", 10: "#8a6aa8", 100: "#d59cf7", 3000: ORANGE}
    for k, v in hist.items():
        ax.plot(ang, v, color=cols[k], lw=2.6 if k == 3000 else 1.6,
                label=f"{T['it']} {k}")
    ax.plot(ang, u_ex, "--", color=FG, lw=1.4, label=T["exact"])
    ax.set_xlim(0, 360); ax.set_xticks(range(0, 361, 45))
    ax.set_xlabel(T["xl"], fontsize=13)
    ax.set_ylabel("u", fontsize=13)
    ax.tick_params(labelsize=11)
    for s in ax.spines.values(): s.set_color("#3c3c44")
    ax.set_ylim(u_ex.min() - 0.9, u_ex.max() + 1.0)
    ax.legend(loc="lower center", fontsize=11, frameon=False, ncol=6)
    save(fig, T["f"])


# --------------------------------------------------------------------------
def fig_sources_ponctuelles():
    """Canal à parois adhérentes, écoulement engendré par 3 forces ponctuelles."""
    Lx, Ly = 2.5, 1.0
    forces = np.array([[-1.4, 0.15], [0.1, -0.3], [1.3, 0.25]])
    F = np.array([[1.0, 0.6], [-0.4, 1.0], [-0.9, -0.5]])
    # bord du rectangle
    nb = 360
    s = np.linspace(0, 1, nb, endpoint=False)
    per = 2 * (2 * Lx + 2 * Ly); L = s * per
    def rect(Lv, a, b):
        p = np.empty((Lv.size, 2))
        for i, l in enumerate(Lv):
            if l < 2 * a: p[i] = (-a + l, -b)
            elif l < 2 * a + 2 * b: p[i] = (a, -b + l - 2 * a)
            elif l < 4 * a + 2 * b: p[i] = (a - (l - 2 * a - 2 * b), b)
            else: p[i] = (-a, b - (l - 4 * a - 2 * b))
        return p
    xb = rect(L, Lx, Ly)
    ns = 160; ts = np.linspace(0, 2 * np.pi, ns, endpoint=False)
    src = np.c_[(Lx + 1.0) * np.cos(ts), (Ly + 1.0) * np.sin(ts)]
    u_inc = stokeslet(xb, forces, forces) @ F.ravel()
    c, *_ = np.linalg.lstsq(stokeslet(xb, src, src), -u_inc, rcond=1e-13)
    xs = np.linspace(-Lx, Lx, 500); ys = np.linspace(-Ly, Ly, 200)
    X, Y = np.meshgrid(xs, ys); P = np.c_[X.ravel(), Y.ravel()]
    U = (stokeslet(P, forces, forces) @ F.ravel() + stokeslet(P, src, src) @ c).reshape(-1, 2)
    Ux, Uy = U[:, 0].reshape(X.shape), U[:, 1].reshape(X.shape)
    sp = np.hypot(Ux, Uy)
    fig = canvas(); ax = fig.add_axes([0, 0, 1, 1]); ax.set_facecolor(BG)
    ax.pcolormesh(X, Y, np.log10(sp + 1e-4), cmap="viridis", shading="gouraud", vmin=-2.2, vmax=-0.3)
    ax.streamplot(xs, ys, Ux, Uy, color="#ffffff", linewidth=0.6, density=2.4, arrowsize=0.7)
    for p, f in zip(forces, F):
        ax.add_patch(plt.Circle(p, 0.06, color=ORANGE, zorder=5))
        ax.annotate("", xy=p + 0.45 * f / np.linalg.norm(f), xytext=p,
                    arrowprops=dict(arrowstyle="-|>,head_width=0.5,head_length=0.9", color=ORANGE, lw=3), zorder=6)
    ax.set_xlim(-Lx, Lx); ax.set_ylim(-Ly, Ly); ax.axis("off")
    save(fig, "fig-sources-ponctuelles.jpg")


# --------------------------------------------------------------------------
def fig_thermique():
    """Plaque chauffée : équation de Helmholtz modifiée -Δu + k²u = f."""
    k = 1.6
    src = np.array([[-1.3, 0.2, 1.0], [0.3, -0.25, 0.7], [1.5, 0.35, 0.85], [0.6, 0.55, 0.4]])
    xs = np.linspace(-2.5, 2.5, 800); ys = np.linspace(-1, 1, 320)
    X, Y = np.meshgrid(xs, ys); T = np.zeros_like(X)
    for x0, y0, q in src:
        r = np.hypot(X - x0, Y - y0) + 0.025
        T += q * k0(k * r) / (2 * np.pi)
    T0 = T.copy()
    rng = np.random.default_rng(3)
    T += 0.003 * rng.standard_normal(T.shape)   # bruit de mesure façon caméra IR
    fig = canvas(); ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(T, extent=(-2.5, 2.5, -1, 1), origin="lower", cmap="inferno", vmin=0, vmax=np.percentile(T, 99.7),
              interpolation="bilinear")
    ax.contour(X, Y, T0, levels=np.linspace(0.08, 0.6, 8), colors="#ffffff", linewidths=0.5, alpha=0.45)
    for x0, y0, _ in src:
        ax.plot(x0, y0, "+", ms=16, mew=2, color=MINT)
    ax.set_xlim(-2.5, 2.5); ax.set_ylim(-1, 1); ax.axis("off")
    save(fig, "fig-sources-thermiques.jpg")


# --------------------------------------------------------------------------
def fig_plaque_orthotrope():
    """Imagerie qualitative dans un milieu orthotrope : carte de sensibilité."""
    a, b = 1.0, 0.45           # rigidités directionnelles (orthotropie)
    def G(dx, dy, k):
        rho = np.sqrt(dx ** 2 / a + dy ** 2 / b) + 1e-6
        return 0.25j * hankel1(0, k * rho) / np.sqrt(a * b)
    defects = np.array([[-0.6, 0.15], [0.9, -0.2]])
    ang = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    trx = np.c_[2.3 * np.cos(ang), 0.95 * np.sin(ang)]
    xs = np.linspace(-2.5, 2.5, 400); ys = np.linspace(-1, 1, 160)
    X, Y = np.meshgrid(xs, ys); I = np.zeros_like(X)
    for k in np.linspace(10, 22, 5):
        for s in trx[::4]:
            # champ diffusé (Born) mesuré aux récepteurs
            us = sum(G(trx[:, 0] - d[0], trx[:, 1] - d[1], k) * G(d[0] - s[0], d[1] - s[1], k) for d in defects)
            uinc = G(X - s[0], Y - s[1], k)
            adj = sum(G(X - r[0], Y - r[1], k) * np.conj(v) for r, v in zip(trx, us))
            I += np.real(uinc * adj) * k ** 2
    I = -I / np.abs(I).max()
    I = np.sign(I) * np.abs(I) ** 0.6       # contraste renforcé pour l'affichage
    fig = canvas(); ax = fig.add_axes([0, 0, 1, 1]); ax.set_facecolor(BG)
    ax.imshow(I, extent=(-2.5, 2.5, -1, 1), origin="lower", cmap="berlin", vmin=-1, vmax=1, interpolation="bilinear")
    ax.plot(trx[:, 0], trx[:, 1], "v", ms=6, color=MINT)
    for d in defects:
        ax.add_patch(plt.Circle(d, 0.13, fill=False, ec=ORANGE, lw=2, ls="--"))
    ax.set_xlim(-2.5, 2.5); ax.set_ylim(-1, 1); ax.axis("off")
    save(fig, "fig-plaque-orthotrope.jpg")


# --------------------------------------------------------------------------
def fig_module_young():
    """Module de Young d'un tissu mou contenant une inclusion rigide (tumeur)."""
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
    xs = np.linspace(0, 1, 160); X, Y = np.meshgrid(xs, xs)
    E = 1.0 + 0.15 * np.sin(3 * np.pi * X) * np.cos(2 * np.pi * Y)
    E += 3.0 / (1 + np.exp((np.hypot(X - 0.62, Y - 0.45) - 0.14) / 0.02))
    E += 1.6 / (1 + np.exp((np.hypot((X - 0.27) / 1.4, Y - 0.72) - 0.08) / 0.02))
    fig = canvas()
    ax = fig.add_axes([0.12, -0.42, 0.76, 1.9], projection="3d"); ax.set_facecolor(BG)
    ax.plot_surface(X, Y, E, cmap="plasma", rstride=2, cstride=2, linewidth=0, antialiased=True)
    ax.set_zlim(0.5, 4.5); ax.view_init(elev=32, azim=-58)
    ax.set_box_aspect((1.6, 1.2, 0.7))
    ax.axis("off")
    save(fig, "fig-module-young.jpg")


FIGURES = [fig_stokes_mfs, fig_frm_cauchy, fig_sources_ponctuelles,
           fig_thermique, fig_plaque_orthotrope, fig_module_young]

if __name__ == "__main__":
    import sys
    choix = sys.argv[1:]          # ex. : python3 outils/generer_figures.py thermique
    for f in FIGURES:
        if not choix or any(c in f.__name__ for c in choix):
            f()
