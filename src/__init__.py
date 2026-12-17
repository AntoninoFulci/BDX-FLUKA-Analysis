"""BDX Analysis Package public API."""

from .comparison import compare_histograms_overlay
from .config import (
    AnalysisConfig,
    BoxSurfaceConfig,
    HistogramConfig,
    ParticleConfig,
    SurfaceConfig,
)
from .core import Analysis
from .export_histograms import (
    Exporter,
    export_all_analysis_histograms_to_pdf,
    export_histograms_to_pdf,
)
from .histogram import HistogramSet
from .simulation_summary import SimulationSummary
from .utils import format_energy, setup_root

__all__ = [
    "AnalysisConfig",
    "ParticleConfig",
    "HistogramConfig",
    "SurfaceConfig",
    "BoxSurfaceConfig",
    "Analysis",
    "Exporter",
    "export_histograms_to_pdf",
    "export_all_analysis_histograms_to_pdf",
    "setup_root",
    "format_energy",
    "SimulationSummary",
    "HistogramSet",
    "compare_histograms_overlay",
]