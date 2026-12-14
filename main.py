import logging

from dotenv import load_dotenv

from data_processing.pipeline import run_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

if __name__ == "__main__":
    load_dotenv()
    pp_data_path = run_pipeline("avhrr")
    print(pp_data_path)
