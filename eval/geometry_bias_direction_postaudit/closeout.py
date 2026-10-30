"""Verify and consolidate GBD1 reports without rewriting its sealed experiment."""
from pathlib import Path
import sys

ROOT0 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT0/'eval/geometry_bias_direction'))
from common import *


def main():
    set_mode('full')
    marker = OUT/'closeout/complete.json'
    if marker.exists():
        sealed(marker)
        return
    with stage('GBD1_final_closeout'):
        codecheck()
        main_result = read(OUT/'completion.json')
        require(main_result['passed'], 'Main experiment not complete')
        require(sha(ROOT/main_result['report']) == main_result['report_sha256'],
                'Sealed original report changed')
        for path in ['models/complete.json', 'predictions/complete.json',
                     'statistics/complete.json', 'verification/complete.json',
                     'reports/complete.json', 'postaudit/complete.json']:
            sealed(OUT/path)
        supplement = read(OUT/'postaudit/source-receipt.json')
        for key, digest in supplement['unchanged_main_seals'].items():
            require(sha(ROOT/key) == digest, 'Original sealed experiment changed')
        require(sha(OUT/'completion.json') == supplement['main_completion_sha256'],
                'Postaudit main completion linkage')
        chain = pd.read_parquet(OUT/'diagnostics/risk-chain.parquet')
        require(len(chain) == 360 and bool(chain.order_within_diagnostic_tolerance.all()),
                'All registered risk chains required')
        fits = pd.read_parquet(OUT/'fits/training-summary.parquet')
        require(len(fits) == 1020 and bool(fits.accepted.all()), 'Complete accepted new fits')
        files = [OUT/'completion.json', OUT/'verification/complete.json',
                 OUT/'reports/complete.json', OUT/'postaudit/complete.json',
                 OUT/'engineering/GPU-latest.json',
                 DOC/'results-interpretation.md', Path(__file__)]
        seal(marker, files, roles=60, arms=32, new_classifier_fits=1020,
             reused_P_FULL=60, endpoints=1920, prediction_rows=46080,
             risk_chain_checks=360, risk_chain_passed=360,
             main_activity_seconds=main_result['activity_seconds'],
             activity_seconds_before_closeout_end=activity(),
             H_pre_reads=0, target_U_training_numeric_reads=0,
             new_generator_calls=0, new_training_during_closeout=False,
             original_results_unchanged=True,
             report=rel(DOC/'complete-report.md'),
             interpretation=rel(DOC/'results-interpretation.md'),
             mechanisms=rel(DOC/'mechanism-diagnostics.md'),
             monitoring_tail_outside_activity_stage=True)
    progress('complete_with_diagnostics', passed=True,
             primary_completion_unchanged=True, new_classifier_fits=1020,
             logical_endpoints=1920, prediction_rows=46080,
             report=rel(DOC/'complete-report.md'),
             interpretation=rel(DOC/'results-interpretation.md'))


if __name__ == '__main__':
    main()
