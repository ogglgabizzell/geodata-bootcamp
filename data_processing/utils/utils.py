import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Any

import earthaccess
import xarray as xr
import yaml
from dotenv import load_dotenv

from data_processing.utils.exceptions import CorruptDataError

load_dotenv()

logger = logging.getLogger(__name__)

_auth: earthaccess.Auth | None = (
    None  # this is here in case theres a FE in the future and we need to stay logged in for mult. downloads
)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config.yaml"


def ensure_logged_in() -> earthaccess.Auth:
    """Ensure a non-interactive Earthdata login session is active.

    Returns:
        earthaccess.Auth: Authenticated Earthdata session object.
    """
    global _auth
    if _auth is not None and _auth.authenticated:
        logger.debug("Reusing existing session")
        return _auth

    for strategy in ("environment", "netrc"):
        logger.debug(f"Trying to log in using {strategy} strategy")
        auth = earthaccess.login(strategy=strategy)
        if auth.authenticated:
            _auth = auth
            return _auth

    raise RuntimeError("Earthdata authentication failed. Check .env or ~/.netrc.")


def load_config(config_path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    """Load key-value settings from a flat YAML configuration file.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        dict[str, Any]: Parsed configuration mapping.
    """
    path = Path(config_path)
    if not path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)

    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected top-level mapping in {path}, got {type(data).__name__}.")

    # TODO parse into a pydantic model instead of returing a dict
    return data


def save_data(ds: xr.Dataset, dest: Path) -> Path:
    """Save an xarray Dataset to NetCDF if destination does not exist.

    Args:
        ds: Dataset to write to disk.  # Documented ds argument.
        dest: Target NetCDF file path.  # Documented dest argument.

    Returns:
        Path: Destination path of the existing or newly written file.
    """
    if os.path.exists(dest):
        logger.info("File already exists, not overwriting")
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        logger.debug(f"Writing dataset to temporary file '{tmp}'")
        ds.to_netcdf(tmp)
        os.replace(tmp, dest)
    except BaseException:
        logger.error(f"Failed saving dataset to '{dest}'; cleaning up temporary file")
        tmp.unlink(missing_ok=True)
        raise
    return dest


def find_var_name_candidates(variables: dict[str:str], search_str: str) -> dict[str:str]:
    """Find variable names whose ``long_name`` matches a search string.

    Args:
        variables: Mapping of variable names to xarray DataArrays.
        search_str: Text to match against variable ``long_name`` attributes.

    Returns:
        dict[str, str]: Matching variable names or words mapped to ``long_name``.
    """

    lower_str = search_str.lower().strip()

    res_cands = dict()

    long_names = {name: v.attrs["long_name"] for name, v in variables.items() if "long_name" in v.attrs}

    for name, var in long_names.items():
        if lower_str in var.lower().strip():
            res_cands[name] = var

    if res_cands:
        return res_cands

    # check separate words if no full string match
    separate_words = lower_str.split()
    for _, var in long_names.items():
        for w in separate_words:
            if w in var.lower().strip():
                res_cands[w] = var

    return res_cands


def process_dataset_arguments(cfg: dict) -> dict:
    """
    Extract data load parameters for a given dataset
    Args:
        cfg: parsed dict extracted from config.json
    Returns:
        a dictionary with arguments specific to the dataset
    """
    temporal = cfg.get("temporal") or (
        (cfg.get("start"), cfg.get("end")) if cfg.get("start") or cfg.get("end") else None
    )
    kwargs = {
        "short_name": cfg["short_name"],
        "version": cfg.get("version"),
        "temporal": tuple(temporal) if temporal else None,
        "bounding_box": tuple(cfg["bbox"]) if cfg.get("bbox") else None,
    }
    return {k: v for k, v in kwargs.items() if v is not None}


def process_subsetting_argumets(cfg: dict):
    """Build coordinate slice arguments for subsetting a dataset.

    Args:
        cfg: Dataset configuration dictionary with time and bounding-box settings.

    Returns:
        dict[str, slice]: Mapping of dimension names to coordinate slices.
    """
    # TODO add case for strict selection not just slices
    temporal = cfg.get("temporal") or (
        (cfg.get("start"), cfg.get("end")) if cfg.get("start") or cfg.get("end") else None
    )
    time_val = slice(temporal[0], temporal[1]) if temporal else None
    bbox = cfg.get("bbox") if cfg.get("bbox") else None
    if bbox:
        lat_start = bbox[1]
        lat_end = bbox[-1]
        lat = slice(lat_start, lat_end)
        lon_start = bbox[0]
        lon_end = bbox[2]
        lon = slice(lon_start, lon_end)

    kwargs = {
        "time": time_val,
        "lat": lat,
        "lon": lon,
    }
    kwargs = {k: v for k, v in kwargs.items() if v is not None}
    if not kwargs:
        logger.error("No subsetting variables found in dataset configuration.")
        raise ValueError("No subsetting variables specified in configs but subsetting called.")

    return kwargs


def find_existing_data(filenames: list[str], dir: str) -> tuple[list[int], list[Path]]:
    """Separate granule filenames into download indices and existing local paths.

    Args:
        filenames: Expected local granule filenames.
        dir: Subdirectory relative to ``PROJECT_ROOT`` holding raw files.

    Returns:
        tuple[list[int], list[Path]]: Indices to download and paths already on disk.
    """
    idx_to_download = list()
    existing_paths = list()
    for idx, name in enumerate(filenames):
        path_to_file = PROJECT_ROOT / dir / name
        if os.path.exists(
            path_to_file
        ):  # TODO also do some sort of file corruption check here eg comparing size on disk w granule metadata
            existing_paths.append(path_to_file)
            logger.debug(f"One of requested files {name} already exists locally, will read from disk")
        else:
            idx_to_download.append(idx)

    return idx_to_download, existing_paths


def open_downloaded_dataset(filepath: str):
    """Open dataset file(s) with xarray and read a sample to check integrity.

    Args:
        filepath: File path, path list, or pattern passed to ``xr.open_mfdataset``.

    Returns:
        xr.Dataset: Opened xarray dataset.
    """

    try:
        ds = xr.open_mfdataset(filepath, parallel=True, combine="by_coords", errors="warn")
        # apparently the above is lazy so need to read a fraction to assure no data corruption
        first_var = next(iter(ds.data_vars))
        ds[first_var].isel({d: 0 for d in ds[first_var].dims}).load()
        return ds
    except (OSError, ValueError, RuntimeError) as e:
        raise CorruptDataError(f"Cannot read {filepath}") from e


def processed_path(params: dict, out_dir: Path) -> Path:
    """Deterministic filename: readable prefix + hash of everything that affects the output.
    Args:
        params: dataset config used to calculate the hash
        out_dir: path to folder for output file relative to project root

    Returns:
        full path for file to be written to
    """
    payload = json.dumps({"params": params}, sort_keys=True, default=str)
    digest = hashlib.sha256(payload.encode()).hexdigest()[:10]
    print(out_dir)
    return out_dir / f"{params['short_name']}_{digest}.nc"
