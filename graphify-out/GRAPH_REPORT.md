# Graph Report - BDX-FLUKA-Analysis  (2026-12-17)

## Corpus Check
All 46 files are represented in this snapshot of commit `9c54030`. The corpus covers 25 Python files, the README, seven YAML examples and 13 figures. Local review notes and simulation data are excluded.

## Summary
- 421 nodes · 1042 edges · 13 communities (12 shown, 1 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 118 edges (avg confidence: 0.92)
- Graphify recorded zero external API tokens. Token counts for semantic extraction by local session agents were unavailable.
- The interactive HTML viewer loads vis-network from unpkg.com and requires network access.

## Community Hubs (Navigation)
- CLI and batch processing
- Comparison plots and smoothing
- Analysis configuration and filters
- Output naming and discovery
- Density-preserving rebinning
- Histogram booking and examples
- Comparison regression tests
- Configuration and CLI tests
- EOT and run timing
- Box faces and spatial maps
- Spectrum and map normalization
- Yield and uncertainty tests
- ROOT warning control

## God Nodes (most connected - your core abstractions)
1. `BDX Analysis System guide` - 43 edges
2. `Exporter` - 35 edges
3. `ComparisonConfig` - 33 edges
4. `Analysis` - 26 edges
5. `process_single_config()` - 22 edges
6. `compare_histograms_overlay()` - 22 edges
7. `AnalysisConfig` - 21 edges
8. `HistogramConfig` - 20 edges
9. `OutputConfig` - 18 edges
10. `SimulationSummary` - 18 edges

## Surprising Connections (you probably didn't know these)
- `Uniform event weight of 1.0` --conceptually_related_to--> `ParticleConfig`  [INFERRED]
  docs/figures/08_statistical_weights.png → src/config.py
- `process_single_config()` --implements--> `Configuration prerequisites`  [INFERRED]
  src/analysis.py → README.md
- `_get_default_colors()` --implements--> `Accessible ROOT palettes`  [INFERRED]
  src/comparison.py → README.md
- `_smooth_hist_logspace()` --implements--> `Log-content Gaussian smoothing`  [INFERRED]
  src/comparison.py → README.md
- `Five-bin grouping for photons and electron–positron spectra` --conceptually_related_to--> `_rebin_density()`  [INFERRED]
  docs/figures/11_rebin5.png → src/comparison.py

## Graph integrity

A separate check of directed local Python imports in all 25 source and test files found no import cycles. Graphify inferred cycles from shared dependencies in the undirected graph. For external modules the source location identifies an import site.

The sole self-loop represents the recursive call in `process_single_config()` that resolves prerequisites. All edges have valid endpoints. For pairs with multiple relationships, the JSON field `additional_evidence` preserves the other relationships and their source locations.

## Hyperedges (group relationships)
- **Rebin selected input spectra before smoothing comparison curves** — readme_comparison, readme_rebin, readme_smooth, readme_variants [EXTRACTED 1.00]
- **From ROOT events to normalized spectra and spatial maps** — readme_events, readme_derived, readme_weights, readme_surface, readme_binning, readme_eot, readme_exports [EXTRACTED 1.00]

## Communities (13 total, 1 thin omitted)

### Community 0 - "CLI and batch processing"
Cohesion: 0.08
Nodes (47): argparse, array, csv, Namespace, os, pathlib, pint, ROOT Events tree (+39 more)

### Community 1 - "Comparison plots and smoothing"
Cohesion: 0.06
Nodes (43): contextlib, copy, BDX room entry, Neutron spectra at three locations, Production without radiator, Vault exit, Electrons and positrons (IDs 3 and 4), Particle spectra by FLUKA ID (+35 more)

### Community 2 - "Analysis configuration and filters"
Cohesion: 0.07
Nodes (33): ctypes, datetime, glob, math, numpy, YAML and JSON analysis configuration, Configuration prerequisites, AnalysisConfig (+25 more)

### Community 3 - "Output naming and discovery"
Cohesion: 0.08
Nodes (32): FLUKA particle codes, HistogramConfig, OutputConfig, ParticleConfig, Path, Match files produced by this template, including optional timestamps., Identify a configured range using the same template as the writer., export_all_analysis_histograms_to_pdf() (+24 more)

### Community 4 - "Density-preserving rebinning"
Cohesion: 0.10
Nodes (38): Five-bin grouping for photons and electron–positron spectra, Neutron spectrum at original resolution, Selective rebinning by five, Neutron spectrum at original resolution, Selective rebinning by ten, Ten-bin grouping for photons and electron–positron spectra, hashlib, Group density bins with ROOT, preserving width-weighted yields and errors. (+30 more)

### Community 5 - "Histogram booking and examples"
Cohesion: 0.11
Nodes (33): Weighted neutron spectra and detector map, Standalone neutron spectrum comparison, Input, reversed and custom legend order, Integer and named ROOT colors, Accessible kP6, kP8 and kP10 colors, Selective Gaussian overlay for configuration B, Rebin factors 1, 5 and 10 before smoothing, dataclasses (+25 more)

### Community 6 - "Comparison regression tests"
Cohesion: 0.12
Nodes (25): re, compare_histograms_overlay(), Render independent rebin variants, retaining scalar configuration filenames., Compare at least two available spectra; release ROOT resources on every path., parametrize, _run(), _run_three(), test_cropped_smoothed_curve_sets_visible_maximum_and_legend() (+17 more)

### Community 7 - "Configuration and CLI tests"
Cohesion: 0.12
Nodes (25): json, pytest, subprocess, load_config(), parametrize, The current comparison schema is explicit; legacy YAML is rejected., test_comparison_rows_preserve_pairs_colors_and_order(), test_empty_optional_sections_keep_defaults() (+17 more)

### Community 8 - "EOT and run timing"
Cohesion: 0.13
Nodes (20): Cached simulation summary, Primary event normalization (EOT), ROOT RunSummary tree, Atomic ROOT file replacement, Path, Replace the destination only after ROOT closes the completed file., _root_output(), Read a usable EOT from a previously saved summary. (+12 more)

### Community 9 - "Box faces and spatial maps"
Cohesion: 0.12
Nodes (15): Any, Six box face yield maps, Front and back faces in Vx and Vy, Right and left faces in Vz and Vy, Top and bottom faces in Vz and Vx, Relative error in percent, Six detector box faces, Synthetic histogram statistics by detector and box face (+7 more)

### Community 10 - "Spectrum and map normalization"
Cohesion: 0.18
Nodes (9): Yield per GeV per EOT on logarithmic axes, Differential kinetic energy spectrum, XY yield map with a square footprint, Per-pixel yield per EOT within ±10 cm in x and y, Detector surface in XY, Surface coordinate projections, Side surface in YZ, Get the ROOT variable names for the configured axes (+1 more)

### Community 11 - "Yield and uncertainty tests"
Cohesion: 0.25
Nodes (10): openpyxl, export_rows(), parametrize, Regression tests for counts/EOT maps and differential energy spectra., Catch area scaling and loss of TH2 priority in either key order., Catch removal of width weighting or inclusion of flow bins for TH1., test_detector_names_do_not_change_spectrum_type_or_map_priority(), test_differential_spectrum_export_integrates_variable_energy_bins() (+2 more)

## Knowledge Gaps
- **23 isolated node(s):** `FlukaROOTOutput`, `Yield per GeV per EOT on logarithmic axes`, `Per-pixel yield per EOT within ±10 cm in x and y`, `Production without radiator`, `Vault exit` (+18 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 123 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `BDX Analysis System guide` connect `Histogram booking and examples` to `CLI and batch processing`, `Comparison plots and smoothing`, `Analysis configuration and filters`, `Output naming and discovery`, `EOT and run timing`, `Box faces and spatial maps`?**
  _High betweenness centrality (0.135) - this node is a cross-community bridge._
- **Why does `Exporter` connect `Output naming and discovery` to `CLI and batch processing`, `Analysis configuration and filters`, `Comparison regression tests`, `Configuration and CLI tests`, `Box faces and spatial maps`, `Yield and uncertainty tests`?**
  _High betweenness centrality (0.110) - this node is a cross-community bridge._
- **Why does `ComparisonConfig` connect `Density-preserving rebinning` to `Comparison plots and smoothing`, `Analysis configuration and filters`, `Histogram booking and examples`, `Comparison regression tests`, `Configuration and CLI tests`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `Exporter` (e.g. with `HistogramConfig` and `OutputConfig`) actually correct?**
  _`Exporter` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Are the 11 inferred relationships involving `ComparisonConfig` (e.g. with `Neutron spectra at three locations` and `test_invalid_rebin_factor_rejected()`) actually correct?**
  _`ComparisonConfig` has 11 INFERRED edges - model-reasoned connections that need verification._
- **Are the 6 inferred relationships involving `Analysis` (e.g. with `AnalysisConfig` and `HistogramSet`) actually correct?**
  _`Analysis` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Are the 3 inferred relationships involving `process_single_config()` (e.g. with `Current-run PDF and statistics export` and `Configuration prerequisites`) actually correct?**
  _`process_single_config()` has 3 INFERRED edges - model-reasoned connections that need verification._
