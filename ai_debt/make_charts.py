# Written with AI assistance (Claude, Anthropic). See AI_DISCLOSURE.md.
import csv, datetime as dt
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as md

NAVY, OX, GREY, GOLD = "#1f3a5f", "#8b1e2d", "#8a8f98", "#c58b1b"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 10, "axes.titleweight": "bold"})
import os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data") + "/"
OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "charts")
os.makedirs(OUTDIR, exist_ok=True)
d = lambda s: dt.date.fromisoformat(s)

# ---------- Fig 1: Hyperion principal outstanding vs lease / RVG / chip generations ----------
rows = [r for r in csv.DictReader(open(D+"beignet_hyperion_factor_yearend.csv"))]
pts = [(d(r["date"]), float(r["principal_factor"])) for r in rows]
pts = [(d("2025-10-21"), 1.0), (d("2029-03-30"), 1.0)] + [p for p in pts if p[0] > d("2025-10-21")]
pts.sort()
AMT = 27.29385
fig, ax = plt.subplots(figsize=(7.2, 2.45))
x = [p[0] for p in pts]; y = [p[1]*AMT for p in pts]
ax.fill_between(x, y, step=None, color=NAVY, alpha=.18); ax.plot(x, y, color=NAVY, lw=2)
ax.axvspan(d("2029-06-30"), d("2033-06-30"), color=GOLD, alpha=.18, lw=0)
ax.text(d("2031-06-30"), 12.5, "Initial\n4-yr lease\n(if it starts\nmid-2029)", ha="center", va="center", fontsize=7, color="#7a5410")
ax.annotate("", xy=(d("2045-06-30"), 3.2), xytext=(d("2029-06-30"), 3.2),
            arrowprops=dict(arrowstyle="<->", color=GREY, lw=1))
ax.text(d("2037-06-30"), 3.9, "Meta's capped residual-value guarantee: first 16 years of operations", ha="center", fontsize=7.5, color="#444")
for xx, lab, dx in [(d("2033-12-30"), "end-2033: 92% owed ($25.1bn)", 300), (d("2043-12-30"), "end-2043: 49% owed ($13.3bn)", 300)]:
    yy = dict(pts)[xx]*AMT
    ax.plot(xx, yy, "o", color=OX, ms=5); ax.text(xx+dt.timedelta(days=dx), yy+0.8, lab, ha="left", va="bottom", fontsize=7.5, color=OX, fontweight="bold")
for x0, g, yy in [("2026-01-01","Blackwell '26",33.2),("2027-01-01","Rubin '27-28",31.2),("2029-01-01","Feynman '29-30",33.2)]:
    ax.axvline(d(x0), color=GREY, lw=.6, ls=":")
    ax.text(d(x0)+dt.timedelta(days=40), yy, g, ha="left", fontsize=7, color="#555")
ax.text(d("2033-06-30"), 33.2, "Dominant Nvidia generation (BI forecast; none given after 2030)", ha="left", fontsize=7, color="#777")
ax.set_ylim(0, 35); ax.set_xlim(d("2025-07-01"), d("2049-12-31"))
ax.set_ylabel("Principal outstanding ($bn)")
ax.xaxis.set_major_locator(md.YearLocator(4)); ax.xaxis.set_major_formatter(md.DateFormatter("%Y"))
ax.set_title("Hyperion bond: debt still owed vs. lease term and chip generations", loc="left")
fig.tight_layout(); fig.savefig(OUTDIR+"/fig1_hyperion.png", dpi=220); plt.close(fig)

# ---------- Fig 2: CoreWeave maturities, bonds vs loans ----------
yrs  = [2028, 2029, 2030, 2031, 2032, 2033]
bond = [0, 0, 2.011, 7.0875, 7.4154, 4.200]
loan = [1.347, 1.231, 8.409, 2.301, 2.900, 0.002]
fig, ax = plt.subplots(figsize=(3.55, 2.9))
ax.bar(yrs, loan, color=GREY, label="Secured loans (1st lien)")
ax.bar(yrs, bond, bottom=loan, color=OX, label="Unsecured & convertible bonds (bullet)")
for X, a, b in zip(yrs, loan, bond):
    ax.text(X, a+b+.25, f"{a+b:.1f}", ha="center", fontsize=7.5)
ax.set_ylabel("$bn maturing"); ax.set_ylim(0, 12.5); ax.set_xticks(yrs)
ax.legend(fontsize=6.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=1)
ax.set_title("CoreWeave: $36.9bn debt by maturity", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(OUTDIR+"/fig2_coreweave.png", dpi=220); plt.close(fig)

# ---------- Fig 3: market stress, three panels ----------
def load(fn, col):
    out = []
    for r in csv.DictReader(open(D+fn)):
        if "first print (pricing day)" in (r.get("note") or ""): continue
        out.append((d(r["date"]), float(r[col])))
    return out
bei = load("beignet_hyperion_gspread_daily.csv", "g_spread_bp")
crw = load("coreweave_9.75_2031_gspread_weekly.csv", "g_spread_bp")
orc = load("oracle_cds5y_weekly.csv", "cds_5y_bp")
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.35))
spec = [(bei, "Hyperion bond (A+)\nspread over Treasuries", NAVY, 134, "issue"),
        (crw, "CoreWeave 9¾% 2031 (B)\nspread over Treasuries", OX, 586, "issue"),
        (orc, "Oracle 5-yr CDS\n(low 33 in Feb 2025)", GOLD, None, None)]
for ax, (s, t, c, iss, _) in zip(axs, spec):
    ax.plot([p[0] for p in s], [p[1] for p in s], color=c, lw=1.4)
    ax.set_title(t, fontsize=8, loc="left"); ax.set_xlim(d("2025-01-01"), d("2026-12-15"))
    ax.xaxis.set_major_locator(md.MonthLocator([1, 7])); ax.xaxis.set_major_formatter(md.DateFormatter("%b\n%y"))
    ax.tick_params(labelsize=7); ax.axvline(d("2026-11-25"), color="#999", lw=.7, ls="--"); ax.set_xlim(d("2025-01-01"), d("2026-12-20"))
    last = s[-1]; ax.text(last[0], last[1], f" {last[1]:.0f}", fontsize=7.5, color=c, va="center", fontweight="bold")
    if iss: ax.axhline(iss, color="#bbb", lw=.7); ax.text(d("2025-01-15"), iss, f"at issue {iss}", fontsize=6.5, color="#777", va="bottom")
axs[0].set_ylabel("basis points", fontsize=7.5)
fig.text(0.99, 0.01, "Dashed line: 25 Nov 2026, when both bonds hit their widest spread", ha="right", fontsize=6.5, color="#666")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUTDIR+"/fig3_stress.png", dpi=220); plt.close(fig)
print("charts ok")
