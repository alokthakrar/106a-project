"""Two top-down sketches: the aim geometry of a bat strike, and the path to the stance."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Wedge

plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10})
BLUE, RED, GREY, CY = "#2a6fe0", "#c2362b", "#555555", "#0aa5bd"
fig, axs = plt.subplots(1, 2, figsize=(11, 4.6))

# ---------------- (a) aim geometry
ax = axs[0]
rho, bat = 0.335, 0.35
ax.add_patch(Circle((0, 0), bat, fc="#f6f6f2", ec="#cfcfc8", lw=1, ls="--", zorder=0))
ax.add_patch(Circle((0, 0), 0.07, fc=GREY, ec="#222", zorder=4))
ax.plot([0, bat], [0, 0], color=BLUE, lw=7, solid_capstyle="butt", zorder=3)
ax.add_patch(Circle((rho, 0.0), 0.0356, fc=BLUE, ec="#1d4ea3", zorder=5))
ax.plot([rho, rho], [0.04, 0.93], color=CY, lw=3.5, zorder=4)
ax.add_patch(FancyArrowPatch((rho, 0.80), (rho, 0.95), arrowstyle="-|>", mutation_scale=18, lw=0, color=CY, zorder=4))
for row in range(4):
    for k in range(row + 1):
        ax.add_patch(Circle((rho + (k - row / 2) * 0.052, 1.05 + 0.045 * row), 0.012, fc=RED, ec="#7f1d1d", lw=0.4, zorder=5))
ax.plot([rho - 0.065, rho - 0.065, rho], [0.0, 0.065, 0.065], color="#222", lw=1.2, zorder=6)
ax.add_patch(FancyArrowPatch((0.20, 0.03), (0.06, 0.26), arrowstyle="-|>", mutation_scale=14, lw=1.6, color=GREY, connectionstyle="arc3,rad=-0.45", zorder=5))
ax.annotate("", xy=(0.0, -0.12), xytext=(rho, -0.12), arrowprops=dict(arrowstyle="<->", lw=1))
ax.text(rho / 2, -0.19, r"$\rho$ = 0.335 m", ha="center")
ax.text(-0.10, 0.10, "robot centre", fontsize=9, ha="right", va="bottom")
ax.text(rho + 0.04, 0.45, "ball leaves along\nthe tangent", color=CY, fontsize=10)
ax.text(0.10, 0.34, "swing", color=GREY, fontsize=9)
ax.text(bat + 0.01, 0.04, "tip", fontsize=9, color=BLUE)
ax.text(rho + 0.10, 1.12, "rack", color=RED)
ax.set_xlim(-0.45, 0.85); ax.set_ylim(-0.30, 1.30); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(a) Aim: the throw is perpendicular to the bat", loc="left", fontweight="bold", fontsize=10)

# ---------------- (b) path to the stance
ax = axs[1]
ball = np.array([0.0, 0.0])
rack = np.array([0.0, 0.95])
ax.add_patch(Circle(rack, 0.54, fc="#fff6e6", ec="#e0a53a", lw=1.4, ls="--", zorder=0))
ax.add_patch(Circle(ball, 0.42, fc="#fff6e6", ec="#e0a53a", lw=1.4, ls="--", zorder=0))
for row in range(4):
    for k in range(row + 1):
        ax.add_patch(Circle((rack[0] + (k - row / 2) * 0.052, rack[1] + 0.045 * row - 0.07), 0.012, fc=RED, ec="#7f1d1d", lw=0.4, zorder=5))
ax.add_patch(Circle(ball, 0.0356, fc=BLUE, ec="#1d4ea3", zorder=6))
stance = np.array([-0.335, 0.0])
ax.plot([stance[0], ball[0] - 0.04], [0, 0], color=BLUE, lw=6, solid_capstyle="butt", zorder=4)
ax.add_patch(Circle(stance, 0.07, fc=GREY, ec="#222", zorder=7))
start = np.array([0.95, 0.35])
t = np.linspace(0, 1, 60)[:, None]
p0, p1, p2, p3 = start, np.array([0.95, -0.75]), np.array([-0.30, -0.95]), np.array([-0.335, -0.40])
pts = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3
ax.plot(pts[:, 0], pts[:, 1], color="#222", lw=2.2, ls=(0, (1, 1.6)), zorder=5)
ax.plot([stance[0], stance[0]], [-0.40, -0.09], color="#222", lw=3, zorder=5)
ax.add_patch(FancyArrowPatch((stance[0], -0.20), (stance[0], -0.08), arrowstyle="-|>", mutation_scale=16, lw=0, color="#222", zorder=6))
ax.add_patch(Circle(start, 0.06, fc="#bbbbbb", ec="#555", zorder=7))
ax.text(start[0] - 0.02, start[1] + 0.12, "start", ha="center")
ax.text(stance[0] - 0.10, -0.17, "run-in", ha="right")
ax.text(0.0, -0.30, "keep-out\n(0.42 m)", ha="center", color="#a87410", fontsize=9)
ax.text(0.72, 1.28, "keep-out (0.54 m)", ha="center", color="#a87410", fontsize=9)
ax.plot([ball[0], ball[0]], [0.04, 0.58], color=CY, lw=3, zorder=4)
ax.set_xlim(-0.95, 1.25); ax.set_ylim(-1.15, 1.60); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(b) Staging and run-in", loc="left", fontweight="bold", fontsize=10)
fig.tight_layout()
fig.savefig("assets/img/aim_geometry.png", dpi=170)

# ---------------- swing sequence strip from the MuJoCo renders
from PIL import Image
S = "/Users/alokthakrar/classes/106a/turtle-bowl/ros2_ws/src/turtlebowl/docs/system_assets/"
ims = [Image.open(S + f"rollout_{k}_white.png").convert("RGB") for k in (0, 2, 4)]
import numpy as np
arr = [np.array(i) for i in ims]
mask = np.any([np.any(a < 235, axis=2) for a in arr], axis=0)
ys, xs = np.nonzero(mask)
box = (max(xs.min() - 15, 0), max(ys.min() - 15, 0), min(xs.max() + 15, arr[0].shape[1]), min(ys.max() + 15, arr[0].shape[0]))
crops = [Image.fromarray(a).crop(box) for a in arr]
w, h = crops[0].size
strip = Image.new("RGB", (w * 3, h), "white")
for k, c in enumerate(crops):
    strip.paste(c, (k * w, 0))
strip.save("assets/img/swing_sequence.png")
print(strip.size)
