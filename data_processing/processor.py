from data_processing.utils.utils import (
    PROJECT_ROOT,
    load_config,
    open_downloaded_dataset,
    process_subsetting_argumets,
    save_data,
)


def subset_data(dataset_path, params: dict) -> str:
    """ "TODO"""
    raw_dataset = open_downloaded_dataset(dataset_path)
    kwargs = process_subsetting_argumets(params)
    subs_dataset = raw_dataset.sel(**kwargs)

    if subs_dataset.sizes["time"] == 0:
        raise ValueError(f"No measurements found for {kwargs}")

    return subs_dataset


def preprocess_raw_dataset(dataset_name: str, dataset_path: str) -> str:
    """ "
    TODO
    this is supposed to be an orchestrator where we can add more preprocessing if needed
    """
    config = load_config()  # TODO move to main?
    params = config["datasets"][dataset_name]
    subsetted_dir = config.get("data_paths").get("subsetted")

    parts = [
        params["short_name"],
        params.get("version"),
        params.get("start_date"),
        params.get("end_date"),
        params.get("bbox"),
        params.get("temporal"),
    ]
    filename = "_".join(str(p) for p in parts if p) + ".nc"
    processed_path = PROJECT_ROOT / subsetted_dir / filename
    # if os.path.exists(processed_path):
    #     return processed_path  # FIXME filename needs to be more verbose to get away with this

    subs_dataset = subset_data(dataset_path, params)

    save_data(subs_dataset, processed_path)

    return processed_path
