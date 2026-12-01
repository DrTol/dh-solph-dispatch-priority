import argparse
import json
from pathlib import Path
from .benchmark import run_case
from .compare import compare_series


def main():
    parser=argparse.ArgumentParser(description='Fixed-capacity solph dispatch-priority experiment')
    parser.add_argument('--config',default='config/benchmark.json')
    parser.add_argument('--case',choices=['calculated','mixed','both'],default='both')
    parser.add_argument('--output',default='outputs')
    parser.add_argument('--compare',action='store_true',help='Compare against local reference files')
    args=parser.parse_args()
    config=Path(args.config).resolve()
    root=config.parent.parent
    output=Path(args.output).resolve()
    for case in (['calculated','mixed'] if args.case=='both' else [args.case]):
        result=run_case(config,case,output)
        print(json.dumps({k:v for k,v in result.items() if k!='model_notes'},indent=2))
        if args.compare:
            print('Reference comparison',case,json.dumps(compare_series(root,case,output),indent=2))

if __name__ == '__main__':
    main()
