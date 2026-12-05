"""Build C and C++ target libraries from an installed SDK into a fresh directory."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from compiler.s760_runtime_build import build_runtime
from compiler.s760_cxx_runtime_build import build_cxx_runtime


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    build_runtime(output/'c')
    build_cxx_runtime(output/'cxx', output/'c')
    print('Built identified C and C++ libraries:', output)


if __name__ == '__main__':
    main()
