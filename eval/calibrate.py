"""python -m eval.calibrate [--file PATH]: Cohen's kappa between your labels and Jev's, from the filled-in calibration sheet."""
import argparse
from pathlib import Path

from eval import calibration
from eval.config import ROOT, load_eval_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m eval.calibrate", description=__doc__.splitlines()[0])
    parser.add_argument("--file", help="the calibration CSV (default: calibration.file in config/eval.yaml)")
    options = parser.parse_args(argv)
    path = Path(options.file) if options.file else ROOT / load_eval_config().calibration.file
    report = calibration.kappa_report(path)
    if report is None:
        print(f"No labelled rows in {path.name}. Fill the human_label column (use the same words as jev_label) and run this again.")
        return 1
    print(calibration.kappa_line(path))
    if report["unlabelled"]:
        print(f"{report['unlabelled']} row(s) are still unlabelled and were left out.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
