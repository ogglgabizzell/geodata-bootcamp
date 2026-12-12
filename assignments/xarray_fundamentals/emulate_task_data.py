import logging
from pathlib import Path

import xarray as xr
from matplotlib import pyplot as plt

from assignments.utils.exceptions import CorruptDataError
from assignments.utils.utils import PROJECT_ROOT, download_dataset, load_config, save_data

plt.rcParams["figure.figsize"] = (12, 6)
logger = logging.getLogger("INFO")


def open_downloaded_ceres(filepath: str):
    """ "TODO"""

    try:
        ds = xr.open_dataset(filepath)
        # apparently the above is lazy so need to read a fraction to assure no data corruption
        first_var = next(iter(ds.data_vars))
        ds[first_var].isel({d: 0 for d in ds[first_var].dims}).load()
        return ds
    except (OSError, ValueError, RuntimeError) as e:
        raise CorruptDataError(f"Cannot read {filepath}") from e


def get_ceres_data() -> xr.Dataset:
    """Download a configured dataset granule and open it with xarray.

    Args:
        dataset_name: Key under ``datasets`` in ``config.yaml``.
        version: Fallback dataset version string if omitted in config.

    Returns:
        xr.Dataset: Opened xarray dataset from the downloaded NetCDF file.
    """
    dataset_name = "ceres"
    config = load_config()
    datasets = config.get("datasets", {})
    if dataset_name not in datasets:
        raise KeyError(f"Dataset '{dataset_name}' not found in config.")

    entry = datasets[dataset_name]
    short_name = entry["short_name"]
    cfg_version = entry["version"]
    start_date = entry["start_date"]
    end_date = entry["end_date"]
    temporal = (start_date, end_date)

    raw_dir = config.get("data_paths", {}).get("raw", "/data/raw")
    Path(PROJECT_ROOT / raw_dir).mkdir(parents=True, exist_ok=True)

    downloaded_filepath = download_dataset(
        short_name=short_name,
        version=cfg_version,
        temporal=temporal,
        output_dir=raw_dir,
    )
    if not downloaded_filepath:
        raise RuntimeError("Granule download returned no files.")

    logger.info("Opening downloaded dataset")
    ds_ceres = open_downloaded_ceres(downloaded_filepath)
    logger.info("Subsetting by specified in config time range")
    task_subset = ds_ceres.sel(time=slice(start_date, end_date))
    if task_subset.sizes["time"] == 0:
        raise ValueError(f"No measurements found between {entry['start_date']} and {entry['end_date']}")

    processed_dir = config.get("data_paths", {}).get("raw", "/data/processed")
    filename = f"{short_name}_{cfg_version}_{start_date}_{end_date}.nc"
    processed_path = PROJECT_ROOT / processed_dir / filename
    save_data(task_subset, processed_path)
    logger.info(f"Data saved successfully at {processed_path}")
    return task_subset


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    get_ceres_data("ceres")
