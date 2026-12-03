"""``python -m shapelib [OUTPUT.ps]`` -- write the sample PostScript."""

from __future__ import annotations

import argparse

from .sample import shape_sample


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="shapelib", description=__doc__)
    parser.add_argument("output", nargs="?", help="PostScript file (default: stdout)")
    args = parser.parse_args(argv)
    if args.output:
        with open(args.output, "w") as f:
            shape_sample(f)
    else:
        shape_sample()


if __name__ == "__main__":
    main()
