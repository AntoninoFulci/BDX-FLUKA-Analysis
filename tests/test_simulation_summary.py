"""Run timing and normalization must survive the ROOT cache round trip."""
from array import array

import pytest
import ROOT

from src.simulation_summary import SimulationSummary


def write_tree(path, name, columns, rows):
    with ROOT.TFile(str(path), "RECREATE"):
        tree = ROOT.TTree(name, name)
        buffers = [array("d", [0.]) for _ in columns]
        for column, buffer in zip(columns, buffers):
            tree.Branch(column, buffer, f"{column}/D")
        for row in rows:
            for buffer, value in zip(buffers, row):
                buffer[0] = value
            tree.Fill()
        tree.Write()


def summarize(tmp_path, rows):
    source = tmp_path / "source.root"
    target = tmp_path / "summary.root"
    write_tree(source, "RunSummary", ["TotEvents", "AvgTime", "StartTime", "TotTime"], rows)
    frame = ROOT.RDataFrame("RunSummary", str(source))
    with ROOT.TFile(str(target), "RECREATE") as output:
        eot = SimulationSummary(frame).process_summary(output)
    assert frame.GetNRuns() == 1
    assert SimulationSummary.read_eot_from_file(str(target)) == eot
    return target


def test_overlapping_jobs_keep_elapsed_seconds_and_pairing(tmp_path):
    start = 1711846799.0  # One second before European daylight saving time starts.
    path = summarize(tmp_path, [(10., .1, start, 8.), (5., .3, start + 2., 3.)])
    with ROOT.TFile(str(path), "READ") as output:
        summary = output.Get("SimSummary")
        summary.GetEntry(0)
        assert summary.EOT == 15.
        assert summary.MeanAvgTime == pytest.approx(.2)
        assert summary.MinStart == start
        assert summary.MaxEnd == start + 8.
        assert summary.TotalDuration == 8.
        assert summary.AverageParallelJobs == pytest.approx(11. / 8.)


@pytest.mark.parametrize("eot", [0., -1., float("inf"), float("nan")])
def test_invalid_normalization_rejected_before_writing(tmp_path, eot):
    with pytest.raises(ValueError, match="EOT"):
        summarize(tmp_path, [(eot, .1, 0., 1.)])
    with ROOT.TFile(str(tmp_path / "summary.root"), "READ") as output:
        assert not output.Get("SimSummary")


@pytest.mark.parametrize("rows", [[], [(0.,)], [(-1.,)], [(float("inf"),)], [(float("nan"),)]])
def test_unusable_cached_eot_fails_early(tmp_path, rows):
    path = tmp_path / "cache.root"
    write_tree(path, "SimSummary", ["EOT"], rows)
    with pytest.raises(RuntimeError, match="EOT"):
        SimulationSummary.read_eot_from_file(str(path))


def test_zero_duration_parallel_jobs_are_zero(tmp_path):
    path = summarize(tmp_path, [(1., 0., 10., 0.)])
    with ROOT.TFile(str(path), "READ") as output:
        summary = output.Get("SimSummary")
        summary.GetEntry(0)
        assert summary.TotalDuration == 0.
        assert summary.AverageParallelJobs == 0.


@pytest.mark.parametrize("start,duration", [(float("nan"), 1.), (1., float("inf")), (1., -1.)])
def test_invalid_job_times_rejected(tmp_path, start, duration):
    with pytest.raises(ValueError, match="TotTime"):
        summarize(tmp_path, [(10., .1, start, duration)])
