# SahajMobile: Cohort Vintage Performance Tracking Pipeline

An automated data validation and cohort analysis engine built in Python. This python project is developed to analyze one
of the most important metrics that SahajMobile use is MOIC. Using the available data this module solve the following formulas:
Payment MOIC = Payment collected in the period / Total advance of the cohort 
Cumulative MOIC = Cumulative payment collected to date / Total advance of the cohort

##  Pipeline Overview
1. **Ingestion & Validation**: `CohortDataLoader` securely streams files from parameters defined in a YAML configuration 
    structure, dropping duplicate records, broken timestamp text data, or inverted timeline logs and 
    inject missing payment amount.
2. **Cohort Analysis**: `CohortSummary` groups transaction records, sums multi-period payments by grouping assets loaned 
    out on the same origination day to calculate periodic payment amount.
3. **Summary Table Generation and Visualization**: Cumulative payment amount upto a certain date starting from the initial
     are charted for visualization and analysis

---

## 🛠️ Project File Structure
```text
sahaj_assignment/
│   pyproject.toml
│   README.md
│   requirements.txt
│   __init__.py
│
│
├───Data
│   └───sahaj_data
│           cleaned_data.csv
│           cohort_summary_table.csv
│           Installment_shorter_sampled.csv
│           NET_MOIC.png
│
├───src
│   │   cohort_data_loader.py
│   │   cohort_moic_summary.py
│   │   config.yaml
│   │   logger_config.yaml
│   │   logger_module.py
│   │   logtest.log
│   │   main.py
│   │   __init__.py
│   
│
├───Test
│   │   mock_data_generator.py
│   │   test_cohort_data_loader.py
│   │   test_cohort_moic_summary.py
│   │   __init__.py
```
---

## Configuration Setup

### Dependency Resolution
You may need to run the following command in project root to resolve the dependency issues.
```bash
python -m pip install -r requirements.txt
```

### File Context Mapping (`config.yml`)
Input data file are kept in a directory inside project root. Generated files are written down in the same directory.

```yaml
source_data:
  Datapath_input: Data\sahaj_data
  Datapath_output: Data\sahaj_data
  
  file_name: "Installment_shorter_sampled.csv"
```

### Execution Logging Core (`logger_config.yaml`)
To force the system to cleanly purge logs and recreate a fresh tracking trail on each run instead of appending endlessly, 
    declare `mode: 'w'` inside your handlers mapping.

```yaml
version: 1
handlers:
  file_handler:
    class: logging.FileHandler
    level: INFO
    filename: logs/app_execution.log
    mode: 'w'   # Overwrites and creates fresh execution files automatically
```

### Log File Information
The generated log file inside project_root/src/logtest.log contains the detail execution history of the pipeline.

---

## Execution & Pipeline Blueprint

Initialize and pipe elements sequentially using this streamlined execution workflow inside your main module script
main module has a pipeline. that pipeline has two component modules `CohortDataLoader` and `CohortSummary`. main module
run them sequentially. Each component module has their own pipeline that runs recursively.

To run the main module. You have to CD into src directory inside project root. then run the following command
```bash
python main.py
```
---

## Running the Custom Native Test Suite

This workflow relies on heavily Python validation scripts leveraging native `assert` statements and unittest suite. 
This means you can evaluate framework functionality instantly without setting up heavy external frameworks or test libraries.

To verify file validation handling (invalid dates, invalid payment or missing payments, duplicates, or missing cells), 
you have to CD into Test directory inside project root then run the following commands

```bash
python test_cohort_data_loader.py
python test_chort_moic_summary.py
```

## Outputs
The outputs are available inside project root Data\sahaj_data directory:
Cleaned dataset after removing issues and problems with data columns are stored in cleaned_data.csv.

```yaml
  Datapath_output: Data\sahaj_data  
  file_name: "cleaned_data.csv"
```
Cohort summary table is stored in cohort_summary_table.csv file. it contains the periodic Payment_MOIC estimation along 
with the cumulative MOIC side by side for each cohort group.

```yaml
  Datapath_output: Data\sahaj_data  
  file_name: "cohort_summary_table.csv"
```
Finally, the NET_MOIC chart and visualization for each cohort origination date is in the png file NET_MOIC.png

```yaml
  Datapath_output: Data\sahaj_data  
  file_name: "NET_MOIC.png"
```

Output
