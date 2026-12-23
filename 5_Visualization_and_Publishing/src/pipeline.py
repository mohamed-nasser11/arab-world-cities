"""Run the whole project with one command.

python src/pipeline.py                          all 6 stages from the saved raw files (offline)
python src/pipeline.py --stage cleaning         one stage only, from saved data
python src/pipeline.py --download               first download the raw files that are missing
python src/pipeline.py --sample 10              only test the download on 10 cities (raw files stay untouched)
"""
import argparse

import cleaning
import discovery
import integration
import publishing
import transformation
import validation
import weather_api
from utils import get_logger, load_config

STAGES = {"discovery": discovery, "integration": integration, "cleaning": cleaning,
          "transformation": transformation, "validation": validation, "publishing": publishing}


def main():
    parser = argparse.ArgumentParser(description="Arab World Cities pipeline")
    parser.add_argument("--stage", choices=STAGES, help="run one stage only")
    parser.add_argument("--download", action="store_true", help="download missing raw files first")
    parser.add_argument("--sample", type=int, help="only test the download on this number of cities")
    options = parser.parse_args()

    log, config = get_logger(), load_config()
    if options.sample:
        weather_api.download_sample(discovery.cities_to_download(config), config, options.sample)
        return
    log.info("===== Pipeline started =====")
    for name, module in STAGES.items():
        if options.stage in (None, name):
            log.info("--- Stage: %s ---", name)
            if name == "discovery":
                module.run(config, download=options.download)
            else:
                module.run(config)
    log.info("===== Pipeline finished =====")


if __name__ == "__main__":
    main()
