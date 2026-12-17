"""
PDF Export Module for BDX Analysis

This module provides classes and functions for exporting ROOT histograms to PDF files
with organized naming schemes and directory structures.
"""

import csv
import ctypes
import re
from pathlib import Path
from typing import List, Mapping, Optional, Tuple

import ROOT

from .config import HistogramConfig, OutputConfig
from .simulation_summary import SimulationSummary
from .term_logging import info, step, success, table_box, warn
from .utils import format_energy, setup_root


def _histogram_yield(histogram) -> Tuple[float, float, float]:
    """Integrate regular bins using the normalization applied by Analysis."""
    error = ctypes.c_double(0)
    if histogram.InheritsFrom("TH2"):
        integral = histogram.IntegralAndError(
            1, histogram.GetNbinsX(), 1, histogram.GetNbinsY(), error, ""
        )
    else:
        integral = histogram.IntegralAndError(1, histogram.GetNbinsX(), error, "width")
    return integral, error.value, error.value / abs(integral) * 100 if integral else 0.0


class Exporter:
    """
    Class to handle export of ROOT histograms with organized file structure.
    """

    def __init__(self, style_env: Optional[Tuple] = None, verbose: bool = True, save_macro: bool = False,
                 output_config: Optional[OutputConfig] = None, *,
                 analysis_files: Optional[Mapping[Path, HistogramConfig]] = None):
        """
        Initialize the exporter.

        Args:
            style_env: Style environment tuple (set_style, style_h1, style_h2, quiet) or None
            verbose: Print integral information for 1D 'lin' histograms
            save_macro: Also save each canvas as a ROOT macro (.C)
            analysis_files: Exact files and binning from one analysis run. Omit for directory discovery.
        """
        self.verbose = verbose
        self.style_env = style_env
        self.save_macro = save_macro
        self.output_config = output_config or OutputConfig()
        self.analysis_files = analysis_files

        # Setup style environment if not provided
        if self.style_env is None:
            set_style, stileh1, stileh2, quiet = setup_root()
            self.style_env = (set_style, stileh1, stileh2, quiet)

    def export_single_file(self, root_file_path: str, output_dir: str = "./Analysis") -> None:
        """
        Export all histograms from a single ROOT file to PDF files.

        Args:
            root_file_path: Path to the ROOT file
            output_dir: Output directory for PDF files
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Reuse unified exporting implementation
        self._export_histograms_from_file(Path(root_file_path), output_dir=output_dir, name_prefix="", indent_print="")

    def export_all_analysis_files(self, output_dir: str, particle_name: Optional[str] = None,
                                 energy_ranges: Optional[List[Tuple[float, float]]] = None) -> None:
        """
        Export all histograms from multiple analysis ROOT files to organized PDF files.

        Args:
            output_dir: Output directory containing the ROOT files
            particle_name: Particle name to filter ROOT files (optional)
            energy_ranges: List of (min_energy, max_energy) tuples in GeV for proper ordering
        """
        output_dir = Path(output_dir)

        # Create plots subdirectory
        plots_dir = output_dir / "plots"
        plots_dir.mkdir(parents=True, exist_ok=True)

        # Find and sort all analysis ROOT files (exclude simulation_summary.root)
        root_files = self._get_sorted_analysis_files(output_dir, particle_name, energy_ranges)
        if not root_files:
            warn(f"No analysis ROOT files found in {output_dir}")
            return

        info(f"Found {len(root_files)} analysis ROOT files")
        info(f"Exporting histograms to PDF in {plots_dir}")

        # Process each ROOT file
        for i, root_file_path in enumerate(root_files):
            step(f"Processing file {i+1}/{len(root_files)}: {root_file_path.name}")

            if self.analysis_files is not None:
                hist = self.analysis_files[root_file_path]
                binning_energy_info = (
                    f"{hist.n_bins}bins_{format_energy(hist.min_energy)}_{format_energy(hist.max_energy)}"
                )
            else:
                binning_energy_info = self._extract_binning_energy_from_filename(root_file_path.stem)
                if binning_energy_info == "unknown":
                    binning_energy_info = root_file_path.stem

            # Create prefix for ordering (00, 01, 02, etc.) + binning/energy info
            prefix = f"{i:02d}_{binning_energy_info}_"

            # Process the ROOT file
            self._export_histograms_from_file(root_file_path, output_dir=str(plots_dir), name_prefix=prefix, indent_print="    ")

        success(f"Completed PDF export. All plots saved in: {plots_dir}")

    def export_histogram_statistics(self, output_dir: str,
                                    particle_name: Optional[str] = None,
                                    energy_ranges: Optional[List[Tuple[float, float]]] = None,
                                    excel_filename: str = "histogram_statistics.xlsx",
                                    surface_dims: Optional[Tuple[float, float, float, float]] = None) -> None:
        """
        Export histogram statistics to an Excel file (CSV fallback if Excel engine not available).

        Spatial TH2 maps produced by Analysis contain counts/EOT per pixel and
        take precedence over differential TH1 spectra whose name ends in '_lin'.
        Sum TH2 contents without area weighting; integrate TH1 with energy-bin
        widths. Only internal bins contribute to yields and their errors.

        Columns: analyzed_file, detector, histogram_name, energy_range, integral, error, error_percent,
                 xl, xh, yl, yh, delta_x, delta_y

        Args:
            output_dir: Output directory containing the ROOT files
            particle_name: Particle name to filter ROOT files (optional)
            energy_ranges: List of (min_energy, max_energy) tuples in GeV for ordering and labeling
            excel_filename: Output Excel filename (created under output_dir)
        """

        base_dir = Path(output_dir)

        # Identify and sort ROOT files using the shared helper
        sorted_files = self._get_sorted_analysis_files(base_dir, particle_name, energy_ranges)

        if not sorted_files:
            warn(f"No analysis ROOT files found in {base_dir}")
            return

        energy_rows = {}
        # Try to read EOT from simulation summary file in the output directory
        eot_value = None
        try:
            summary_path = base_dir / "simulation_summary.root"
            if summary_path.exists():
                eot_value = SimulationSummary.read_eot_from_file(str(summary_path))
        except Exception:
            eot_value = None

        for file_path in sorted_files:
            # Derive energy range label using shared helper
            energy_label = self._derive_energy_label(file_path, energy_ranges)

            with ROOT.TFile(str(file_path), "READ") as root_file:
                if not root_file or root_file.IsZombie():
                    print(f"Warning: Could not open ROOT file: {file_path}")
                    continue

                detector_rows = {}
                keys = root_file.GetListOfKeys()
                for key in keys:
                    obj = key.ReadObj()
                    if not obj.InheritsFrom("TH1"):
                        continue

                    hist_name = obj.GetName()
                    is_2d = obj.InheritsFrom("TH2")
                    if not is_2d and not hist_name.endswith("_lin"):
                        continue

                    marker = "h2_" if is_2d else "h1_"
                    detector_name = hist_name.split(marker, 1)[-1]
                    integral, error, percent_error = _histogram_yield(obj)
                    if is_2d:
                        y_axis = obj.GetYaxis()
                        yl, yh = y_axis.GetXmin(), y_axis.GetXmax()
                    else:
                        detector_name = detector_name[:-len("_lin")]
                        yl = yh = None

                    x_axis = obj.GetXaxis()
                    xl, xh = x_axis.GetXmin(), x_axis.GetXmax()
                    row = {
                        "analyzed_file": file_path.name,
                        "detector": detector_name,
                        "histogram_name": hist_name,
                        "energy_range": energy_label,
                        "integral": float(integral),
                        "error": float(error),
                        "error_percent": float(percent_error),
                        "xl": float(xl),
                        "xh": float(xh),
                        "yl": float(yl) if yl is not None else None,
                        "yh": float(yh) if yh is not None else None,
                        "delta_x": float(xh - xl),
                        "delta_y": float(yh - yl) if yl is not None else None,
                    }
                    # Keep the first TH1 row, but let each TH2 replace its detector's row.
                    if is_2d or detector_name not in detector_rows:
                        detector_rows[detector_name] = row

                if detector_rows:
                    energy_rows.setdefault(energy_label, []).extend(detector_rows.values())

        if not energy_rows:
            print("No matching histograms found for statistics export.")
            return

        # Try Excel via pandas/openpyxl; otherwise fallback to CSV
        excel_path = base_dir / excel_filename
        columns = [
            "analyzed_file", "detector", "histogram_name", "energy_range",
            "integral", "error", "error_percent",
            "xl", "xh", "yl", "yh", "delta_x", "delta_y"
        ]
        try:
            import pandas as pd  # type: ignore
            # Format in memory before the writer closes, avoiding a second read/write.
            try:
                import openpyxl
            except ImportError:
                openpyxl = None
            engine = "openpyxl" if openpyxl else None
            with pd.ExcelWriter(excel_path, engine=engine) as writer:
                if eot_value is not None:
                    eot_note = f"scaled by 1/EOT where EOT={eot_value}"
                else:
                    eot_note = "scaled by 1/EOT"
                notes_text = (
                    "Integrals and absolute errors computed with IntegralAndError: "
                    'TH1 differential spectra use option="width" '
                    "(energy-bin widths); TH2 counts/EOT maps use "
                    'option="" (sum of pixel contents, no area weighting). '
                    "Internal bins 1..N_bins on each axis only; "
                    "underflow and overflow excluded. TH2 takes precedence over TH1 lin. "
                    f"Input histograms already {eot_note}; no additional EOT scaling is applied."
                )
                pd.DataFrame({"Notes": [notes_text]}).to_excel(writer, sheet_name="Notes", index=False, header=False)

                formats = {
                    "integral": "0.00E+00", "error": "0.00E+00", "error_percent": '0.00"%"',
                    **dict.fromkeys(("xl", "xh", "yl", "yh", "delta_x", "delta_y"), "0.00"),
                }
                for idx, group in enumerate(energy_rows.values()):
                    sheet_name = f"{idx:02d}"
                    df = pd.DataFrame(group, columns=columns)
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    if engine == "openpyxl":
                        sheet = writer.sheets[sheet_name]
                        for index, name in enumerate(columns, 1):
                            if name in formats:
                                for row in range(2, len(group) + 2):
                                    sheet.cell(row, index).number_format = formats[name]

            success(f"Histogram statistics saved to: {excel_path}")
        except Exception as exc:
            # Fallback to CSV
            csv_path = excel_path.with_suffix('.csv')
            with open(csv_path, mode='w', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=columns)
                writer.writeheader()
                for group in energy_rows.values():
                    writer.writerows(group)
            warn(f"Excel export unavailable ({exc}). CSV written to: {csv_path}")

    def _sort_files_by_energy_ranges(self, root_files: List[Path], energy_ranges: List[Tuple[float, float]]) -> List[Path]:
        """
        Sort ROOT files by energy ranges using configuration data.

        The full range (largest span) goes first as "00_",
        then sub-ranges in increasing order of minimum energy.

        Args:
            root_files: List of ROOT file paths
            energy_ranges: List of (min_energy, max_energy) tuples in GeV

        Returns:
            Sorted list of ROOT file paths
        """
        max_span = max(high - low for low, high in energy_ranges)
        def sort_key(path):
            bounds = self._energy_range(path, energy_ranges)
            if bounds is None:
                return (2, path)
            low, high = bounds
            return (0 if high - low == max_span else 1, low, high, path)

        return sorted(root_files, key=sort_key)

    def _energy_range(self, path, energy_ranges):
        if self.analysis_files is not None:
            hist = self.analysis_files[path]
            return hist.min_energy, hist.max_energy
        for bounds in energy_ranges or ():
            if self._file_matches_energy_range(path, *bounds):
                return bounds
        return None

    def _file_matches_energy_range(self, file_path: Path, min_energy: float, max_energy: float) -> bool:
        return self.output_config.matches_energy_range(file_path, min_energy, max_energy)

    def _extract_binning_energy_from_filename(self, file_stem: str) -> str:
        """
        Extract binning and energy range information from ROOT filename.

        Example: analysis_neutrons_1000bins_0.1eV_6.0GeV.root
        Returns: 1000bins_0.1eV_6.0GeV
        """
        # Use regex to extract the pattern: {N}bins_{min_energy}_{max_energy}
        pattern = r'(\d+bins_[\d.]+\w+_[\d.]+\w+)'
        match = re.search(pattern, file_stem)

        if match:
            return match.group(1)
        else:
            # Fallback: try to extract just the part after the particle name
            parts = file_stem.split('_')
            if len(parts) >= 4:
                # Expect format: analysis_particlename_binning_minE_maxE
                return '_'.join(parts[2:])  # Return binning_minE_maxE
            else:
                return "unknown"

    def _get_histogram_statistics_row(self, histogram, hist_name: str) -> List[str]:
        """Compute and format one histogram statistics row."""
        integral, error, percent_error = _histogram_yield(histogram)
        entries = histogram.GetEntries()

        hist_label_width = 42
        hist_label = (
            hist_name
            if len(hist_name) <= hist_label_width
            else f"...{hist_name[-(hist_label_width - 3):]}"
        )
        return [
            hist_label,
            f"{integral:.2E}",
            f"{error:.2E}",
            f"{percent_error:.2f}",
            f"{entries:.2f}",
        ]

    # -----------------------
    # Internal helper methods
    # -----------------------

    def _get_sorted_analysis_files(self, base_dir: Path, particle_name: Optional[str], energy_ranges: Optional[List[Tuple[float, float]]]) -> List[Path]:
        """
        List and sort analysis ROOT files under base_dir, optionally filtered by particle name.
        Excludes the cached simulation_summary.root file.
        Sorts by provided energy ranges if available, otherwise by filename.
        """
        if self.analysis_files is not None:
            root_files = list(self.analysis_files)
            energy_ranges = [(h.min_energy, h.max_energy) for h in self.analysis_files.values()]
        else:
            pattern = self.output_config.get_file_pattern(particle_name)
            root_files = [f for f in base_dir.glob(pattern) if f.is_file() and f.name != "simulation_summary.root"]

        if not root_files:
            return []

        if energy_ranges:
            return self._sort_files_by_energy_ranges(root_files, energy_ranges)
        return sorted(root_files, key=lambda f: f.name)

    def _derive_energy_label(self, file_path: Path, energy_ranges: Optional[List[Tuple[float, float]]]) -> str:
        """
        Derive a human-readable energy range label for a given analysis file using
        configured ranges when available, otherwise fall back to parsing the filename.
        """
        bounds = self._energy_range(file_path, energy_ranges)
        if bounds is not None:
            return f"{format_energy(bounds[0])} - {format_energy(bounds[1])}"
        if energy_ranges:
            return "unknown"

        info = self._extract_binning_energy_from_filename(file_path.stem)
        parts = info.split("_")
        if len(parts) >= 3:
            return f"{parts[-2]} - {parts[-1]}"
        return "unknown"

    def _export_histograms_from_file(self, root_file_path: Path, output_dir: str, name_prefix: str, indent_print: str) -> None:
        """
        Unified implementation to open a ROOT file, iterate histograms, render and save PDFs,
        and optionally print statistics for 1D 'lin' histograms.
        """
        destination_dir = Path(output_dir)
        destination_dir.mkdir(parents=True, exist_ok=True)

        with ROOT.TFile(str(root_file_path), "READ") as root_file:
            if not root_file or root_file.IsZombie():
                warning_indent = indent_print if indent_print else ""
                warn(f"{warning_indent}Could not open ROOT file: {root_file_path}")
                return

            keys = root_file.GetListOfKeys()
            set_style, style_h1, style_h2, quiet = self.style_env

            histogram_count = 0
            stats_rows: List[List[str]] = []
            for key in keys:
                obj = key.ReadObj()
                if not obj.InheritsFrom("TH1"):
                    continue

                is_2d = obj.InheritsFrom("TH2")
                hist_name = obj.GetName()
                pdf_filename = f"{name_prefix}{hist_name}.pdf"
                pdf_path = destination_dir / pdf_filename

                style = style_h2 if is_2d else style_h1
                with set_style(style):
                    canvas = ROOT.TCanvas(hist_name, hist_name, 700, 600)
                    try:
                        if is_2d:
                            canvas.SetLogz()
                            obj.Draw("colz")
                        else:
                            canvas.SetLogy()
                            if hist_name.endswith("_log"):
                                canvas.SetLogx()
                            obj.Draw("hist")
                        with quiet:
                            canvas.SaveAs(str(pdf_path))
                            if self.save_macro:
                                macro_path = pdf_path.with_suffix('.C')
                                canvas.SaveAs(str(macro_path))
                    finally:
                        canvas.Close()

                histogram_count += 1

                # Print integral for 1D 'lin' histograms
                if not is_2d and hist_name.endswith("_lin") and self.verbose:
                    stats_rows.append(self._get_histogram_statistics_row(obj, hist_name))

            if self.verbose and stats_rows:
                table_box(
                    title=f"Histogram Statistics - {root_file_path.name}",
                    headers=["Histogram", "I", "E", "E%", "N"],
                    rows=stats_rows,
                    color_code="94",
                )

            if indent_print:
                success(f"{indent_print}Exported {histogram_count} histograms from {root_file_path.name}")



# Convenience functions for backward compatibility and easy imports
def export_histograms_to_pdf(root_file_path: str,
                            output_dir: str = "./Analysis",
                            style_env: Optional[Tuple] = None,
                            verbose: bool = True) -> None:
    """
    Export all histograms from a single ROOT file to PDF files.

    Args:
        root_file_path: Path to the ROOT file
        output_dir: Output directory for PDF files
        style_env: Style environment tuple or None
        verbose: Print integral information for 1D 'lin' histograms
    """
    exporter = Exporter(style_env=style_env, verbose=verbose)
    exporter.export_single_file(root_file_path, output_dir)


def export_all_analysis_histograms_to_pdf(output_dir: str,
                                         particle_name: Optional[str] = None,
                                         style_env: Optional[Tuple] = None,
                                         verbose: bool = True,
                                         energy_ranges: Optional[List[Tuple[float, float]]] = None,
                                         save_macro: bool = False,
                                         output_config: Optional[OutputConfig] = None) -> None:
    """
    Export all histograms from multiple analysis ROOT files to organized PDF files.

    Args:
        output_dir: Output directory containing the ROOT files
        particle_name: Particle name to filter ROOT files (optional)
        style_env: Style environment tuple or None
        verbose: Print integral information for 1D 'lin' histograms
        energy_ranges: List of (min_energy, max_energy) tuples in GeV for proper ordering
    """
    exporter = Exporter(style_env=style_env, verbose=verbose, save_macro=save_macro, output_config=output_config)
    exporter.export_all_analysis_files(output_dir, particle_name, energy_ranges)


def export_histogram_statistics_to_excel(output_dir: str,
                                         particle_name: Optional[str] = None,
                                         style_env: Optional[Tuple] = None,
                                         verbose: bool = True,
                                         energy_ranges: Optional[List[Tuple[float, float]]] = None,
                                         excel_filename: str = "histogram_statistics.xlsx",
                                         surface_dims: Optional[Tuple[float, float, float, float]] = None,
                                         output_config: Optional[OutputConfig] = None) -> None:
    """
    Export histogram statistics to an Excel file (CSV fallback if Excel engine not available).

    Columns include analyzed_file, detector, histogram_name, energy_range, integral, error, error_percent,
    and axis bounds from the histogram. surface_dims is retained for compatibility.
    """
    exporter = Exporter(style_env=style_env, verbose=verbose, output_config=output_config)
    exporter.export_histogram_statistics(output_dir, particle_name, energy_ranges, excel_filename, surface_dims)
