from datetime import datetime
from unittest.mock import MagicMock, patch, mock_open

import pandas as pd
import numpy as np

from cohort_moic_summary import CohortSummary
from logger_module import Logger


# Assuming your class is in your working directory path
# from cohort_summary_module import CohortSummary

def run_cohort_summary_tests():
    print("Initializing Custom Summary Engine Test Suite...\n")

    # -------------------------------------------------------------
    # STEP 1: Setup Clean Mock Asset-Level Ingestion Matrix
    # -------------------------------------------------------------
    # We construct a concrete financial timeline for two separate assets:
    # Asset 201: Originated Jan-2026. Payments in Jan, Feb, Mar (MOB 0, 1, 2)
    # Asset 202: Originated Feb-2026. Payments in Feb, Mar (MOB 0, 1)
    test_records = [
        # --- Asset 201 (Cohort: 2026-01, Total Advance: 1000) ---
        {'Asset ID': 201, 'Origination Date': pd.Timestamp('2026-01-01'), 'Total Advance': 1000.0,
         'Payment Date': pd.Timestamp('2026-01-15'), 'Payment Amount': 200.0},
        {'Asset ID': 201, 'Origination Date': pd.Timestamp('2026-01-01'), 'Total Advance': 1000.0,
         'Payment Date': pd.Timestamp('2026-02-15'), 'Payment Amount': 300.0},
        {'Asset ID': 201, 'Origination Date': pd.Timestamp('2026-01-01'), 'Total Advance': 1000.0,
         'Payment Date': pd.Timestamp('2026-03-15'), 'Payment Amount': 400.0},

        # Duplicate test record for Asset 201 in Feb to test Payment Amount summing rule
        {'Asset ID': 201, 'Origination Date': pd.Timestamp('2026-01-01'), 'Total Advance': 1000.0,
         'Payment Date': pd.Timestamp('2026-02-28'), 'Payment Amount': 150.0},

        # --- Asset 202 (Cohort: 2026-02, Total Advance: 2000) ---
        {'Asset ID': 202, 'Origination Date': pd.Timestamp('2026-02-01'), 'Total Advance': 2000.0,
         'Payment Date': pd.Timestamp('2026-02-10'), 'Payment Amount': 500.0},
        {'Asset ID': 202, 'Origination Date': pd.Timestamp('2026-02-01'), 'Total Advance': 2000.0,
         'Payment Date': pd.Timestamp('2026-03-20'), 'Payment Amount': 600.0}
    ]

    base_df = pd.DataFrame(test_records)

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
        summary = CohortSummary(base_df.copy(), Logger().get_logger("test"))
        mock_yaml.assert_called_once()
        mock_file.assert_called_once()
        print("Success! codecs.open, yaml.safe_load, and logger.info mocked.")

    # Track evaluation metrics
    passed_tests = 0
    failed_tests = 0

    # -------------------------------------------------------------
    # TEST 1: create_cohort_mob()
    # -------------------------------------------------------------
    try:

        summary.create_cohort_mob()
        df_mob = summary.table
        # Check A: Verify the programmatic structural columns exist
        assert 'Cohort' in df_mob.columns, "Column 'Cohort' was not created."
        assert 'MOB' in df_mob.columns, "Column 'MOB' was not created."

        # Check B: Verify chronological month distance math for Asset 201
        asset_201_rows = df_mob[df_mob['Asset ID'] == 201].sort_values('Payment Date').reset_index(drop=True)

        # Expected MOB values based on month delta: Jan->Jan=0, Jan->Feb=1, Jan->Mar=2
        assert asset_201_rows.loc[
                   0, 'MOB'] == 0, f"Expected MOB 0 for first payment, got {asset_201_rows.loc[0, 'MOB']}"
        assert asset_201_rows.loc[
                   1, 'MOB'] == 1, f"Expected MOB 1 for second payment, got {asset_201_rows.loc[1, 'MOB']}"
        assert asset_201_rows.loc[
                   2, 'MOB'] == 1, f"Expected MOB 1 for duplicate month payment, got {asset_201_rows.loc[2, 'MOB']}"
        assert asset_201_rows.loc[
                   3, 'MOB'] == 2, f"Expected MOB 2 for third payment month, got {asset_201_rows.loc[3, 'MOB']}"

        print("✅ TEST PASSED: create_cohort_mob columns and date-distance math verified.")
        passed_tests += 1
    except AssertionError as e:
        print(f"❌ TEST FAILED: create_cohort_mob -> {e}")
        failed_tests += 1

    # -------------------------------------------------------------
    # TEST 2: form_moic()
    # -------------------------------------------------------------
    try:
        summary.set_data_table(base_df.copy())
        summary.create_cohort_mob()  # Run historical generation dependency
        summary.form_moic()
        df_moic = summary.moic_df
        print(df_moic["Cohort"].dtype)
        # Check A: Payment aggregation logic validation
        # Asset 201 has two payments in MOB 1 (300.0 + 150.0 = 450.0 total)
        asset_201_mob_1 = df_moic[(df_moic['Cohort'] == pd.Period(datetime(2026, 1,1).strftime("%Y-%m"),freq='M'))]

        assert len(asset_201_mob_1) == 3, "Rows were not compressed/grouped by unique Asset ID and MOB."

        actual_summed_payment = asset_201_mob_1['Payment Amount'].values[1]
        assert actual_summed_payment == 450.0, f"Expected summed payment of 450.0 for Asset 201 at MOB 1, got {actual_summed_payment}"

        # Check B: Singular basic MOIC calculation logic verification (Payment / Advance)
        # For Asset 201 at MOB 1: 450.0 / 1000.0 = 0.45 MOIC
        assert 'Payment_MOIC' in df_moic.columns, "Column 'MOIC' was not created by calculation method."
        actual_moic = asset_201_mob_1['Payment_MOIC'].values[1]
        assert np.isclose(actual_moic, 0.45), f"Expected isolated step MOIC to equal 0.45, got {actual_moic}"

        print("✅ TEST PASSED: form_moic payment amounts successfully grouped and summed.")
        passed_tests += 1
    except AssertionError as e:
        print(f"❌ TEST FAILED: form_moic -> {e}")
        failed_tests += 1

    # -------------------------------------------------------------
    # TEST 3: form_cumulative_moic()
    # -------------------------------------------------------------
    try:
        summary.set_data_table(base_df.copy())
        summary.create_cohort_mob()  # Run historical generation dependency
        summary.form_moic()
        summary.form_cumulative_moic()
        df_cum = summary.moic_df

        assert 'Cumulative_MOIC' in df_cum.columns, "Column 'Cumulative_MOIC' was not created."

        a201_profile = df_cum[df_cum['Cohort'] == pd.Period(datetime(2026, 1,1).
                                                strftime("%Y-%m"),freq='M')].sort_values('MOB').reset_index(drop=True)


        assert np.isclose(a201_profile.loc[0, 'Cumulative_MOIC'],
                          0.20), f"Expected Cum MOIC MOB 0 to be 0.20, got {a201_profile.loc[0, 'Cumulative_MOIC']}"
        assert np.isclose(a201_profile.loc[1, 'Cumulative_MOIC'],
                          0.65), f"Expected Cum MOIC MOB 1 to be 0.65, got {a201_profile.loc[1, 'Cumulative_MOIC']}"
        assert np.isclose(a201_profile.loc[2, 'Cumulative_MOIC'],
                          1.05), f"Expected Cum MOIC MOB 2 to be 1.05, got {a201_profile.loc[2, 'Cumulative_MOIC']}"

        print("✅ TEST PASSED: form_cumulative_moic running totals evaluated cleanly.")
        passed_tests += 1
    except AssertionError as e:
        print(f"❌ TEST FAILED: form_cumulative_moic -> {e}")
        failed_tests += 1

    # -------------------------------------------------------------
    # EXECUTION FINALIZE SUMMARY TALLY
    # -------------------------------------------------------------
    print("\n==========================================")
    print(f"Execution Complete. Total Passed: {passed_tests} | Total Failed: {failed_tests}")
    print("==========================================")


if __name__ == "__main__":
    run_cohort_summary_tests()
