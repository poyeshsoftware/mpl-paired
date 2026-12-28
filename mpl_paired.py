"""Count paired categorical decisions and show the actual denominators."""

from collections import Counter
import csv
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Decision:
    key: str
    label: str
    confidence: float | None = None

    def __post_init__(self):
        for val in (self.key, self.label):
            if not isinstance(val, str) or not val.strip() or val.strip() != val:
                raise ValueError(
                    f"Expected non-blank trimmed ID and label, got {val!r}"
                )
        v = self.confidence
        if v is not None and (
            type(v) not in (int, float) or not 0 <= v <= 1 or not isfinite(v)
        ):
            raise ValueError("confidence must be a finite number between zero and one")


def read_csv(path, *, key="id", label="label", confidence="confidence"):
    """Read UTF-8 CSV without numeric ID coercion. Empty scores are optional."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f, strict=True)
        try:
            cols = r.fieldnames or []
            if (
                not {key, label} <= set(cols)
                or len(cols) != len(set(cols))
                or key == label
                or confidence in {key, label}
            ):
                raise ValueError(
                    "Use unique headers including the selected ID and label"
                )
            out = []
            for row in r:
                try:
                    if None in row or None in row.values():
                        raise ValueError("ragged record")
                    v = row.get(confidence, "")
                    out.append(Decision(row[key], row[label], float(v) if v else None))
                except ValueError as exc:
                    raise ValueError(
                        f"{path}, ending line {r.line_num}: {exc}"
                    ) from exc
        except csv.Error as exc:
            raise ValueError(
                f"{path}: malformed CSV near line {r.reader.line_num}: {exc}"
            ) from exc
    return tuple(out)


def _index(rows):
    by_id = {}
    for d in rows:
        if not isinstance(d, Decision):
            raise TypeError("expected Decision objects")
        if d.key in by_id:
            raise ValueError(f"duplicate ID: {d.key}")
        by_id[d.key] = d
    return by_id


@dataclass(frozen=True)
class Comparison:
    labels: tuple[str, ...]
    pairs: tuple[tuple[Decision, Decision], ...]
    only_before: tuple[str, ...]
    only_after: tuple[str, ...]

    @property
    def changes(self):
        return tuple(a.key for a, b in self.pairs if a.label != b.label)

    @property
    def counts(self):
        return Counter((a.label, b.label) for a, b in self.pairs)

    @property
    def deltas(self):
        return {
            a.key: b.confidence - a.confidence
            for a, b in self.pairs
            if a.confidence is not None and b.confidence is not None
        }

    def members(self, source, target):
        """Stable list of IDs to inspect behind a chart cell."""
        if source not in self.labels or target not in self.labels:
            raise KeyError((source, target))
        return tuple(
            a.key for a, b in self.pairs if a.label == source and b.label == target
        )

    def write_csv(self, path):
        """Emit long counts including zero cells and row totals, without case identifiers."""
        counts = self.counts
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["before", "after", "count", "row_total"])
            for i in self.labels:
                n = sum(counts[i, j] for j in self.labels)
                for j in self.labels:
                    w.writerow([i, j, counts[i, j], n])


def compare(before, after, *, missing="raise", order=None):
    """Match by ID. With missing='report', exclude unmatched rows and retain their IDs."""
    if missing not in ("raise", "report"):
        raise ValueError("missing must be raise or report")
    a, b = _index(before), _index(after)
    left = tuple(sorted(a.keys() - b.keys()))
    right = tuple(sorted(b.keys() - a.keys()))
    if (left or right) and missing == "raise":
        raise ValueError(
            f"unmatched IDs: {len(left)} before only, {len(right)} after only"
        )
    keys = sorted(a.keys() & b.keys())
    if not keys:
        raise ValueError("no matched observations")
    labels = {x[k].label for k in keys for x in (a, b)}
    if isinstance(order, (str, bytes)):
        raise ValueError("provide a sequence of labels")
    names = tuple(sorted(labels) if order is None else order)
    if (
        any(not isinstance(x, str) or not x.strip() or x != x.strip() for x in names)
        or len(names) != len(set(names))
        or not labels <= set(names)
    ):
        raise ValueError("order must include every observed label without duplicates")
    return Comparison(names, tuple((a[k], b[k]) for k in keys), left, right)


def plot(result, *, mode="count", ax=None):
    """Draw counts or conditional row percentages. An empty row has no percentage."""
    if mode not in ("count", "row"):
        raise ValueError("mode must be count or row")
    from matplotlib import pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    names = result.labels
    if ax is None:
        w = max(5.5, 0.87 * len(names) + 2.5)
        _, ax = plt.subplots(figsize=(w, w - 0.5), layout="constrained")
    counts = result.counts
    rows = [[counts[i, j] for j in names] for i in names]
    totals = list(map(sum, rows))
    row_mode = mode == "row"
    values = [
        [(c / total if total else float("nan")) if row_mode else c for c in r]
        for r, total in zip(rows, totals)
    ]
    vmax = 1 if row_mode else max(map(max, rows))
    cmap = LinearSegmentedColormap.from_list(
        "paired", ["#f2f7f9", "#8eccd1", "#124365"]
    )
    cmap = cmap.with_extremes(bad="#e3e3e3")
    im = ax.imshow(values, cmap=cmap, vmin=0, vmax=vmax, interpolation="nearest")
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            v = values[i][j]
            text = (f"{v:.1%}\n({c})" if totals[i] else "—") if row_mode else str(c)
            color = "white" if v / vmax >= 0.79 else "black"
            ax.text(
                j,
                i,
                text,
                va="center",
                ha="center",
                fontweight="bold" if i == j else "normal",
                color=color,
            )
    ax.set_xticks(range(len(names)), names, rotation=22, ha="right", parse_math=False)
    ax.set_yticks(
        range(len(names)),
        [f"{name}  (n={n})" for name, n in zip(names, totals)],
        parse_math=False,
    )
    ax.set_xlabel("After")
    ax.set_ylabel("Before")
    ax.set_title(
        f"{len(result.changes)} changed out of {len(result.pairs)} matched\n"
        f"Unmatched rows: {len(result.only_before)} before, {len(result.only_after)} after",
        loc="left",
        pad=16,
    )
    return im


def plot_deltas(result, *, ax=None):
    """Show every paired confidence difference. Crosses denote changed labels."""
    from matplotlib import pyplot as plt

    delta = result.deltas
    if not delta:
        raise ValueError("no paired confidence scores")
    if ax is None:
        _, ax = plt.subplots(figsize=(7, 3.8), layout="constrained")
    changed = set(result.changes)
    seq = sorted(delta, key=lambda k: (delta[k], k))
    ax.axhline(0, color="#626b78", linewidth=0.9)
    for flag, marker, color, label in [
        (False, "o", "#126984", "Same label"),
        (True, "x", "#ad4812", "Changed label"),
    ]:
        xs = [i for i, k in enumerate(seq, 1) if (k in changed) == flag]
        if xs:
            ax.scatter(
                xs,
                [delta[seq[i - 1]] for i in xs],
                marker=marker,
                color=color,
                label=label,
            )
    ax.set(
        xlabel="Pairs ranked by difference",
        ylabel="After minus before",
        title=f"Confidence available for {len(seq)} / {len(result.pairs)} matched pairs",
    )
    from matplotlib.ticker import MaxNLocator

    ax.xaxis.set_major_locator(MaxNLocator(integer=True, min_n_ticks=1))
    ax.legend()
    return ax
