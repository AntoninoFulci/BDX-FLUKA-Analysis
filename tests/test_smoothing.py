# tests/test_smoothing.py

import ROOT

ROOT.gROOT.SetBatch(True)
from src.comparison import _build_smoothed_clone, _smooth_hist_logspace


def _make_hist(name="h"):
    # 100 bins over [0, 100], constant value 100 in ROOT bins 11..21 (0-based y idx 10..20)
    h = ROOT.TH1D(name, name, 100, 0.0, 100.0)
    for b in range(11, 22):
        h.SetBinContent(b, 100.0)
    return h


def test_constant_region_geometric_mean():
    h = _make_hist("h_const")
    ysm = _smooth_hist_logspace(h, sigma=2, x_max=None)
    assert len(ysm) == 100
    # center of constant block -> geometric mean of a constant is the constant
    assert abs(ysm[15] - 100.0) < 1.0


def test_clip_to_filled_range():
    h = _make_hist("h_clip")
    ysm = _smooth_hist_logspace(h, sigma=2, x_max=None)
    # before first filled bin (idx 10) and after last filled bin (idx 20) -> zero
    assert ysm[5] == 0.0
    assert ysm[25] == 0.0


def test_x_max_cutoff():
    h = _make_hist("h_xmax")
    # x_max=15.5 -> FindBin=16 -> hi = min(20, 15) = 15 ; bins > 15 zeroed
    ysm = _smooth_hist_logspace(h, sigma=2, x_max=15.5)
    assert ysm[15] != 0.0
    assert ysm[18] == 0.0


def test_empty_hist_returns_zeros():
    h = ROOT.TH1D("h_empty", "h_empty", 100, 0.0, 100.0)
    ysm = _smooth_hist_logspace(h, sigma=2, x_max=None)
    assert len(ysm) == 100
    assert float(ysm.sum()) == 0.0


def test_build_smoothed_clone_copies_contents():
    import numpy as np
    h = _make_hist("h_src")
    ysm = np.zeros(100)
    ysm[15] = 42.0
    hs = _build_smoothed_clone(h, ysm)
    assert hs.GetName() == "h_src_smooth"
    assert hs.GetBinContent(16) == 42.0  # ROOT bin 16 == y index 15
    assert hs.GetBinContent(11) == 0.0


def test_smooth_x_max_below_first_bin_returns_all_zeros():
    h = _make_hist("h_below")
    # filled bins are ROOT 11..21 (x in [10,21)); x_max=2.0 is below first filled bin
    ysm = _smooth_hist_logspace(h, sigma=2, x_max=2.0)
    assert len(ysm) == 100
    assert not ysm.any()  # inverted clip range -> entirely zeroed


def test_zero_sigma_keeps_positive_bins_without_blurring_and_respects_cutoff():
    h = ROOT.TH1D("zero_sigma", "", 4, 0., 4.)
    for i, value in enumerate([4., 0., 9., 25.], 1):
        h.SetBinContent(i, value)
    assert _smooth_hist_logspace(h, 0, x_max=2.5).tolist() == [4., 0., 9., 0.]


def test_smoothed_clone_preserves_implicit_errors_and_entries():
    h = ROOT.TH1D("implicit_errors", "", 2, 0., 2.)
    h.Sumw2(False)
    h.SetBinContent(1, 4.)
    h.SetBinContent(2, 1.)
    hs = _build_smoothed_clone(h, [25., 9.])
    assert hs.GetEntries() == h.GetEntries()
    assert [hs.GetBinError(i) for i in [1, 2]] == [2., 1.]
    assert not h.GetSumw2N()
