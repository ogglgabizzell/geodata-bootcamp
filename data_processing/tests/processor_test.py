import json

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from data_processing.processor import (
    aggregate_data,
    normalize_coords,
    preprocess_raw_dataset,
    subset_data,
)


def _make_ds(lon: list[float]) -> xr.Dataset:
    time = pd.date_range("2020-01-01", periods=10, freq="D")
    values = np.broadcast_to(np.arange(10.0)[:, None, None], (10, 4, 4)).copy()
    return xr.Dataset(
        {"t2m": (("time", "lat", "lon"), values)},
        coords={"time": time, "lat": [-10.0, 0.0, 10.0, 20.0], "lon": lon},
    )


@pytest.fixture
def ds_180() -> xr.Dataset:
    """Longitudes already in -180..180."""
    return _make_ds([-90.0, 0.0, 90.0, 180.0])


@pytest.fixture
def ds_360() -> xr.Dataset:
    """Longitudes in 0..360."""
    return _make_ds([0.0, 90.0, 180.0, 270.0])


def test_subset_data_selects_time_and_bbox(ds_180):
    params = {"start": "2020-01-02", "end": "2020-01-04", "bbox": [-10, -5, 100, 15]}  # W, S, E, N

    result = subset_data(ds_180, params)

    assert result.sizes["time"] == 3
    assert list(result.lat.values) == [0.0, 10.0]
    assert list(result.lon.values) == [0.0, 90.0]


def test_subset_data_raises_when_selection_is_empty(ds_180):
    params = {"bbox": [95, -5, 100, 15]}  # no longitude falls between 95 and 100

    with pytest.raises(ValueError, match="No data found"):
        subset_data(ds_180, params)


def test_aggregate_data_resamples_to_mean(ds_180):
    result = aggregate_data(ds_180, {"time": "2D"})

    assert result.sizes["time"] == 5
    assert result.t2m.isel(lat=0, lon=0).values.tolist() == [0.5, 2.5, 4.5, 6.5, 8.5]


def test_normalize_converts_0_360_to_sorted_minus180_180(ds_360):
    result = normalize_coords(ds_360)

    assert list(result.lon.values) == [-180.0, -90.0, 0.0, 90.0]  # 180 wraps to -180
    assert "lon_convention" in result.attrs


def test_normalize_keeps_data_aligned_with_moved_longitudes(ds_360):
    ds_360["t2m"] = ds_360.t2m + xr.DataArray([0, 10, 20, 30], dims="lon", coords={"lon": ds_360.lon})
    expected = ds_360.t2m.sel(lon=270.0)

    result = normalize_coords(ds_360)

    xr.testing.assert_equal(result.t2m.sel(lon=-90.0).drop_vars("lon"), expected.drop_vars("lon"))


def test_normalize_leaves_in_range_dataset_untouched(ds_180):
    result = normalize_coords(ds_180)

    assert result is ds_180
    assert "lon_convention" not in result.attrs


def test_normalize_ignores_dataset_without_lon(ds_180):
    no_lon = ds_180.isel(lon=0, drop=True)

    assert normalize_coords(no_lon) is no_lon


def test_preprocess_runs_normalize_then_subset_then_aggregate(ds_360):
    params = {
        "pp_steps": ["aggregate", "subset", "normalize"],  # config order must not matter
        "start": "2020-01-01",
        "end": "2020-01-06",
        "bbox": [-100, -5, 10, 15],  # negative lon only works if normalize ran first
        "aggr_params": {"time": "2D"},
    }

    result = preprocess_raw_dataset(ds_360, params)

    assert list(result.lon.values) == [-90.0, 0.0]
    assert result.sizes["time"] == 3
    assert json.loads(result.attrs["preprocess_steps"]) == ["aggregate", "normalize", "subset"]
    assert json.loads(result.attrs["preprocess_params"])["bbox"] == [-100, -5, 10, 15]


def test_preprocess_only_applies_requested_steps(ds_360):
    params = {"pp_steps": ["subset"], "bbox": [0, -5, 100, 15]}

    result = preprocess_raw_dataset(ds_360, params)

    assert list(result.lon.values) == [0.0, 90.0]  # still 0..360, so normalize did not run
    assert "lon_convention" not in result.attrs
