from contextlib import closing
from synthetic_regulations import database,benchmark

def evaluate():
    with closing(database()) as db: report=benchmark(db)
    return {k:report[k] for k in ('cases','passed','top1_cases','top1_correct','withdrawal_cases')}
def quality_gate(result):
    if result['cases'] != result['passed'] or result['top1_cases'] != result['top1_correct']:
        raise RuntimeError('Temporal or retrieval quality gate failed')
    return result

if __name__=='__main__':
    import json
    print(json.dumps(quality_gate(evaluate()),indent=2))
