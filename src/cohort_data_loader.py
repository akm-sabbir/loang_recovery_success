import os
import sys
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from pandas import DataFrame

class CohortDataLoader(object):

    def __init__(self, logger: logging):

        self.logger = logger#Logger().get_logger(logger_type)
        self.cleaned_df = None
        self.file_path = None
        self.cleaned_data_path = None

    def __repr__(self):
        class_name = self.__class__.__name__
        return f"{class_name}(logger={self.logger!r})"

    def set_csv_data_source(self, file_path):
        self.file_path = file_path

    def set_cleaned_data_storage_path(self, file_path):
        self.cleaned_data_path = file_path

    def load_data(self) -> pd.DataFrame:
        try:

            raw_df = pd.read_csv(self.file_path,
                parse_dates=['Origination Date', 'Payment Date'],
                thousands=',',
                decimal='.',
                dtype={ 'Total Advance':float, 'Total EMI': float}
            )
            raw_df['Payment Amount'] = raw_df['Payment Amount'].str.replace(',', '')
            raw_df.columns = raw_df.columns.str.strip()

        except FileNotFoundError as fe:
            self.logger.setLevel(logging.ERROR)
            self.logger.error("File is missing, please check the path or filename", exc_info=True)
            sys.exit(1)
        except OSError as ose:
            self.logger.setLevel(logging.ERROR)
            self.logger.error("File Missing Error", exc_info=True)
            sys.exit(1)

        self.logger.setLevel(logging.INFO)
        self.logger.info("Loaded Data Successfully")
        self.logger.info(f"{'-' * 15}  Table Head  {'-' * 15} \n {raw_df.head(5)}")
        self.logger.info("-" * 15 + "End of Table" + "-" * 15)
        return raw_df

    def table_size(self, table: pd.DataFrame)-> int:
        if table is None:
            self.logger.error("Validation failed: No data loaded. Call load_file() first.")
            return -1
        return len(table)

    def fix_payment_values(self, raw_df):

        #df_clean = raw_df[raw_df['Payment Amount'] != np.nan].copy()
        self.logger.info(f"\n {raw_df[raw_df['Asset ID'].isin([13747, 24105])]}")
        raw_df['Payment Amount'] = pd.to_numeric(raw_df['Payment Amount'], errors='coerce')
        abnormal_rows = raw_df[raw_df['Payment Amount'].isna()]
        self.logger.info(f"Size of the dataframe with Zero Payment Amount {len(raw_df[raw_df['Payment Amount']==0.0])}")
        self.logger.info(f"Size of the dataframe with InValid Payment Amount {len(abnormal_rows)}")
        df_clean= raw_df[raw_df['Payment Amount'].notna()]#raw_df[~raw_df['Asset ID'].isin(abnormal_rows['Asset ID'])]
        self.logger.info(f"Size of the dataframe with Valid Payment Amount {len(df_clean)}")
        df_assets = df_clean[['Asset ID', 'Payment Amount']].drop_duplicates(subset=['Asset ID'])
        self.logger.info(f"Asset ID data types {df_assets['Asset ID'].dtype}")
        self.logger.info(f"\n{df_assets[df_assets['Asset ID'].isin([13747, 24105])]}" )
            #self.logger.info("Main data frame still dont have them")
        self.logger.info(f"Size of unique Asset ID's with valid Payment Amount {len(df_assets)}")
        #6raw_df = raw_df.drop(columns=['Payment Amount'])
        #df_final = raw_df.merge(df_assets, on='Asset ID', how='inner')
        #lookup_series = df_assets.set_index('Asset ID')['Payment Amount']
        #raw_df['Payment Amount'] = raw_df['Payment Amount'].fillna(raw_df['Asset ID'].map(lookup_series))
        raw_df = self.replace_nan_payment_amount(raw_df, df_assets)
        self.logger.info(f"Size of Asset IDs still containing invalid Payment Amount {len(raw_df[raw_df['Payment Amount'].isna()])}")
        return raw_df

    def replace_nan_payment_amount(self, raw_df, reference_df):
        # Loop through the index of the rows
        for idx in raw_df.index:
            # Check if the Payment Amount is missing (NaN)
            if pd.isna(raw_df.loc[idx, 'Payment Amount']):
                asset_id = raw_df.loc[idx, 'Asset ID']

                # Look up the matching row in the other dataframe
                match = reference_df[reference_df['Asset ID'] == asset_id]

                # If a match is found, pull the value and assign it
                if not match.empty:
                    raw_df.loc[idx, 'Payment Amount'] = match['Payment Amount'].values[0]
        return raw_df

    def drop_duplicate_rows(self, raw_df) -> pd.DataFrame:
        if raw_df is None:
            self.logger.error("Validation failed: No data loaded. Call load_file() first.")
            return pd.DataFrame()
        self.logger.info(f"Size of the loaded dataset before cleaning: {self.table_size(raw_df)}")
        raw_df = raw_df.drop_duplicates()
        self.logger.info(f"Size of the dataset after dropping duplicates: {self.table_size(raw_df)}")
        return raw_df

    def handle_missing_payment(self, raw_df) -> pd.DataFrame:
        if raw_df is None:
            self.logger.error("Validation failed: No data loaded. Call load_file() first.")
            return pd.DataFrame()
        raw_df['Payment Amount'] = pd.to_numeric(raw_df['Payment Amount'], errors='coerce')
        abnormal_rows = raw_df[raw_df['Payment Amount'].isna()]
        self.logger.info(f"\n{abnormal_rows.head(10)}")
        self.logger.info(f"number of rows containing abnormal payment amount: {len(abnormal_rows)}")
        raw_df['Payment Amount'] = raw_df['Payment Amount'].fillna(0.0)
        self.logger.info(f"{len(abnormal_rows)} abnormal payment amount replaced with zeros")
        self.logger.info(f"Replace negative payment amount with zeros if any")
        raw_df.loc[raw_df["Payment Amount"] < 0, "Payment Amount"] = 0.0
        return raw_df

    def fix_date_format(self, raw_df) -> pd.DataFrame:
        if raw_df is None:
            self.logger.error("Validation failed: No data loaded. Call load_file() first.")
            return pd.DataFrame()
        raw_df['Origination Date'] = pd.to_datetime(raw_df['Origination Date'], dayfirst=True, errors='coerce')
        abnormal_origination_date = raw_df[raw_df['Origination Date'].isna()]
        self.logger.info(f"number of rows containing abnormal origination date: {len(abnormal_origination_date)}")
        raw_df['Payment Date'] = pd.to_datetime(raw_df['Payment Date'], dayfirst=True, errors='coerce')
        abnormal_payment_date = raw_df[raw_df['Payment Date'].isna()]
        self.logger.info(f"number of rows containing abnormal payment date: {len(abnormal_payment_date)}")
        self.logger.info(f"size of table before dropping any abnormal dates: {self.table_size(raw_df)}")
        raw_df = raw_df.dropna(subset=['Origination Date', 'Payment Date'])
        self.logger.info(f"size of table after dropping abnormal Origination and Payment date: {self.table_size(raw_df)}")
        return raw_df

    def remove_invalid_timeline(self, raw_df)-> pd.DataFrame:
        if raw_df is None:
            self.logger.error("Validation failed: No data loaded. Call load_file() first.")
            return pd.DataFrame()
        self.logger.info(f"size of table before dropping any invalid timeline: {self.table_size(raw_df)}")
        valid_timeline_mask = (raw_df['Payment Date'] >= raw_df['Origination Date']) & \
                              (raw_df['Payment Date'] <= pd.Timestamp.now() + pd.Timedelta(days=30))
        raw_df = raw_df[valid_timeline_mask].copy()
        self.logger.info(f"size of table after dropping all the invalid timeline: {self.table_size(raw_df)}")
        return raw_df

    def save_cleaned_data(self, cleaned_df)-> None:
        if cleaned_df is None:
            self.logger.error("Validation failed: No data loaded. Call load_file() first.")
            return

        self.cleaned_df = cleaned_df
        cleaned_df.to_csv(self.cleaned_data_path)#Path(file_path).with_suffix(self.config["files"][1]["ext"]))


    def run(self, input_path, output_path)-> pd.DataFrame:
        self.set_csv_data_source(input_path)
        self.set_cleaned_data_storage_path(output_path)
        self.save_cleaned_data(self.remove_invalid_timeline(self.fix_date_format(
            self.handle_missing_payment(self.fix_payment_values(self.drop_duplicate_rows(self.load_data()))))))
        return self.cleaned_df