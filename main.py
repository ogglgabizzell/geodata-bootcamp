import argparse
import logging
from pathlib import Path

from dotenv import load_dotenv

from data_processing.pipeline import run_pipeline

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    load_dotenv()

    parser = argparse.ArgumentParser(description="Fetch and preprocess a configured dataset.")
    parser.add_argument("dataset_name", help="Dataset key under 'datasets' in the config file")
    parser.add_argument("--out-dir", type=Path, default=None, help="Override the output directory")
    args = parser.parse_args(argv)

    out_path = run_pipeline(args.dataset_name, out_dir=args.out_dir)
    logger.info(f"Processed dataset available at {out_path}")


if __name__ == "__main__":
    main()
