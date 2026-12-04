"""``python -m shapelib [OUTPUT] [--format FMT] [--show]`` -- render the sample."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .sample import FILE_DEVICES, shape_sample, show_sample

FORMATS = ["ps", *FILE_DEVICES]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="shapelib", description=__doc__)
    parser.add_argument(
        "output",
        nargs="?",
        help="output file; the format is taken from its extension (default: stdout)",
    )
    parser.add_argument(
        "-f", "--format", choices=FORMATS, help="output format (default: from OUTPUT, else ps)"
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="render SVG, PNG and PDF and open them in a web browser",
    )
    args = parser.parse_args(argv)

    if args.show:
        if args.output or args.format:
            parser.error("--show cannot be combined with OUTPUT or --format")
        print(show_sample())
        return

    fmt = args.format
    if fmt is None:
        ext = Path(args.output).suffix.lower().lstrip(".") if args.output else ""
        fmt = ext if ext in FORMATS else "ps"

    if fmt == "ps":
        if args.output:
            with open(args.output, "w") as f:
                shape_sample(f)
        else:
            shape_sample()
    else:
        out = args.output if args.output else sys.stdout.buffer
        shape_sample(device=FILE_DEVICES[fmt](out))


if __name__ == "__main__":
    main()
