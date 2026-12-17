"""Sensitivity of the detector to three things we got wrong on the robot: colour, ball size, pin size.
Data: turtle-bowl docs/detection_dr_failure.json (24 simulated frames, one factor at a time)."""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src = sys.argv[1]
d = json.load(open(src))
S, L = d["sweeps"], d["levels"]
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
panels = [("hue", "white balance shift (OpenCV hue units)", "Colour"),
          ("ball_size", "configured ball radius / true radius", "Ball size"),
          ("pin_size", "configured pin height / true height", "Pin size")]
fig, axs = plt.subplots(1, 3, figsize=(11, 3.3), sharey=True)
for ax, (k, xl, title) in zip(axs, panels):
    xs = L[k]
    ax.axvspan(xs[xs.index(1) if 1 in xs else xs.index(0)] - (0.02 if k != "hue" else 1.5), xs[xs.index(1) if 1 in xs else xs.index(0)] + (0.02 if k != "hue" else 1.5), color="#e6e8ec", zorder=0)
    ax.plot(xs, [r["ball_ok"] for r in S[k]], "-o", color="#1f5fbf", lw=2, ms=4, label="ball within 3 cm")
    ax.plot(xs, [r["pin_recall"] for r in S[k]], "-s", color="#c2362b", lw=2, ms=4, label="pins found")
    ax.set_xlabel(xl)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_ylim(-3, 104)
    ax.grid(axis="y", color="#eef0f3")
axs[0].set_ylabel("success (%)")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, loc="lower center", ncol=2, fontsize=10)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig("assets/img/dr_sensitivity.png", dpi=170)
print("ok")
