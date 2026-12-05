"""Strict full-repository acceptance, distinct from ordinary developer pytest."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
from compiler.s760_qualify_toolchain import load_contract,file_identity,junit_results


def check_report(report,required,exit_code):
    counts,cases=junit_results(Path(report))
    missing=sorted(set(required)-cases)
    reasons=[]
    if exit_code:reasons.append('pytest exit status '+str(exit_code))
    if not counts['passed'] or any(counts[k] for k in ('failed','skipped','xfailed')):
        reasons.append('required suite not entirely passed: '+str(counts))
    if missing:reasons.append('missing mandatory cases: '+str(missing))
    return dict(status='blocked' if reasons else 'passed',counts=counts,reasons=reasons)


def execute(work):
    work=Path(work).resolve()
    if not work.is_relative_to(ROOT/'temp/work'):
        raise ValueError('acceptance work must be a fresh directory beneath temp/work')
    work.mkdir(parents=True,exist_ok=False)
    _,gates,_,_=load_contract(ROOT)
    mandatory={n:g for n,g in gates.items() if g['contract_status']=='configured' and g['layer']!='hardware'}
    required=sorted({case for g in mandatory.values() for case in g['required_test_cases']})
    paths={name for g in mandatory.values() for name in g['identity_paths']}
    paths.update(['compiler/s760_acceptance.py','compiler/s760_acceptance_audit.py','tests/toolchain/test_acceptance_runner.py'])
    frozen=[file_identity(ROOT,name) for name in sorted(paths)]
    (work/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2)+'\n')
    args=['tests','-q','--tb=short','--basetemp='+str(work/'full'),
          '--junitxml='+str(work/'repository.xml'),'-o','cache_dir='+str(work/'cache')]
    (work/'command.json').write_text(json.dumps([sys.executable,'-m','compiler.s760_acceptance','--work',str(work)],indent=2)+'\n')
    (work/'matrix.json').write_text(json.dumps(dict(gates=list(mandatory),required_cases=required,pytest_arguments=args),indent=2)+'\n')
    import tests.mame_harness as harness
    harness.SCRATCH_DIR=str(work/'harness');harness.SNAP_DIR=str(work/'snaps/s760')
    Path(harness.SCRATCH_DIR).mkdir();Path(harness.SNAP_DIR).mkdir(parents=True)
    sys.modules['mame_harness']=harness
    import pytest
    code=pytest.main(args)
    (work/'exit.json').write_text(json.dumps(dict(exit_code=code))+'\n')
    result=check_report(work/'repository.xml',required,code)
    stale=[entry['path'] for entry in frozen if file_identity(ROOT,entry['path'])!=entry]
    if stale:result.update(status='blocked',reasons=result['reasons']+['inputs changed: '+str(stale)])
    (work/'acceptance.json').write_text(json.dumps(result,indent=2)+'\n')
    if result['status']!='passed':return 2
    from compiler.s760_acceptance_audit import audit
    audit(work)
    return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True)
    return execute(p.parse_args(argv).work)


if __name__=='__main__':raise SystemExit(main())
