from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import ConversionOptions, convert_video


def parse_args(argv: list[str] | None = None) -> tuple[argparse.Namespace, list[str]]:
    parser = argparse.ArgumentParser(
        description="Extract representative frames from a video and generate a PPTX.",
    )
    parser.add_argument("input_file", help="Input video file")
    parser.add_argument(
        "--output",
        required=True,
        help="Directory where extracted frames and PPTX will be written",
    )
    parser.add_argument(
        "--format",
        default="png",
        choices=["png", "jpg", "jpeg", "pdf"],
        help="Compatibility mode used by the original macOS app. png/jpg/jpeg produce a PPTX. pdf produces a PDF.",
    )
    parser.add_argument(
        "--similarity",
        type=float,
        default=0.6,
        help="Threshold in [0, 1]. Lower values save fewer frames.",
    )
    parser.add_argument(
        "--pdfname",
        default=None,
        help="Optional output filename stem used for the generated document",
    )
    parser.add_argument(
        "--add-timestamp",
        action="store_true",
        help="Append a timestamp suffix to the generated PPTX filename",
    )
    return parser.parse_known_args(argv)

def main(argv: list[str] | None = None) -> int:
    args, extras = parse_args(argv)
    if extras:
        print(f"ignoring unsupported arguments: {' '.join(extras)}")

    input_path = Path(args.input_file).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()

    try:
        result = convert_video(
            ConversionOptions(
                input_path=input_path,
                output_dir=output_dir,
                mode=args.format,
                similarity=args.similarity,
                document_name=args.pdfname,
                add_timestamp=args.add_timestamp,
            ),
            progress=lambda _stage, message, _current, _total: print(message),
            log=print,
        )
        print(f"output file: {result.output_file}")
        print(f"completed with {len(result.frame_paths)} extracted frames")
        return 0
    except Exception as exc:
        print(f"conversion failed: {exc}", file=sys.stderr)
        return 1
