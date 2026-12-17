"""Lean test suite for data_processing.utils.utils.

Covers the common happy paths and the most likely failure of each function.
Network access (Earthdata) is mocked; file I/O uses pytest's tmp_path.
"""

from unittest.mock import MagicMock

import numpy as np
import pytest
import xarray as xr

from data_processing.utils import utils
from data_processing.utils.exceptions import CorruptDataError


@pytest.fixture
def small_ds() -> xr.Dataset:
    return xr.Dataset(
        {
            "t2m": (("time", "lat"), np.arange(6.0).reshape(3, 2), {"long_name": "Air Temperature"}),
            "precip": (("time", "lat"), np.ones((3, 2)), {"long_name": "Total Precipitation"}),
            "no_name": (("time", "lat"), np.zeros((3, 2))),
        },
        coords={"time": [0, 1, 2], "lat": [10.0, 20.0]},
    )


@pytest.fixture
def reset_auth(monkeypatch):
    """Isolate the module-level auth cache between tests."""
    monkeypatch.setattr(utils, "_auth", None)


def _fake_auth(authenticated: bool) -> MagicMock:
    auth = MagicMock()
    auth.authenticated = authenticated
    return auth


def test_login_falls_back_to_netrc_and_caches(reset_auth, monkeypatch):
    login = MagicMock(side_effect=[_fake_auth(False), _fake_auth(True)])
    monkeypatch.setattr(utils.earthaccess, "login", login)

    first = utils.ensure_logged_in()
    second = utils.ensure_logged_in()

    assert first is second
    assert login.call_count == 2  # environment (failed) + netrc; second call reused session


def test_login_raises_when_all_strategies_fail(reset_auth, monkeypatch):
    monkeypatch.setattr(utils.earthaccess, "login", MagicMock(return_value=_fake_auth(False)))

    with pytest.raises(RuntimeError, match="authentication failed"):
        utils.ensure_logged_in()


def test_load_config_reads_mapping(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("short_name: ABC\nversion: '1'\n")

    assert utils.load_config(cfg) == {"short_name": "ABC", "version": "1"}


def test_load_config_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        utils.load_config(tmp_path / "nope.yaml")


def test_save_data_writes_file_and_leaves_no_temp(small_ds, tmp_path):
    dest = tmp_path / "nested" / "out.nc"

    result = utils.save_data(small_ds, dest)

    assert result == dest
    assert dest.is_file()
    assert not list(dest.parent.glob("*.part"))


def test_save_data_does_not_overwrite_existing(small_ds, tmp_path):
    dest = tmp_path / "out.nc"
    dest.write_text("original")

    utils.save_data(small_ds, dest)

    assert dest.read_text() == "original"


def test_save_data_cleans_up_temp_file_on_failure(small_ds, tmp_path, monkeypatch):
    dest = tmp_path / "out.nc"

    def failing_write(self, path, *args, **kwargs):
        path.write_bytes(b"partial")
        raise OSError("disk full")

    monkeypatch.setattr(xr.Dataset, "to_netcdf", failing_write)

    with pytest.raises(OSError, match="disk full"):
        utils.save_data(small_ds, dest)

    assert not dest.exists()
    assert not list(tmp_path.glob("*.part"))


@pytest.mark.parametrize(
    ("search", "expected"),
    [
        ("air temperature", {"t2m": "Air Temperature"}),  # full-string match
        ("  PRECIP  ", {"precip": "Total Precipitation"}),  # case/whitespace insensitive
        ("total temperature", {"total": "Total Precipitation", "temperature": "Air Temperature"}),  # word fallback
        ("humidity", {}),  # no match
    ],
)
def test_find_var_name_candidates(small_ds, search, expected):
    assert utils.find_var_name_candidates(small_ds.data_vars, search) == expected


def test_dataset_arguments_map_config_keys_to_earthaccess_names():
    """Config schema -> earthaccess.search_data kwargs (bbox -> bounding_box, start/end -> temporal)."""
    cfg = {
        "short_name": "ABC",
        "version": "2",
        "start": "2020-01-01",
        "end": "2020-12-31",
        "bbox": [-10, 40, 10, 60],
    }

    assert utils.process_dataset_arguments(cfg) == {
        "short_name": "ABC",
        "version": "2",
        "temporal": ("2020-01-01", "2020-12-31"),
        "bounding_box": (-10, 40, 10, 60),
    }


def test_subsetting_builds_time_lat_lon_slices():
    cfg = {"start": "2020-01-01", "end": "2020-12-31", "bbox": [-10, 40, 10, 60]}  # west, south, east, north

    assert utils.process_subsetting_argumets(cfg) == {
        "time": slice("2020-01-01", "2020-12-31"),
        "lat": slice(40, 60),
        "lon": slice(-10, 10),
    }


def test_subsetting_omits_unspecified_dimensions():
    assert utils.process_subsetting_argumets({"bbox": [-10, 40, 10, 60]}).keys() == {"lat", "lon"}


def test_subsetting_without_any_settings_raises():
    with pytest.raises(ValueError, match="No subsetting variables"):
        utils.process_subsetting_argumets({"short_name": "ABC"})


def test_find_existing_data_splits_local_and_missing(tmp_path):
    (tmp_path / "a.nc").touch()
    (tmp_path / "c.nc").touch()

    to_download, existing = utils.find_existing_data(["a.nc", "b.nc", "c.nc"], tmp_path)

    assert to_download == [1]
    assert existing == [tmp_path / "a.nc", tmp_path / "c.nc"]


def test_open_downloaded_dataset_reads_valid_file(small_ds, tmp_path):
    path = tmp_path / "valid.nc"
    small_ds.to_netcdf(path)

    with utils.open_downloaded_dataset(str(path)) as ds:
        assert set(ds.data_vars) == set(small_ds.data_vars)


def test_open_downloaded_dataset_wraps_corrupt_file(tmp_path):
    path = tmp_path / "corrupt.nc"
    path.write_bytes(b"this is not a netcdf file")

    with pytest.raises(CorruptDataError):
        utils.open_downloaded_dataset(str(path))


def test_processed_path_is_deterministic_and_prefixed(tmp_path):
    params = {"short_name": "ABC", "version": "1"}

    first = utils.processed_path(params, tmp_path)

    assert first == utils.processed_path(dict(params), tmp_path)
    assert first.parent == tmp_path
    assert first.name.startswith("ABC_") and first.suffix == ".nc"


def test_processed_path_ignores_key_order(tmp_path):
    a = {"short_name": "ABC", "version": "1"}
    b = {"version": "1", "short_name": "ABC"}

    assert utils.processed_path(a, tmp_path) == utils.processed_path(b, tmp_path)


def test_processed_path_changes_when_params_change(tmp_path):
    a = {"short_name": "ABC", "version": "1"}
    b = {"short_name": "ABC", "version": "2"}

    assert utils.processed_path(a, tmp_path) != utils.processed_path(b, tmp_path)
