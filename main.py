"""Command-line entry point for ArgueBot."""
import argparse
import json
import logging
import sys

from orchestration.ddoe.graph import run_ddoe


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analyze an argument with the ArgueBot debate pipeline."
    )
    parser.add_argument(
        "argument",
        nargs="?",
        help="Argument text to analyze. If omitted, text is read from stdin.",
    )
    args = parser.parse_args()
    raw_text = args.argument if args.argument is not None else sys.stdin.read()

    if not raw_text.strip():
        parser.error("Please provide argument text either as an argument or through stdin.")

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
        stream=sys.stderr,
    )
    logging.info("ArgueBot analysis started.")

    try:
        result = run_ddoe(raw_text)
    except Exception as exc:
        logging.exception("ArgueBot analysis failed.")
        print(json.dumps({
            "status": "failed",
            "error": f"{type(exc).__name__}: {exc}",
        }, indent=2))
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    status = result.get("final_output", {}).get("status")
    logging.info("ArgueBot analysis finished with status: %s", status)
    return 0 if status == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
