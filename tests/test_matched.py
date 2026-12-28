import csv
from itertools import product
import pytest
import matplotlib

matplotlib.use("Agg")
from mpl_paired import Decision as D, read_csv, compare, plot, plot_deltas

a, b, c = D("01", "hold", 0), D("02", "release", 1), D("01", "release", 0.7)


@pytest.mark.parametrize(
    "args",
    [
        ("", "a"),
        (" b", "c"),
        ("x", " "),
        ("x", "a", False),
        ("x", "a", float("nan")),
        ("x", "b", float("inf")),
        ("x", "b", -0.1),
        ("x", "b", 1.01),
    ],
)
def test_bad(args):
    with pytest.raises(ValueError):
        D(*args)


@pytest.mark.parametrize("l,r", [([a, a], [b]), ([a], [a, c]), ([a], [b]), ([], [])])
def test_bad_pairs(l, r):
    with pytest.raises(ValueError):
        compare(l, r)


def test_choices():
    with pytest.raises(ValueError):
        compare([a], [c], order=["hold"])
    with pytest.raises(ValueError):
        compare([a], [a], order=["hold", "hold"])
    with pytest.raises(ValueError):
        compare([a], [a], missing="drop")
    with pytest.raises(ValueError):
        compare([a], [b], missing="report")


def test_traces(tmp_path):
    p = compare([a, b], [c], missing="report", order=["hold", "release", "gone"])
    assert p.deltas == {"01": 0.7}
    assert p.only_before == ("02",)
    assert p.members("hold", "release") == ("01",)
    assert p.members("release", "release") == ()
    with pytest.raises(KeyError):
        p.members("release", "other")
    out = tmp_path / "t.csv"
    p.write_csv(out)
    with out.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 9 and sum(int(r["count"]) for r in rows) == 1
    im = plot(p, mode="row")
    assert im.get_array().mask.sum() == 6
    assert im.get_array()[0, 1] == 1 and im.get_array()[0, 0] == 0
    assert [t.get_text() for t in im.axes.texts].count("—") == 6
    assert plot(p).get_array().sum() == 1
    assert len(plot_deltas(p).collections) == 1
    with pytest.raises(ValueError):
        plot(p, mode="percent")
    with pytest.raises(ValueError):
        plot_deltas(compare([D("01", "ok")], [c]))


def test_exhaustive():
    for x, y in product(product(("hold", "release"), repeat=3), repeat=2):
        data = lambda labels: [D(str(i), j) for i, j in enumerate(labels)]
        p = compare(data(x), reversed(data(y)))
        assert sum(p.counts.values()) == 3
        assert p.changes == tuple(str(i) for i in range(3) if x[i] != y[i])
        assert all(
            p.counts[i, j] == len(p.members(i, j)) for i in p.labels for j in p.labels
        )


def test_csv(tmp_path):
    f = tmp_path / "t.csv"
    f.write_text('\ufeffid,label\n001,"read, ok"\n', encoding="utf-8")
    assert read_csv(f) == (D("001", "read, ok"),)
    for s in [
        "id,label,label",
        "id,label\nx,ok,extra",
        "id,label\nx",
        "id,label,confidence\nx,ok,bad",
    ]:
        f.write_text(s)
        with pytest.raises(ValueError):
            read_csv(f)


@pytest.mark.parametrize(
    "bad", ['id,label\nx,"ok"junk', 'id,label\nx,"open', 'id,"lab"el\nx,ok']
)
def test_bad_csv(tmp_path, bad):
    f = tmp_path / "malformed.csv"
    f.write_text(bad)
    with pytest.raises(ValueError, match="malformed CSV"):
        read_csv(f)


def test_price_literal():
    one = [D("item", r"$\notarealcommand$")]
    im = plot(compare(one, one))
    im.figure.canvas.draw()
    assert not im.axes.get_xticklabels()[0].get_parse_math()
    assert not im.axes.get_yticklabels()[0].get_parse_math()
