import logging
from pathlib import Path

from data_processing.loader import fetch_dataset
from data_processing.processor import preprocess_raw_dataset
from data_processing.utils.utils import PROJECT_ROOT, load_config, open_downloaded_dataset, save_data

logger = logging.getLogger(__name__)


def run_pipeline(dataset_name: str, out_dir: Path | None = None) -> Path:
    """Orchestrate loading and preprocessing for a given dataset.

    Args:
        dataset_name: Name of the dataset entry in the configuration.
        out_dir: Optional output directory for processed data.

    Returns:
        Path: Path to the saved processed dataset.
    """
    config = load_config()
    datasets = config.get("datasets", {})
    if dataset_name not in datasets:
        raise KeyError(f"Dataset '{dataset_name}' not found in config.")

    dataset_cfg = datasets[dataset_name]

    if out_dir is None:
        subsetted_dir = config.get("data_paths", {}).get("subsetted", "data/subsetted")
        target_out_dir = Path(subsetted_dir) if Path(subsetted_dir).is_absolute() else PROJECT_ROOT / subsetted_dir
    else:
        target_out_dir = Path(out_dir)

    logger.info(f"Running pipeline for '{dataset_name}'")
    raw_data = fetch_dataset(dataset_name)
    result_path = preprocess_raw_dataset(dataset_path=raw_data, params=dataset_cfg, out_dir=target_out_dir)

    with open_downloaded_dataset(result_path) as processed_ds:
        save_data(processed_ds, result_path)

    return result_path
