"""Local benchmark tools."""
import argparse
from .f28 import F28, prepare


def main():
    parser = argparse.ArgumentParser(prog="dcbo")
    commands = parser.add_subparsers(required=True, dest="command")
    download = commands.add_parser("prepare-f28")
    download.add_argument("--root", default="work/f28")
    args = parser.parse_args()
    if args.command == "prepare-f28":
        prepare(args.root)
        suite = F28(args.root)
        for name in suite.config:
            p = suite.problem(name)
            print(name, p.n, p.d)


if __name__ == "__main__":
    main()
