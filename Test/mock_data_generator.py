import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_dummy_test_data(n_assets: int = 1000, start: int=1, end: int=2) -> pd.DataFrame:
    np.random.seed(42)
    asset_ids = np.arange(n_assets) + 1
    origination_dates = pd.to_datetime('01-01-2023') + pd.to_timedelta(np.random.randint(0, 180, n_assets),
                                                                       unit='D')
    advances = np.random.choice([15000, 20000, 25000], n_assets)  # Loan amounts

    records = []
    for aid, o_date, adv in zip(asset_ids, origination_dates, advances):
        # Each user makes 3-6 random payments
        num_payments = np.random.randint(start, end)
        for i in range(num_payments):
            pay_date = o_date + pd.to_timedelta((i + 1) * 30 + np.random.randint(-5, 5), unit='D')
            pay_amt = (adv / 5)  # Rough EMI amount

            records.append({
                'Asset ID': aid,
                'Origination Date': pd.to_datetime(o_date.strftime("%m-%d-%Y")),
                'Total Advance': adv,
                'Total EMI': adv * 1.2,  # Interest assumption
                'Payment Date': pd.to_datetime(pay_date.strftime("%m-%d-%Y")),
                'Payment Amount': pay_amt
            })

    return pd.DataFrame(records)

def create_fake_dataset():
    np.random.seed(42)
    num_rows = 100
    start_date = datetime(2025, 1, 1)
    origination_dates = [start_date + timedelta(days=int(np.random.randint(0, 30))) for _ in range(num_rows)]
    payment_dates = [orig_date + timedelta(days=int(np.random.randint(30, 365))) for orig_date in origination_dates]

    f1_data = {
        "Asset ID": [f"AST-{1000 + i}" for i in range(num_rows)],
        "Origination Date": [d.strftime("%m-%d-%Y") for d in origination_dates],
        "Total Advance": np.round(np.random.uniform(5000, 50000, num_rows), 2),
        "Total EMI": np.random.randint(12, 60, num_rows),
        "Payment Date": [d.strftime("%m-%d-%Y") for d in payment_dates],
        "Payment Amount": np.round(np.random.uniform(200, 2500, num_rows), 2)
    }

    return pd.DataFrame(f1_data)


def inject_corruption(original_df):
    # Assuming 'records' is your list of dicts, convert it to a DataFrame first
    df_corrupt = original_df.copy()
    valid_row_copy = df_corrupt.iloc[0].copy()

    df_corrupt.loc[1, 'Origination Date'] = pd.to_datetime(datetime(2026, 6, 1).date().strftime("%m-%d-%Y"))
    df_corrupt.loc[1, 'Payment Date'] = pd.to_datetime(datetime(2026, 1, 1).date().strftime("%m-%d-%Y"))

    df_corrupt.loc[3, 'Payment Amount'] = -500.00
    df_corrupt.loc[5, 'Payment Date'] = pd.to_datetime(datetime(2027, 12, 25).date().strftime("%m-%d-%Y"))
    #print(f"✅ Injection Complete. DataFrame size expanded to {len(df_corrupt)} rows.")
    df_corrupt = pd.concat([df_corrupt, original_df.loc[[0]]], ignore_index=True)
    #print(f"✅ Injection Complete. DataFrame size expanded to {len(df_corrupt)} rows.")
    return df_corrupt

def get_dummy_data_records():
    test_records = [
        # 1. Completely Valid Baseline Row
        {'Asset ID': 101, 'Origination Date': '2026-01-01', 'Total Advance': 1000, 'Total EMI': 1200,
         'Payment Date': '2026-02-01', 'Payment Amount': 200.0},

        # 2. Anomaly: Origination Date > Payment Date (Invalid Timeline)
        {'Asset ID': 101, 'Origination Date': '2026-01-01', 'Total Advance': 1000, 'Total EMI': 1200,
         'Payment Date': '2026-03-01', 'Payment Amount': 200.0},

        # 3. Anomaly: Abnormal String Format (Needs format parsing repair)
        {'Asset ID': 101, 'Origination Date': '2026-01-01', 'Total Advance': 1000, 'Total EMI': 1200,
         'Payment Date': '2026-04-01', 'Payment Amount': 200.0},

        # 4. Anomaly: Missing Payment Values (NaN / None)
        {'Asset ID': 104, 'Origination Date': '2026-01-01', 'Total Advance': 1000, 'Total EMI': 1200,
         'Payment Date': '2026-02-01', 'Payment Amount': np.nan},

        # 5. Completely Valid Baseline Row (Duplicate seed target)
        {'Asset ID': 104, 'Origination Date': '2026-01-01', 'Total Advance': 1000, 'Total EMI': 1200,
         'Payment Date': '2026-04-01', 'Payment Amount': 200.0},

        # 6. Anomaly: Exact duplicate structural copy of row 5
        {'Asset ID': 104, 'Origination Date': '2026-01-01', 'Total Advance': 1000, 'Total EMI': 1200,
         'Payment Date': '2026-06-01', 'Payment Amount': 200.0}
    ]
    return test_records

if __name__ == '__main__':
    df = generate_dummy_test_data(6)
    df_corrupt = inject_corruption(df)
    #print(df.head(6))
    print(df_corrupt.head(7))

