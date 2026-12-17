"""Module entrypoint for `python -m cp_toolkit`."""

import sys

from .runner import main as run_main
from .submitter import main as submit_main


def _usage():
    return "Usage: python -m cp_toolkit <run|submit> [args...]"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(_usage())
        return 1
    cmd = argv[0]
    rest = argv[1:]
    if cmd == "run":
        return run_main(rest)
    if cmd == "submit":
        return submit_main(rest)
    print(_usage())
    return 1


if __name__ == "__main__":
    sys.exit(main())
