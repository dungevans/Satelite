from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({
    "pdf.fonttype": 42,
    "font.family": "sans-serif",
    "font.size": 8.6,
})

fig, ax = plt.subplots(figsize=(6.3, 2.75))
ax.set(xlim=(0.0, 19.2), ylim=(0.0, 6.7))
ax.axis("off")

navy = "#193653"
teal = "#00796b"
amber = "#aa4c13"
slate = "#3b5875"


def draw_box(x, y, w, h, title, subtitle, fc):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.04,rounding_size=0.16",
            fc=fc,
            ec="none",
        )
    )
    if subtitle:
        ax.text(
            x + w / 2,
            y + h * 0.70,
            title,
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
            fontsize=9.0,
            linespacing=1.12,
        )
        ax.text(
            x + w / 2,
            y + h * 0.28,
            subtitle,
            ha="center",
            va="center",
            color="#e9f2f7",
            fontsize=7.8,
            linespacing=1.18,
        )
    else:
        ax.text(
            x + w / 2,
            y + h / 2,
            title,
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
            fontsize=9.0,
        )


def arrow(x0, y0, x1, y1, color=navy):
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        arrowprops=dict(arrowstyle="-|>", lw=1.2, color=color, mutation_scale=11),
    )


# Left input node
draw_box(
    0.15,
    1.85,
    4.10,
    2.95,
    "Candidate Graph\n& Slot State",
    "ATP age & readiness\nVisibility preview\nLagged prices & loads",
    navy,
)

# Top branch: online policy
y_top = 3.85
h_top = 2.55
draw_box(
    5.10,
    y_top,
    4.10,
    h_top,
    "Actor Encoder\n(3 GNN layers)",
    "Intra-sat + inter-sat\n& edge updates",
    teal,
)
draw_box(
    9.95,
    y_top,
    4.35,
    h_top,
    "Feasibility Mask\n& Decoder",
    "Free terminals only;\nSTOP when empty",
    teal,
)
draw_box(
    15.05,
    y_top,
    3.95,
    h_top,
    "Maximal Feasible\nMatching",
    r"Action $c_{e,t}$" + "\n" + r"$\rightarrow$ ATP update & LP",
    navy,
)

# Bottom branch: training only
y_bot = 0.25
h_bot = 2.40
draw_box(
    5.10,
    y_bot,
    6.20,
    h_bot,
    "Critic Encoder (1 GNN layer)",
    "Decoupled graph gradients",
    amber,
)
draw_box(
    12.05,
    y_bot,
    6.95,
    h_bot,
    r"Value Estimate $V(o_t)$ & GAE",
    "Length-normalized PPO;\nBC warm-start on TLE",
    amber,
)

# Branching arrows
cy_in = 3.32
cy_top = y_top + h_top / 2
cy_bot = y_bot + h_bot / 2
for cy_target, col in [(cy_top, navy), (cy_bot, amber)]:
    ax.plot([4.25, 4.65, 4.65], [cy_in, cy_in, cy_target], color=col, lw=1.2)
    arrow(4.62, cy_target, 5.10, cy_target, color=col)

# Horizontal flow arrows
arrow(9.20, cy_top, 9.95, cy_top, color=slate)
arrow(14.30, cy_top, 15.05, cy_top, color=slate)
arrow(11.30, cy_bot, 12.05, cy_bot, color=amber)

# Training-only separator
ax.text(
    12.05,
    3.24,
    "Training only",
    ha="center",
    va="center",
    color=amber,
    fontweight="bold",
    fontsize=8.4,
)
ax.plot([5.10, 10.45], [3.24, 3.24], color=amber, lw=0.9, ls="--")
ax.plot([13.65, 19.00], [3.24, 3.24], color=amber, lw=0.9, ls="--")

fig.subplots_adjust(0, 0, 1, 1)
fig.savefig(Path(__file__).with_suffix(".pdf"), bbox_inches="tight", pad_inches=0.02)
