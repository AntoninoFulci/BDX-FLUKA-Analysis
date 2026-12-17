"""Read and write normalization and timing data from ROOT run summaries."""

import math
from array import array

import numpy as np
import ROOT

from .term_logging import info, metric_box


def _validate_eot(value: float) -> float:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"EOT must be finite and positive, got {value}")
    return value


class SimulationSummary:
    """Process run summaries and cache the total number of primary events."""

    def __init__(self, summary_dataframe):
        self.RSummary = summary_dataframe

    @classmethod
    def read_eot_from_file(cls, summary_file_path: str) -> float:
        """Read a usable EOT from a previously saved summary."""
        try:
            with ROOT.TFile(summary_file_path, "READ") as summary_file:
                if not summary_file or summary_file.IsZombie():
                    raise FileNotFoundError(f"Cannot open simulation summary file: {summary_file_path}")

                tree = summary_file.Get("SimSummary")
                if not tree:
                    raise ValueError(f"SimSummary tree not found in {summary_file_path}")
                if tree.GetEntry(0) <= 0:
                    raise ValueError("SimSummary has no readable EOT entry")
                eot = _validate_eot(tree.EOT)
        except Exception as exc:
            raise RuntimeError(f"Error reading EOT from summary file {summary_file_path}: {exc}") from exc

        info(f"Read EOT from existing summary file: {eot}")
        return eot

    def process_summary(self, output_file: ROOT.TFile) -> float:
        """Write one SimSummary entry and return the EOT for histogram normalization."""
        total_events = self.RSummary.Sum("TotEvents")
        mean_time = self.RSummary.Mean("AvgTime")
        # Trigger all three actions together. Separate multithreaded event loops
        # can return different row orders and pair a job with another's duration.
        timing = self.RSummary.AsNumpy(["StartTime", "TotTime"])
        eot = _validate_eot(total_events.GetValue())
        mean_avg_time = mean_time.GetValue()

        starts = np.asarray(timing["StartTime"], dtype=float)
        runtimes = np.asarray(timing["TotTime"], dtype=float)
        if not np.isfinite(starts).all() or not np.isfinite(runtimes).all() or (runtimes < 0).any():
            raise ValueError("StartTime and TotTime must be finite, and TotTime must be nonnegative")
        min_start = starts.min()
        max_end = (starts + runtimes).max()
        elapsed = max_end - min_start
        # The time integral of the active job count equals the sum of all runtimes.
        parallel_jobs = runtimes.sum() / elapsed if elapsed > 0 else 0.

        metric_box(
            "Run Summary",
            [
                ("Total primaries", f"{eot:.0f}"),
                ("Mean AvgTime/primary", f"{mean_avg_time:.3e} s"),
            ],
            color_code="94",
        )

        values = {
            "MeanAvgTime": mean_avg_time,
            "EOT": eot,
            "MinStart": min_start,
            "MaxEnd": max_end,
            "TotalDuration": elapsed,
            "AverageParallelJobs": parallel_jobs,
        }
        output_file.cd()
        tree = ROOT.TTree("SimSummary", "Summary of simulation")
        # ROOT stores pointers to these buffers until Fill.
        buffers = {name: array("d", [value]) for name, value in values.items()}
        for name, buffer in buffers.items():
            tree.Branch(name, buffer, f"{name}/D")
        if tree.Fill() < 0 or tree.Write() <= 0:
            raise OSError("Could not write SimSummary")
        return eot
