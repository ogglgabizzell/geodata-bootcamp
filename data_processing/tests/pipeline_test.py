from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from data_processing import pipeline
from data_processing.utils.utils import processed_path


@pytest.fixture
def mocks(monkeypatch, tmp_path):
    """Replace all collaborators of run_pipeline; PROJECT_ROOT points into tmp_path."""
    config = {"datasets": {"abc": {"short_name": "ABC", "version": "1"}}}
    raw_ds, processed_ds = MagicMock(name="raw_ds"), MagicMock(name="processed_ds")

    open_ds = MagicMock(name="open_downloaded_dataset")
    open_ds.return_value.__enter__.return_value = raw_ds

    m = SimpleNamespace(
        config=config,
        raw_ds=raw_ds,
        processed_ds=processed_ds,
        project_root=tmp_path / "project",
        fetch_dataset=MagicMock(return_value="raw.nc"),
        open_ds=open_ds,
        preprocess=MagicMock(return_value=processed_ds),
        save_data=MagicMock(),
    )
    monkeypatch.setattr(pipeline, "load_config", MagicMock(return_value=config))
    monkeypatch.setattr(pipeline, "fetch_dataset", m.fetch_dataset)
    monkeypatch.setattr(pipeline, "open_downloaded_dataset", m.open_ds)
    monkeypatch.setattr(pipeline, "preprocess_raw_dataset", m.preprocess)
    monkeypatch.setattr(pipeline, "save_data", m.save_data)
    monkeypatch.setattr(pipeline, "PROJECT_ROOT", m.project_root)
    return m


def test_run_pipeline_fetches_preprocesses_and_saves(mocks, tmp_path):
    out_dir = tmp_path / "out"
    cfg = mocks.config["datasets"]["abc"]
    expected = processed_path(cfg, out_dir)

    result = pipeline.run_pipeline("abc", out_dir=out_dir)

    assert result == expected
    mocks.fetch_dataset.assert_called_once_with("abc")
    mocks.open_ds.assert_called_once_with("raw.nc")
    mocks.preprocess.assert_called_once_with(dataset=mocks.raw_ds, params=cfg)
    mocks.save_data.assert_called_once_with(mocks.processed_ds, expected)
    assert expected.parent.is_dir()


def test_run_pipeline_returns_cached_file_without_reprocessing(mocks, tmp_path):
    cached = processed_path(mocks.config["datasets"]["abc"], tmp_path)
    cached.touch()

    result = pipeline.run_pipeline("abc", out_dir=tmp_path)

    assert result == cached
    mocks.fetch_dataset.assert_not_called()
    mocks.save_data.assert_not_called()


def test_run_pipeline_unknown_dataset_raises_before_any_work(mocks, tmp_path):
    with pytest.raises(KeyError, match="missing"):
        pipeline.run_pipeline("missing", out_dir=tmp_path)

    mocks.fetch_dataset.assert_not_called()


def test_run_pipeline_does_not_save_when_preprocessing_fails(mocks, tmp_path):
    mocks.preprocess.side_effect = ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        pipeline.run_pipeline("abc", out_dir=tmp_path)

    mocks.save_data.assert_not_called()


@pytest.mark.parametrize(
    ("data_paths", "expected_subdir"),
    [
        ({}, "data/subsetted"),  # nothing configured -> default
        ({"subsetted": "custom/out"}, "custom/out"),  # relative path from config
    ],
)
def test_default_out_dir_is_resolved_relative_to_project_root(mocks, data_paths, expected_subdir):
    mocks.config["data_paths"] = data_paths

    result = pipeline.run_pipeline("abc")

    assert result.parent == mocks.project_root / expected_subdir


def test_absolute_out_dir_from_config_is_used_as_is(mocks, tmp_path):
    absolute = tmp_path / "elsewhere"
    mocks.config["data_paths"] = {"subsetted": str(absolute)}

    result = pipeline.run_pipeline("abc")

    assert result.parent == absolute


def test_explicit_out_dir_overrides_config(mocks, tmp_path):
    mocks.config["data_paths"] = {"subsetted": "ignored/dir"}
    explicit = tmp_path / "explicit"

    result = pipeline.run_pipeline("abc", out_dir=explicit)

    assert result.parent == explicit
