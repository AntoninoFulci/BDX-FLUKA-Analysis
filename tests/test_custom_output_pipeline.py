"""Custom OutputConfig names reach both PDF and statistics exports through the CLI."""
import argparse
import csv
import json
import sys
from array import array

import openpyxl
import pytest
import ROOT

from src.analysis import process_single_config

ROOT.gROOT.SetBatch(True)


def write_input(directory):
    directory.mkdir()
    with ROOT.TFile(str(directory / 'simulation.root'), 'RECREATE'):
        for name, values in [
            ('Events', {'ParticleID': 8., 'SurfaceID': 7., 'P': 0.5, 'Weight1': 2.,
                        'Vx': 1., 'Vy': 1., 'Vz': 1.}),
            ('RunSummary', {'TotEvents': 10., 'AvgTime': 0.1, 'StartTime': 1000., 'TotTime': 2.}),
        ]:
            tree = ROOT.TTree(name, name)
            buffers = {key: array('d', [value]) for key, value in values.items()}
            for key, buffer in buffers.items():
                tree.Branch(key, buffer, f'{key}/D')
            tree.Fill()
            tree.Write()


@pytest.mark.parametrize('output_options', [
    {},
    {'base_name': 'custom'},
    {'format_template': 'single_spectrum.root'},
    {'base_name': 'custom[v1]', 'include_timestamp': True,
     'format_template': 'spectra/{base_name}-{particle_name}-{n_bins:04d}bins-{min_energy}-{max_energy}.root'},
])
def test_custom_output_reaches_pdf_excel_and_macro(tmp_path, output_options):
    write_input(tmp_path / 'input')
    output = tmp_path / 'output'
    output.mkdir()
    # A previous run's file matches the active template but must never be opened.
    stale = output / 'analysis_neutrons_9bins_100.0MeV_1.0GeV.root'
    stale.write_bytes(b'old run')
    config_path = tmp_path / 'config.json'
    config_path.write_text(json.dumps({
        'input_directory': str(tmp_path / 'input'),
        'particle': {'particle_id': 8, 'name': 'neutrons'},
        'histograms': [{'n_bins': 4, 'min_energy': 0.1, 'max_energy': 1., 'also_log_bins': True}],
        'surfaces': [{'id': 7, 'xl': 0, 'xh': 2, 'yl': 0, 'yh': 2, 'bin_width': 1}],
        'output': {'directory': str(output), **output_options},
    }))
    args = argparse.Namespace(input_dir=None, output_dir=None, save_pdf=True, save_hstat=True, save_macro=True)
    assert process_single_config(str(config_path), args)
    assert stale.read_bytes() == b'old run'
    assert len(list(output.rglob('*.root'))) == 3
    assert len(list((output / 'plots').glob('00_4bins_100.0MeV_1.0GeV_*.pdf'))) == 3
    assert len(list((output / 'plots').glob('*.C'))) == 3
    workbook = openpyxl.load_workbook(output / 'histogram_statistics.xlsx', data_only=True)
    assert workbook.sheetnames == ['Notes', '00']
    assert workbook['00']['E2'].number_format == '0.00E+00'
    assert workbook['00']['G2'].number_format == '0.00"%"'
    rows = list(workbook['00'].values)
    result = dict(zip(rows[0], rows[1]))
    assert result['integral'] == pytest.approx(0.2)
    assert result['error'] == pytest.approx(0.2)
    assert result['energy_range'] == '100.0MeV - 1.0GeV'
    workbook.close()


def test_standalone_comparison_leaves_analysis_exports_untouched(tmp_path):
    spectra = tmp_path / 'analysis_mu_plus_4bins_0.0eV_1.0GeV.root'
    with ROOT.TFile(str(spectra), 'RECREATE'):
        for detector in ('a', 'b'):
            hist = ROOT.TH1D(f'mu_plus_h1_{detector}_lin', '', 4, 0., 1.)
            hist.Fill(0.5)
            hist.Write()
    workbook = tmp_path / 'histogram_statistics.xlsx'
    workbook.write_bytes(b'previous analysis')
    config_path = tmp_path / 'comparison.json'
    config_path.write_text(json.dumps({
        'output': {'directory': str(tmp_path)},
        'comparisons': [{'output': 'overlay', 'hists': [
            [str(spectra), 'mu_plus_h1_a_lin', 'A', 2, 0],
            [str(spectra), 'mu_plus_h1_b_lin', 'B', 3, 1],
        ]}],
    }))
    args = argparse.Namespace(input_dir=None, output_dir=None, save_pdf=True, save_hstat=True, save_macro=False)
    assert process_single_config(str(config_path), args)
    assert (tmp_path / 'overlay.pdf').is_file()
    assert workbook.read_bytes() == b'previous analysis'
    assert not (tmp_path / 'plots').exists()


def test_statistics_fallback_reports_only_csv(tmp_path, monkeypatch, capsys):
    write_input(tmp_path / 'input')
    config_path = tmp_path / 'config.json'
    config_path.write_text(json.dumps({
        'input_directory': str(tmp_path / 'input'),
        'particle': {'particle_id': 8},
        'histograms': [{'n_bins': 4, 'min_energy': 0.1, 'max_energy': 1.}],
        'surfaces': [{'id': 7, 'spatial_analysis': False}],
        'output': {'directory': str(tmp_path)},
    }))
    monkeypatch.setitem(sys.modules, 'pandas', None)
    args = argparse.Namespace(input_dir=None, output_dir=None, save_pdf=False, save_hstat=True)
    assert process_single_config(str(config_path), args)
    output = capsys.readouterr().out
    assert 'CSV written' in output
    assert 'saved as Excel' not in output
    with (tmp_path / 'histogram_statistics.csv').open() as csv_file:
        row, = csv.DictReader(csv_file)
    assert float(row['integral']) == pytest.approx(0.2)
