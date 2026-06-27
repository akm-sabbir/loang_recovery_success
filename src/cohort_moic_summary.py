import logging
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from matplotlib import pyplot as plt
import seaborn as sns

class CohortSummary(object):

    def __init__(self, table_df: pd.DataFrame, logger: logging):
        self.moic_df = None
        self.table = table_df
        self.logger = logger#Logger().get_logger(logger_type)
        self.logger.setLevel(logging.INFO)
        self.summary_table_path = None
        self.net_moic_path = None

    def __repr__(self):
        class_name = self.__class__.__name__
        return f"{class_name}(table={self.table.shape!r}, logger={self.logger})"

    def table_size(self)-> int:
        return len(self.table)

    def set_data_table(self, df: pd.DataFrame):
        self.table = df

    def set_cohort_summary_table(self, file_path):
        self.summary_table_path = file_path

    def set_net_moic_path(self, file_path):
        self.net_moic_path = file_path

    def create_cohort_mob(self):
        self.table['Cohort'] = self.table['Origination Date'].dt.to_period('M')
        self.table['MOB'] = (self.table['Payment Date'].dt.year - self.table['Origination Date'].dt.year) * 12 + \
                    (self.table['Payment Date'].dt.month - self.table['Origination Date'].dt.month)
        self.table = self.table[self.table['MOB'] >= 0]

    def get_columns(self):
        return self.table.columns

    def form_moic(self):
        cohort_sizes = self.table.groupby(['Asset ID', 'Cohort'])[['Total Advance', 'Total EMI']].first().reset_index()
        self.logger.info(f"Size of the unique Total Advance: {len(cohort_sizes)}")
        cohort_totals = cohort_sizes.groupby('Cohort')[['Total Advance', 'Total EMI']].sum().rename(columns = {
            'Total Advance': 'Cohort_Total_Advance',
            'Total EMI': 'Total EMI'})
        self.plot_total_emi_summary(cohort_totals)
        self.logger.info(f"\n {cohort_totals.head(25)}")
        payment_matrix = self.table.groupby(['Cohort', 'MOB'])['Payment Amount'].sum().reset_index()
        self.moic_df = payment_matrix.merge(cohort_totals, on='Cohort', how='left')
        self.moic_df['Payment_MOIC'] = self.moic_df['Payment Amount'] / self.moic_df['Cohort_Total_Advance']

    def form_cumulative_moic(self):
        self.moic_df['Cumulative_MOIC'] = self.moic_df.groupby('Cohort')['Payment_MOIC'].cumsum()

    def generate_cohort_summary_table(self):
        summary_table = self.moic_df.pivot_table(
            index='Cohort',
            columns='MOB',
            values=['Payment_MOIC', 'Cumulative_MOIC']
        )

        summary_table.to_csv(self.summary_table_path)

    def plot_mob_cum_moic(self):

        cohort_timestamps = self.moic_df['Cohort'].dt.to_timestamp()
        min_cohort_date = cohort_timestamps.min()
        cohort_month_diff = (cohort_timestamps.dt.year - min_cohort_date.year) * 12 + (
            cohort_timestamps.dt.month - min_cohort_date.month)
        self.moic_df['Shifted_MOB'] = self.moic_df['MOB'] + cohort_month_diff
        unique_cohorts = self.moic_df['Cohort'].unique()
        #origin_rows = pd.DataFrame({
        #    'Cohort': unique_cohorts,
        #    'Shifted_MOB': 0,
        #    'Cumulative_MOIC': 0.0,
        #    'MOB': 0
        #})

        moic_df_with_origin =self.moic_df.copy()# pd.concat([origin_rows, self.moic_df], ignore_index=True)
        moic_df_with_origin = moic_df_with_origin.sort_values(by=['Cohort','Cumulative_MOIC'])#by=['Cohort', 'Shifted_MOB'])
        moic_df_with_origin['Shifted_MOB'] = range(1, len(moic_df_with_origin) + 1)#self.moic_df.apply(
                #lambda row: row['Shifted_MOB'] + pd.DateOffset(months=int(row['MOB'])),
                #axis=1)
        self.logger.info(moic_df_with_origin.head(20))
        plt.figure(figsize=(12, 6))
        sns.set_style("whitegrid")

        # Create Line Plot
        sns.lineplot(
            data=moic_df_with_origin,
            x='Shifted_MOB',
            y='Cumulative_MOIC',
            hue='Cohort',
            marker='o',
            palette='viridis',
            linewidth=2.5
        )
        plt.title('SahajMobile: Cumulative MOIC by Vintage', fontsize=16, weight='bold')
        plt.xlabel('Months on Book (MOB)', fontsize=12)
        plt.ylabel('Cumulative MOIC (Collection / Advance)', fontsize=12)
        plt.xlim(left=0)
        plt.ylim(bottom=0)
        plt.axhline(1.0, color='red', linestyle='--', alpha=0.5, label='Breakeven (1.0x)')
        plt.legend(title='Origination Cohort')
        plt.tight_layout()
        plt.show()

    def plot_total_emi_summary(self, raw_df):
        cohort_summary = (
            raw_df.groupby('Cohort')[['Cohort_Total_Advance', 'Total EMI']]
            .sum()
        )

        # 2. Plot a grouped bar chart
        ax = cohort_summary.plot(kind='bar', figsize=(12, 6), width=0.8)

        # 3. Customize the chart for readability
        plt.title('Total Advance vs Total EMI by Cohort Group', fontsize=14, pad=15)
        plt.xlabel('Cohort Group', fontsize=12)
        plt.ylabel('Amount', fontsize=12)
        plt.xticks(rotation=45, ha='right')  # Rotates the dates/labels so they don't overlap
        plt.grid(axis='y', linestyle='--', alpha=0.7)  # Adds a soft background grid
        plt.tight_layout()
        plt.show()

    def plot_mob_cum_moic_shifted_mob(self):

        cohort_timestamps = self.moic_df['Cohort'].dt.to_timestamp()
        min_cohort_date = cohort_timestamps.min()
        self.moic_df['Cohort_Start_Index'] = (cohort_timestamps.dt.year - min_cohort_date.year) * 12 + (
                    cohort_timestamps.dt.month - min_cohort_date.month) + 1
        self.moic_df['Shifted_MOB'] = self.moic_df['MOB'] + self.moic_df['Cohort_Start_Index']-2
        BASELINE_MOIC = 0
        self.logger.info(f"\n{self.moic_df[['Cohort_Start_Index', 'Shifted_MOB']].drop_duplicates(subset=['Cohort_Start_Index'])}")
        def apply_flat_baseline(row):
            if row['Shifted_MOB'] <= row['Cohort_Start_Index']:
                return BASELINE_MOIC
            else:
                return row['Cumulative_MOIC']

        self.moic_df = pd.concat([self.moic_df, self.moic_df.loc[[self.moic_df.index[-1]]]], ignore_index=True)
        self.moic_df.loc[self.moic_df.index[-1], 'Shifted_MOB'] = 26
        self.moic_df['Visual_MOIC'] = self.moic_df.apply(apply_flat_baseline, axis=1)
        #unique_cohorts = self.moic_df['Cohort'].unique()
        #origin_rows = pd.DataFrame({
        #    'Cohort': unique_cohorts,
        #    'Shifted_MOB': 0,
        #    'Visual_MOIC': 0.0,
        #    'Cohort_Start_Index': 0
        #})

        final_plot_df = self.moic_df.copy()#pd.concat([origin_rows, self.moic_df], ignore_index=True)
        final_plot_df = final_plot_df.sort_values(by=['Cohort', 'Shifted_MOB'])
        self.logger.info(f"\n{final_plot_df.loc[final_plot_df.index[-2:], :]}")
        self.logger.info(f"Following is the Head of Table used for Plot generation")
        self.logger.info(f"{'-' * 15}  Table Head  {'-' * 15}\n  {final_plot_df.head(20)}")
        self.logger.info("-" * 15 + "End of Table" + "-" * 15)
        # --- 4. Plot the final visualization ---
        plt.figure(figsize=(11, 5))
        sns.lineplot(
            data=final_plot_df,
            x='Shifted_MOB',
            y='Visual_MOIC',  # Use the conditioned metric here
            hue='Cohort',
            palette='tab10',
            linewidth=2.5,
            marker=''  # Keeps lines sleek and clean without dots
        )

        # Styling configurations to match your target image exactly
        plt.title('Net MOIC', fontsize=16, weight='bold', color='#333333')
        #plt.title('SahajMobile: Cumulative MOIC by Vintage', fontsize=16, weight='bold')
        plt.xlabel('Months on Book (MOB)', fontsize=12)
        plt.ylabel('Cumulative MOIC (Collection / Advance)', fontsize=12)
        plt.axhline(1, color='red', linestyle='--', alpha=0.5, label='Breakeven (1.0x)')
        sns.despine()
        plt.grid(axis='y', linestyle='-', alpha=0.3)
        plt.legend(title='Origination Cohort', loc='upper center', bbox_to_anchor=(0.5, -0.15), frameon=False, ncol=5)
        plt.tight_layout()
        plt.savefig(self.net_moic_path)
        plt.show(block=True)

    def show_head(self):
        print(self.table.head())
        print("-" * 30)

    def run(self, input_path, output_path):
        self.set_cohort_summary_table(input_path)
        self.set_net_moic_path(output_path)
        self.create_cohort_mob()
        self.form_moic()
        self.form_cumulative_moic()
        self.logger.info("Start generating the Cohort Summary Table")
        self.generate_cohort_summary_table()
        self.logger.info("End of generation the Cohort Summary Table")
        self.logger.info("Start generating NET MOIC plot")
        self.plot_mob_cum_moic_shifted_mob()
        self.logger.info("End of generating NET MOIC plot")

