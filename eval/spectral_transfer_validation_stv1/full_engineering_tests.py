"""Isolated synthetic full-chain validation; never reads production packages."""
from common import *
import common

class SyntheticClock:
    def guard(self):return None
    def admission(self,seconds=0.):return None
    def activity(self):return 0.

def main():
    common._CLOCK=SyntheticClock();configure()
    import tests_full_evaluate,tests_full_statistics,tests_full_report
    result=dict(passed=True,synthetic_only=True,
        evaluate=tests_full_evaluate.run(),statistics=tests_full_statistics.run(cuda=True),report=tests_full_report.run(),
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,production_query_reads=0)
    require(all(result[k]['passed'] for k in ['evaluate','statistics','report']),'STV1 full synthetic integration')
    print(json.dumps(canonical(result),ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
