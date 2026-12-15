import json
import logging
from pathlib import Path

from xarray import Dataset

from data_processing.utils.utils import process_subsetting_argumets

logger = logging.getLogger(__name__)
KNOWN_STEPS = {"subset", "aggregate", "normalize"}


def subset_data(raw_dataset, params: dict) -> Dataset:
    """Subset an xarray Dataset using configured coordinate slices.

    Args:
        dataset_path: Dataset path or object passed to subsetting.
        params: Dataset configuration containing subsetting bounds.

    Returns:
        xr.Dataset: Subsetted xarray Dataset.
    """
    kwargs = process_subsetting_argumets(params)
    subs_dataset = raw_dataset.sel(**kwargs)

    subs_dataset = raw_dataset.sel(**kwargs)

    empty = [dim for dim in kwargs if subs_dataset.sizes[dim] == 0]
    if empty:
        logger.warning(f"Subsetting produced zero-length dimensions {empty} for {kwargs}")
        raise ValueError(f"No data found along {empty} for {kwargs}")

    return subs_dataset


def aggregate_data(dataset: Dataset, aggr_params: dict) -> Dataset:
    """Resample and aggregate an xarray Dataset over configured dimensions.

    Args:
        dataset: Input xarray Dataset to aggregate.
        params: Aggregation configuration mapping.

    Returns:
        xr.Dataset: Aggregated xarray Dataset.
    """

    if not aggr_params:
        raise ValueError("No aggregation parameters were specified but aggregation called.")

    ds_resampled = dataset.resample(**aggr_params).mean()

    return ds_resampled


def normalize_coords(dataset: Dataset) -> Dataset:
    """Standardize longitudes to -180..180 (ascending)
    Args:
        Dataset, a dataset being processed
    Returns:
        Dataset w transformed lon if lon is in axis, otherwise unchanged dataset
    """

    if "lon" not in dataset.coords:
        return dataset
    if float(dataset.lon.max()) <= 180:
        return dataset  # already in range, leave untouched
    dataset = dataset.assign_coords(lon=((dataset.lon + 180) % 360) - 180).sortby("lon")
    dataset.attrs["lon_convention"] = "normalized from 0..360 to -180..180"
    return dataset


def preprocess_raw_dataset(dataset: Dataset, params: dict) -> Path:
    """Run configured preprocessing steps on raw data and save the output.

    Args:
        dataset_path: Path or paths to raw input dataset files.
        params: Dataset configuration specifying steps and parameters.

    Returns:
        Path: Path to the saved preprocessed NetCDF file.
    """
    steps = params.get("pp_steps")
    if not steps:
        raise ValueError("No preprocessing parameters were specified byt preprocessing called.")
    unknown = set(steps) - KNOWN_STEPS
    if unknown:
        raise ValueError(f"Unknown preprocess steps: {sorted(unknown)}")

    if "normalize" in steps:
        logger.info("Normalizing dataset latitude to -180:180...")
        dataset = normalize_coords(dataset)
    if "subset" in steps:
        logger.info("Subsetting data...")
        dataset = subset_data(dataset, params)
    if "aggregate" in steps:
        logger.info("Aggregating data...")
        dataset = aggregate_data(dataset, params.get("aggr_params"))

    dataset.attrs["preprocess_steps"] = json.dumps(sorted(steps))
    dataset.attrs["preprocess_params"] = json.dumps(params, sort_keys=True, default=str)

    return dataset
