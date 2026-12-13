import logging

from dotenv import load_dotenv

from data_processing.loader import fetch_dataset
from data_processing.processor import preprocess_raw_dataset
from data_processing.utils.utils import open_downloaded_dataset

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

if __name__ == "__main__":
    load_dotenv()
    local_data_path = fetch_dataset("avhrr")
    pp_data_path = preprocess_raw_dataset("avhrr", local_data_path)
    print(pp_data_path)
    data = open_downloaded_dataset(pp_data_path)
    print(data)
