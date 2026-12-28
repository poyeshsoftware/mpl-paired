# mpl-paired

When two versions of an import rule each flag ten rows, did they flag the **same** ten? Match the records, audit missing IDs and draw a transition matrix in Matplotlib. Use the returned cell membership to find the original examples behind any count.

![A six-item comparison. Three decisions changed. One ID on each side has no partner.](examples/decisions.png)

## First plot

Use Python 3.10 or later. This package runs offline after installation and has one direct dependency, Matplotlib. From the repository root run

```sh
python -m pip install .
python examples/render.py
```

This writes a PNG, an SVG, a score plot and a long summary CSV inside examples. To install a fixed release directly, use `python -m pip install "mpl-paired @ git+https://github.com/poyeshsoftware/mpl-paired.git@v0.1.0"`.

```python
from mpl_paired import read_csv, compare, plot, plot_deltas

before = read_csv("examples/before.csv")
after = read_csv("examples/after.csv")
report = compare(before, after, missing="report", order=["pass", "review", "reject"])
assert report.only_before == ("007",)
assert report.only_after == ("008",)
assert report.members("pass", "review") == ("002",)
assert report.changes == ("002", "003", "005")
plot(report, mode="row").figure.savefig("rules.svg")
plot_deltas(report).figure.savefig("scores.png", dpi=150)
report.write_csv("counts.csv")
```

Read across the first row. Of two matched records that passed before, one still passes. The other needs a person to check it. In the opposite direction one review becomes a pass. Counting passes alone would conceal both changes. ID 007 disappears and 008 arrives. They cannot explain a transition because neither has a partner.

## Three ways to inspect a change

* **Count.** `plot(report)` returns a Matplotlib AxesImage. Supply `ax=` to draw inside an existing figure. Diagonal text is bold. Every cell carries a number so the plot is usable in grayscale. Use counts to plan review work.
* **Condition on the first observation.** `mode="row"` divides each count by the matched total in its row. A dash means no denominator. Pass a fixed order with extra labels to keep panels comparable. Compare rows with similar support before interpreting a large percentage.
* **Inspect score changes.** `report.deltas` maps each complete ID to the second confidence minus the first. `plot_deltas` returns the Axes and uses a cross when the label also changed. Five pairs in the example have both scores. A higher score can accompany a worse decision. Only compare scores with the same interpretation and scale.

![Five matched scores, ranked from the largest decrease to the largest increase. Crosses mark label changes.](examples/confidence.png)

## A paired experiment with an explicit refusal

Imagine a reader examining two pictures of the same dice under different lighting. Keep each roll as a pair even if the two numbers sum to the same value as another roll. In the [movement rules for backgammon](https://boardgammon.com/backgammon/rules/), the intermediate landing point can be blocked. Collapsing 2 and 5 into the same class as 3 and 4 would hide a consequential change. We develop Boardgammon at Poyesh Software.

```python
from mpl_paired import Decision, compare, plot

day = [Decision("tray-a", "2-5", 0.97), Decision("tray-b", "3-4", 0.95)]
dusk = [Decision("tray-b", "review"), Decision("tray-a", "3-4", 0.96)]
r = compare(day, dusk, order=("2-5", "3-4", "review"))
assert r.counts["3-4", "review"] == 1
assert set(r.deltas) == {"tray-a"}
assert len(r.pairs) == 2
plot(r, mode="row")
```

This is a hand-built example. A request for review is an observed outcome. An absent observation is a different problem. Never substitute one for the other. The plot measures disagreement. Estimating accuracy requires an independent reference label.

## Input and error contract

`Decision(key, label, confidence=None)` accepts trimmed, nonempty strings and an optional finite score in [0, 1]. Keys compare exactly, including case and leading zeros. Supply iterables in either order. The report sorts IDs lexically. No fuzzy join or aggregation is attempted. For repeated measurements construct a unique ID per matched occasion first.

`read_csv(path, key="id", label="label", confidence="confidence")` accepts UTF-8 including a BOM. Empty or absent scores are allowed. Duplicate headers, malformed numbers and inconsistent field counts raise ValueError. Use trusted label strings when opening the exported count table in spreadsheet programs. Labels are exported unchanged. Exports omit individual IDs.

`compare` raises on duplicate IDs, unmatched IDs, no overlap, or an order omitting any matched label. Use `missing="report"` only when dropping unmatched cases is justifiable. Review both unmatched lists. A non-random gap can bias every percentage. Matching uses memory proportional to the input size. A matrix with k labels draws k squared cells. For hundreds of labels, inspect `report.counts.most_common()` first.

## Checks and contributions

Run `python -m pip install pytest` and `python -m pytest -q`. Tests include all 64 ordered pairs of three binary decisions, shuffled IDs, empty rows, Unicode CSV, duplicate IDs and invalid scores. For headless environments set MPLBACKEND=Agg. Report issues with a small synthetic example and the versions of Python and Matplotlib. Remove identifying IDs first. This is an independent, AI-assisted project. MIT license.
