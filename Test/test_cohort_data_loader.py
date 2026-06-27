from datetime import datetime
import pandas as pd
import numpy as np
from mock_data_generator import generate_dummy_test_data
from mock_data_generator import inject_corruption
from cohort_data_loader import CohortDataLoader
from logger_module import Logger
from unittest.mock import MagicMock, mock_open, patch


def run_all_tests():
    print("Initializing Custom Validation Pipeline Test Suite...\n")

    # -------------------------------------------------------------
    # STEP 1: Setup Corrupt Dummy Matrix
    # -------------------------------------------------------------
    # Current execution context tracking point is June 2026
    mock_file = mock_open(read_data="")  # File content doesn't matter now
    fake_config_dict = {"level": "DEBUG", "version": 1}

    # Stack the patches using nested 'with' statements or commas
    with patch("codecs.open", mock_file), patch(
            "yaml.safe_load"
    ) as mock_yaml, patch("logging.getLogger") as mock_get_logger:
        # Configure yaml.safe_load to return our fake dictionary
        mock_yaml.return_value = fake_config_dict
        # Setup the mock logger instance
        mock_logger_instance = MagicMock()
        mock_get_logger.return_value = mock_logger_instance
        loader = CohortDataLoader(Logger().get_logger("test"))
        mock_yaml.assert_called_once()
        mock_file.assert_called_once()
        print("Success! codecs.open, yaml.safe_load, and logger.info mocked.")

    passed_tests = 0
    failed_tests = 0

    # -------------------------------------------------------------
    # TEST 1: remove_invalid_timeline
    # -------------------------------------------------------------
    try:
        base_df = generate_dummy_test_data(6)
        corrupt_df = inject_corruption(base_df)
        processed_df = loader.remove_invalid_timeline(corrupt_df)
        assert 2 not in processed_df['Asset ID'].values, "Asset 2 (Reversed chronological window) was not removed!"
        assert 6 not in processed_df['Asset ID'].values, "Asset 6 (Future payment date) was not removed!"
        assert len(processed_df) == 5, f"Expected 5 rows after timeline purification, got {len(processed_df)}"

        print("✅ TEST PASSED: remove_invalid_timeline worked correctly.")
        passed_tests += 1
    except AssertionError as e:
        print(f"❌ TEST FAILED: remove_invalid_timeline -> {e}")
        failed_tests += 1

    # -------------------------------------------------------------
    # TEST 2: fix_payment_values
    # -------------------------------------------------------------
    try:
        base_df = generate_dummy_test_data(6)
        corrupt_df = inject_corruption(base_df)
        processed_df = loader.fix_payment_values(corrupt_df)
        assert '-' not in processed_df['Payment Amount'].values, "Garbage '-' was not removed from the Dataset!"
        assert len(processed_df) == 7, f"Expected 7 rows after timeline purification, got {len(processed_df)}"

        print("✅ TEST PASSED: recover missing payment values.")
        passed_tests += 1
    except AssertionError as e:
        print(f"❌ TEST FAILED: recover missing payment values -> {e}")
        failed_tests += 1
    # -------------------------------------------------------------
    # TEST 3: fix_date_format
    # -------------------------------------------------------------
    try:
        base_df = generate_dummy_test_data(6)
        corrupt_df = inject_corruption(base_df)
        processed_df = loader.fix_date_format(corrupt_df)
        assert isinstance(processed_df.loc[2, 'Origination Date'],
                          pd.Timestamp), "Failed to convert '31/12/2025' to Timestamp object."
        assert isinstance(processed_df.loc[2, 'Payment Date'],
                          pd.Timestamp), "Failed to convert '15-Jan-2026' to Timestamp object."
        assert processed_df.loc[2, 'Origination Date'] == pd.Timestamp(
            '2023-04-03'), "Date conversion logic shifted values inaccurately."

        print("✅ TEST PASSED: fix_date_format worked correctly.")
        passed_tests += 1
    except AssertionError as e:
        print(f"❌ TEST FAILED: fix_date_format -> {e}")
        failed_tests += 1

    # -------------------------------------------------------------
    # TEST 4: handle_negative_payment
    # -------------------------------------------------------------
    try:
        base_df = generate_dummy_test_data(6)
        corrupt_df = inject_corruption(base_df)
        processed_df = loader.handle_missing_payment(corrupt_df)
        assert processed_df.loc[3, 'Payment Amount'] == 0.0, "Missing payment amount was not filled with zero."
        #assert processed_df.loc[4, 'Payment Amount'] == 0.0, "Missing payment amount was not filled with zero."
        print("✅ TEST PASSED: handle_negative_payment worked correctly.")
        passed_tests += 1
    except AssertionError as e:
        print(f"❌ TEST FAILED: handle_negative_payment -> {e}")
        failed_tests += 1

    # -------------------------------------------------------------
    # TEST 5: drop_duplicate_rows
    # -------------------------------------------------------------
    try:
        base_df = generate_dummy_test_data(6)
        corrupt_df = inject_corruption(base_df)
        processed_df = loader.drop_duplicate_rows(corrupt_df)
        assert len(processed_df) == 6, f"Expected 5 rows after deduplication, got {len(processed_df)}"
        assert processed_df.duplicated().sum() == 0, "Duplicate records still exist in the output array."
        print("✅ TEST PASSED: drop_duplicate_rows worked correctly.")
        passed_tests += 1
    except AssertionError as e:
        print(f"❌ TEST FAILED: drop_duplicate_rows -> {e}")
        failed_tests += 1

    # -------------------------------------------------------------
    # FINAL METRIC CONSOLE OUTPUT SUMMARY
    # -------------------------------------------------------------
    print("\n==========================================")
    print(f"Execution Complete. Total Passed: {passed_tests} | Total Failed: {failed_tests}")
    print("==========================================")


if __name__ == "__main__":
    run_all_tests()
