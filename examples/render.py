"""Run from an installed example directory or a checkout with the module on sys.path."""

from pathlib import Path
from mpl_paired import compare, read_csv, plot, plot_deltas

folder = Path(__file__).parent
sample = compare(
    read_csv(folder / "before.csv"),
    read_csv(folder / "after.csv"),
    missing="report",
    order=["pass", "review", "reject"],
)
assert sample.changes == ("002", "003", "005")
assert sample.members("pass", "review") == ("002",)
assert sample.only_before == ("007",) and sample.only_after == ("008",)
sample.write_csv(folder / "transitions.csv")
im = plot(sample, mode="row")
im.figure.savefig(folder / "decisions.png", dpi=145)
im.figure.savefig(folder / "decisions.svg", metadata={"Date": None})
plot_deltas(sample).figure.savefig(folder / "confidence.png", dpi=145)
