import logging
from pathlib import Path

import earthaccess
from earthaccess.exceptions import EulaNotAccepted
from xarray import Dataset

from data_processing.utils.utils import (
    PROJECT_ROOT,
    ensure_logged_in,
    find_existing_data,
    load_config,
    process_dataset_arguments,
)

logger = logging.getLogger(__name__)


def fetch_from_earthdata(params: dict, output_dir: str) -> list[str]:
    """Search and download matching Earthdata granules to a local directory.

    Args:
        short_name: Dataset short name in NASA CMR.
        version: Dataset version string.
        temporal: Inclusive start and end date strings as (start, end).
        output_dir: Destination folder for downloaded files.
        # TODO update post refactoring

    Returns:
        list[str]: Paths to downloaded local files.
    """
    ensure_logged_in()

    kwargs = process_dataset_arguments(params)
    short_name = kwargs.get("short_name")
    version = kwargs.get("version", "latest")
    temporal = kwargs.get("temporal", "unbound")
    bbox = kwargs.get("bounding_box", "unbound")
    granule_idx = params.get("granule_idx", list())
    logger.info(
        f"Searching for available {short_name} {version} datasets in {temporal} time period in {bbox} coordinates"
    )

    results = earthaccess.search_data(**kwargs)
    if not results:
        raise ValueError(f"No granules found for {kwargs}")

    if granule_idx:
        results = [results[i] for i in granule_idx]

    filenames = [r.data_links()[0].split("/")[-1] for r in results]
    idx_to_download, existing_paths = find_existing_data(filenames, output_dir)

    if not idx_to_download:
        logger.info("All data present locally, nothing needs to be downloaded")
        return existing_paths

    logger.info(
        "Downloading data..."
    )  # TODO add progress bar here? show_progress=True doesnt work that well in terminal
    try:
        downloaded_paths = earthaccess.download([results[i] for i in idx_to_download], output_dir, show_progress=False)
    except EulaNotAccepted as e:
        raise PermissionError(
            f"Earthdata has not authorized your account for '{short_name}'. "
            "Log in at https://urs.earthdata.nasa.gov, approve the data provider's application "
            "(Applications > Authorized Apps) and accept any pending EULAs, then rerun."
        ) from e
    return downloaded_paths + existing_paths


def fetch_dataset(dataset_name) -> Dataset:
    """Download a configured dataset granule and open it with xarray.

    Args:
        dataset_name: Key under ``datasets`` in ``config.yaml``.

    Returns:
        xr.Dataset: Opened xarray dataset from the downloaded NetCDF file.
    """
    config = load_config()
    datasets = config.get("datasets", {})
    if dataset_name not in datasets:
        raise KeyError(f"Dataset '{dataset_name}' not found in config.")

    entry = datasets[dataset_name]

    raw_dir = config.get("data_paths", {}).get("raw", "/data/raw")
    Path(PROJECT_ROOT / raw_dir).mkdir(parents=True, exist_ok=True)

    downloaded_filepath = fetch_from_earthdata(entry, Path(PROJECT_ROOT / raw_dir))
    if not downloaded_filepath:
        raise RuntimeError("Granule download returned no files.")

    logger.info("Opening downloaded dataset")
    return downloaded_filepath
