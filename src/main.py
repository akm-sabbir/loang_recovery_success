import logging
import os
import sys
from pathlib import Path

import yaml
from typing import Dict, Any

from logger_module import Logger  # Adjust import based on your real logger path
from cohort_data_loader import CohortDataLoader
from cohort_moic_summary import CohortSummary


class CohortPipeline:
    def __init__(self, config_path: str = "config.yaml", logging_type: str="dev"):
        """Initializes the main pipeline orchestrator."""
        # 1. Setup logging infrastructure matching your project specification
        logger_factory = Logger()
        self.logger = logger_factory.get_logger(logging_type)
        self.logger.setLevel(logging.INFO)
        self.config_path = config_path
        current_dir = Path(__file__).resolve().parent
        self.project_root = current_dir.parent
        self.config: Dict[str, Any] = {}

    def load_configuration(self) -> None:
        """Loads and parses the config.yaml file safely."""
        self.logger.info(f"Loading configuration file from: {self.config_path}")
        if not os.path.exists(self.config_path):
            error_msg = f"Configuration file not found at {self.config_path}"
            self.logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        with open(self.config_path, 'r') as file:
            self.config = yaml.safe_load(file)

    def run(self) -> None:
        """Executes the entire end-to-end data pipeline processing flow."""
        self.logger.info("Initializing pipeline run execution...")
        self.load_configuration()

        # Extract operational target folders from configuration keys
        input_dir = self.config.get("Datapath_input", "Data\\sahaj_data")
        output_dir = self.config.get("Datapath_output", "Data\\sahaj_data")
        files_config = self.config.get("Files", [])
        param = None
        _pipeline = [CohortDataLoader, CohortSummary]
        for index, file_meta in enumerate(files_config):
            file_name = file_meta.get("name")
            extension = file_meta.get("ext", ".csv")
            required_params = file_meta.get("params", [])
            output_target_name = file_meta.get("output")
            output_extension = file_meta.get("output_ext", ".csv")
            # Construct clear file addresses
            full_input_path = os.path.join(os.path.join(self.project_root,input_dir), f"{file_name}{extension}")
            full_output_path = os.path.join(os.path.join(self.project_root,output_dir),
                                            f"{output_target_name}{output_extension}")

            try:
                pipeline_component = _pipeline[index](self.logger) if param is None else _pipeline[index](param, self.logger)
                self.logger.info(f"Processing sequence started for component: {repr(pipeline_component)}")
                param = pipeline_component.run(full_input_path, full_output_path)
            except Exception as e:
                self.logger.error(f"Pipeline failed while executing file element '{file_name}': {str(e)}")
                continue

        self.logger.info("Pipeline run execution completed safely.")


# Standard entry block safeguarding test imports from firing execution paths accidentally
if __name__ == "__main__":
    pipeline = CohortPipeline(config_path="config.yaml", logging_type="dev")
    pipeline.run()
