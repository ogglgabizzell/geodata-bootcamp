import logging
import os
from pathlib import Path
from typing import Any

import earthaccess
import xarray as xr
import yaml
from dotenv import load_dotenv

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


def download_dataset(
    short_name: str,
    version: str,
    temporal: tuple[str, str],
    output_dir: str,
) -> list[str]:
    """Search and download matching Earthdata granules to a local directory.

    Args:
        short_name: Dataset short name in NASA CMR.
        version: Dataset version string.
        temporal: Inclusive start and end date strings as (start, end).
        output_dir: Destination folder for downloaded files.

    Returns:
        list[str]: Paths to downloaded local files.
    """
    ensure_logged_in()
    logger.info(f"Searching for available {short_name} {version} datasets in {temporal} time period")
    results = earthaccess.search_data(
        short_name=short_name,
        version=version,
        temporal=temporal,
    )
    idx = 0  # download just the first granule, needed data fully overlaps in the two
    filename = (
        results[idx].data_links()[0].split("/")[-1]
    )  # yes these should not be hardcoded but for this isolated case they are! for now!
    path_to_file = PROJECT_ROOT / output_dir / filename
    if os.path.exists(path_to_file):
        logger.info("Requested file already exists locally, will read from disk")
        return path_to_file

    logger.info(
        "Downloading data..."
    )  # TODO add progress bar here? show_progress=True doesnt work that well in terminal
    return earthaccess.download(results[idx], output_dir, show_progress=False)[0]  # returns a list of links per granule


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

    return data


def save_data(ds: xr.Dataset, dest: Path) -> Path:
    """
    TODO add docstring
    """

    if os.path.exists(dest):
        logging.info("File already exists, not overwriting")
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        ds.to_netcdf(tmp)
        os.replace(tmp, dest)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return dest


def find_var_name_candidates(variables: dict[str:str], search_str: str) -> dict[str:str]:
    """ "TODO
    helper to find chort names of vars, jsut in case there isnt a better way i discover later!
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
