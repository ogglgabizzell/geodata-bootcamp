from unittest.mock import MagicMock

import pytest
from earthaccess.exceptions import EulaNotAccepted

import data_processing.loader as target


def _make_granule(url: str) -> MagicMock:
    granule = MagicMock()
    granule.data_links.return_value = [url]
    return granule


@pytest.fixture
def earthdata_mocks(monkeypatch):
    granules = [
        _make_granule("https://example.org/g1.nc"),
        _make_granule("https://example.org/g2.nc"),
    ]
    search_mock = MagicMock(return_value=granules)
    download_mock = MagicMock(return_value=["g2.nc"])
    find_existing_mock = MagicMock(return_value=([0, 1], []))

    monkeypatch.setattr(target, "ensure_logged_in", MagicMock())
    monkeypatch.setattr(target, "process_dataset_arguments", MagicMock(return_value={"short_name": "MOD09A1"}))
    monkeypatch.setattr(target, "find_existing_data", find_existing_mock)
    monkeypatch.setattr(target.earthaccess, "search_data", search_mock)
    monkeypatch.setattr(target.earthaccess, "download", download_mock)

    return {
        "search": search_mock,
        "download": download_mock,
        "find_existing": find_existing_mock,
    }


@pytest.fixture
def dataset_env(monkeypatch, tmp_path):
    cfg = {
        "datasets": {"valid_ds": {"short_name": "AST_L1T"}},
        "data_paths": {"raw": "raw_out"},
    }
    fetch_mock = MagicMock(return_value=["/tmp/file.nc"])

    monkeypatch.setattr(target, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(target, "load_config", MagicMock(return_value=cfg))
    monkeypatch.setattr(target, "fetch_from_earthdata", fetch_mock)

    return {"tmp_path": tmp_path, "fetch": fetch_mock}


def test_fetch_from_earthdata_downloads_missing_granules(earthdata_mocks):
    result = target.fetch_from_earthdata({"short_name": "MOD09A1"}, "/data/raw")

    assert result == ["g2.nc"]
    earthdata_mocks["download"].assert_called_once()


def test_fetch_from_earthdata_filters_by_granule_idx_and_merges_existing(earthdata_mocks):
    earthdata_mocks["find_existing"].return_value = ([0], ["/data/raw/g1.nc"])

    result = target.fetch_from_earthdata({"short_name": "MOD09A1", "granule_idx": [1]}, "/data/raw")

    assert result == ["g2.nc", "/data/raw/g1.nc"]
    earthdata_mocks["download"].assert_called_once()


def test_fetch_from_earthdata_skips_download_when_all_cached(earthdata_mocks):
    cached = ["/data/raw/g1.nc", "/data/raw/g2.nc"]
    earthdata_mocks["find_existing"].return_value = ([], cached)

    result = target.fetch_from_earthdata({"short_name": "MOD09A1"}, "/data/raw")

    assert result == cached
    earthdata_mocks["download"].assert_not_called()


def test_fetch_from_earthdata_raises_when_no_granules(earthdata_mocks):
    earthdata_mocks["search"].return_value = []

    with pytest.raises(ValueError, match="No granules found"):
        target.fetch_from_earthdata({"short_name": "MISSING"}, "/data/raw")


@pytest.mark.parametrize(
    "dataset_name,fetch_return,expected_exc",
    [
        ("unknown_ds", [], KeyError),
        ("valid_ds", [], RuntimeError),
    ],
)
def test_fetch_dataset_error_cases(dataset_env, dataset_name, fetch_return, expected_exc):
    dataset_env["fetch"].return_value = fetch_return

    with pytest.raises(expected_exc):
        target.fetch_dataset(dataset_name)


def test_fetch_dataset_happy_path(dataset_env):
    out = target.fetch_dataset("valid_ds")

    expected_dir = dataset_env["tmp_path"] / "raw_out"
    assert out == ["/tmp/file.nc"]
    assert expected_dir.is_dir()
    dataset_env["fetch"].assert_called_once_with({"short_name": "AST_L1T"}, expected_dir)


def test_fetch_from_earthdata_explains_unaccepted_eula(earthdata_mocks):
    short_name = "TEST_DATASET"
    # the fixture hardcodes the parsed short_name, so override it
    target.process_dataset_arguments.return_value = {"short_name": short_name}

    original = EulaNotAccepted("Eula Acceptance Failure")
    earthdata_mocks["download"].side_effect = original

    with pytest.raises(PermissionError, match=short_name) as exc_info:
        target.fetch_from_earthdata({}, "/data/raw")

    assert exc_info.value.__cause__ is original
