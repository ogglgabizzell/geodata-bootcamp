import logging
from pathlib import Path

from data_processing.loader import fetch_dataset
from data_processing.processor import preprocess_raw_dataset
from data_processing.utils.utils import PROJECT_ROOT, load_config, open_downloaded_dataset, processed_path, save_data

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

    out_path = processed_path(dataset_cfg, target_out_dir)
    if out_path.exists():
        logger.info(f"Using cached {out_path}")
        return out_path

    out_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info(f"Running pipeline for '{dataset_name}'")
    raw_data_path = fetch_dataset(dataset_name)
    with open_downloaded_dataset(raw_data_path) as ds:
        ds_subsetted = preprocess_raw_dataset(dataset=ds, params=dataset_cfg)
        save_data(ds_subsetted, out_path)

    return out_path
