import json
import logging
from pathlib import Path

from xarray import Dataset

from data_processing.utils.utils import (
    open_downloaded_dataset,
    process_subsetting_argumets,
    processed_path,
    save_data,
)

logger = logging.getLogger("INFO")
KNOWN_STEPS = {"subset", "aggregate"}


def subset_data(raw_dataset, params: dict) -> Dataset:
    """ "TODO"""

    kwargs = process_subsetting_argumets(params)
    subs_dataset = raw_dataset.sel(**kwargs)

    if subs_dataset.sizes["time"] == 0:
        raise ValueError(f"No measurements found for {kwargs}")

    return subs_dataset


def aggregate_data(dataset, aggr_params):

    if not aggr_params:
        raise ValueError("No aggregation parameters were specified but aggregation called.")

    ds_resampled = dataset.resample(**aggr_params).mean()

    return ds_resampled


def preprocess_raw_dataset(dataset_path: Path, params: dict, out_dir: Path) -> Path:

    steps = params.get("pp_steps")
    if not steps:
        raise ValueError("No preprocessing parameters were specified byt preprocessing called.")
    unknown = set(steps) - KNOWN_STEPS
    if unknown:
        raise ValueError(f"Unknown preprocess steps: {sorted(unknown)}")

    out_path = processed_path(params, out_dir)
    if out_path.exists():
        logger.info(f"Using cached {out_path}")
        return out_path

    dataset = open_downloaded_dataset(dataset_path)

    if "subset" in steps:
        logging.info("Subsetting data")
        dataset = subset_data(dataset, params)
    if "aggregate" in steps:
        logging.info("Aggregating data")
        dataset = aggregate_data(dataset, params.get("aggr_params"))

    dataset.attrs["preprocess_steps"] = json.dumps(sorted(steps))
    dataset.attrs["preprocess_params"] = json.dumps(params, sort_keys=True, default=str)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_data(dataset, out_path)

    return out_path
