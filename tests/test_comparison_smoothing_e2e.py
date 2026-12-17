# tests/test_comparison_smoothing_e2e.py

import re

import pytest
import ROOT

ROOT.gROOT.SetBatch(True)

from src.comparison import compare_histograms_overlay
from src.config import ComparisonConfig


def _write_root(path, name, peak_bin):
    f = ROOT.TFile(str(path), "RECREATE")
    h = ROOT.TH1D(name, name, 100, 0.0, 100.0)
    for b in range(1, 101):
        # smooth-ish bump so log-space smoothing has positive bins
        val = 100.0 * (2.71828 ** (-((b - peak_bin) ** 2) / 200.0))
        if val > 1e-6:
            h.SetBinContent(b, val)
    h.Write()
    f.Close()


def _run(tmp_path, mode):
    f1 = tmp_path / "a.root"
    f2 = tmp_path / "b.root"
    _write_root(f1, "ha", 30)
    _write_root(f2, "hb", 60)
    cmp = ComparisonConfig(
        output=f"smooth_{mode}",
        files=[str(f1), str(f2)],
        hists=["ha", "hb"],
        labels=["A", "B"],
        smoothing=mode,
        output_directory=str(tmp_path),
    )
    compare_histograms_overlay(cmp, output_dir=str(tmp_path))
    return tmp_path / f"smooth_{mode}.pdf"


def test_overlay_mode_produces_pdf(tmp_path):
    out = _run(tmp_path, "overlay")
    assert out.exists() and out.stat().st_size > 0


def test_replace_mode_produces_pdf(tmp_path):
    out = _run(tmp_path, "replace")
    assert out.exists() and out.stat().st_size > 0


def test_off_mode_produces_pdf(tmp_path):
    out = _run(tmp_path, "off")
    assert out.exists() and out.stat().st_size > 0


def _run_three(tmp_path, smoothing, smooth_hists):
    paths = []
    for i, (n, pk) in enumerate((("ha", 20), ("hb", 50), ("hc", 80))):
        p = tmp_path / f"{n}.root"
        _write_root(p, n, pk)
        paths.append(str(p))
    cmp = ComparisonConfig(
        output="smooth_sel",
        files=paths,
        hists=["ha", "hb", "hc"],
        labels=["A", "B", "C"],
        smoothing=smoothing,
        smooth_hists=smooth_hists,
        output_directory=str(tmp_path),
    )
    compare_histograms_overlay(cmp, output_dir=str(tmp_path))
    return tmp_path / "smooth_sel.pdf"


def test_smooth_hists_by_index_produces_pdf(tmp_path):
    # Smooth only the 2nd and 3rd histograms (indices 1, 2); 1st draws normally
    out = _run_three(tmp_path, "overlay", [1, 2])
    assert out.exists() and out.stat().st_size > 0


def test_smooth_hists_by_label_produces_pdf(tmp_path):
    out = _run_three(tmp_path, "overlay", ["B", "C"])
    assert out.exists() and out.stat().st_size > 0


def test_smooth_hists_none_smooths_all(tmp_path):
    out = _run_three(tmp_path, "overlay", None)
    assert out.exists() and out.stat().st_size > 0


@pytest.mark.parametrize("sigma", [-1, float("inf"), float("nan"), "invalid"])
def test_invalid_sigma_fails_before_exports(tmp_path, sigma):
    paths = [tmp_path / f"{name}.root" for name in ("a", "b")]
    for path in paths:
        _write_root(path, path.stem, 50)
    cmp = ComparisonConfig(output="invalid", files=list(map(str, paths)), hists=["a", "b"],
                           labels=["A", "B"], smoothing="overlay", smoothing_sigma=sigma)
    with pytest.raises(ValueError, match="smoothing_sigma"):
        compare_histograms_overlay(cmp, str(tmp_path))
    assert not (tmp_path / "invalid.xlsx").exists()
    assert not (tmp_path / "invalid.pdf").exists()


@pytest.mark.parametrize("mode", ["overlay", "replace"])
@pytest.mark.parametrize("y_max", [None, 42.])
def test_cropped_smoothed_curve_sets_visible_maximum_and_legend(tmp_path, mode, y_max, monkeypatch):
    path = tmp_path / "spectra.root"
    with ROOT.TFile(str(path), "RECREATE"):
        for name, peak in [("low", 1.), ("high", 1e12)]:
            h = ROOT.TH1D(name, name, 3, 0., 3.)
            for i, value in enumerate([1., 1., peak], 1):
                h.SetBinContent(i, value)
            h.Write()
    cmp = ComparisonConfig(output="smoothed", files=[str(path)] * 2, hists=["low", "high"],
                           labels=["Low", "High"], smoothing=mode, smoothing_sigma=1.,
                           smooth_hists=[1], x_min=0., x_max=2., y_min=0.1, y_max=y_max)
    cmp.save_macro = True
    sources = {}
    clone = ROOT.TH1D.Clone

    def record_clone(histogram, name):
        sources[name] = histogram.GetName()
        return clone(histogram, name)

    monkeypatch.setattr(ROOT.TH1D, "Clone", record_clone)
    compare_histograms_overlay(cmp, str(tmp_path))
    macro = (tmp_path / "smoothed.C").read_text()
    maximum = float(re.search(r"low\w*->SetMaximum\(([^)]+)\)", macro).group(1))
    if y_max is None:
        # Smoothing pulls the peak outside the crop into the second visible bin.
        assert 3500 < maximum < 10000
    else:
        assert maximum == y_max
    assert sources["high_legend"] == "high_smooth"
    assert sources["low_legend"] == "low"
