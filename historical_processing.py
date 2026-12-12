import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def process_historical_data(csv_file, pay_period_length):

    # Import historical hiring data
    data = pd.read_csv(csv_file)

    # Convert date columns to datetime format
    date_columns = [
        "RPA_Initiated_Date",
        "Cert_Issued_Date",
        "TJO_Accepted_Date",
        "EOD_Date",
        "Application_Closing_Date",
        "HR_Screening_Completed_Date"
    ]

    for column in date_columns:
        data[column] = pd.to_datetime(data[column], errors="coerce")
        
    # Total recruitments from historical data
    total_recruitments = len(data)

    # Determine the date range of the dataset
    start_date = data["RPA_Initiated_Date"].min()
    end_date = data["RPA_Initiated_Date"].max()

    total_days = (end_date - start_date).days + 1

    ##### Historical Recruitments per Pay Period #####

    recruitments_per_pp = []

    # Total Number of Pay Periods in the Historical Data
    number_of_periods = int(total_days / pay_period_length) + 1

    for period in range(number_of_periods):

        # Determine the start and end dates of the pay period
        period_start = start_date + pd.Timedelta(days=period * 14)
        period_end = period_start + pd.Timedelta(days=14)
        
        # Count recruitments initiated during this pay period
        count = 0

        for date in data["RPA_Initiated_Date"]:

            if date >= period_start and date < period_end:
                count = count + 1

        recruitments_per_pp.append(count)

    ##### Historical Hiring Funnel Statistics #####

    # Number of recruitment actions that resulted in at least one candidate being selected
    actions_with_selections = (data["Selections_TJOs"] > 0).sum()

    # Total number of individual candidates selected across all recruitment actions
    total_selections = data["Selections_TJOs"].sum()

    # Total number of candidates who reached their EOD date. This represents the total number of completed hires
    total_hires = data["Hired_EODs"].sum()

    # Percentage of recruitment actions that resulted in at least one candidate being selected
    selection_rate = actions_with_selections / total_recruitments

    # Percentage of individual selections that ultimately resulted in a completed hire
    stick_rate = total_hires / total_selections

    # AVerage number of completed hires per recruitment action
    overall_hiring_rate = total_hires / total_recruitments

    # Number of selections per recruitment action
    selections_per_recruitment = data["Selections_TJOs"].values.tolist()

    # Display the percentage of activity progressing through the different stages of the hiring process.
    print("\n HISTORICAL CONVERSION RATES")
    print("-----------------------------------")
    print(f"Recruitment selection rate: {selection_rate:.2%}")
    print(f"Temporary Job Offer to Hire stick rate: {stick_rate:.2%}")
    print(f"Average hires per recruitment action: {overall_hiring_rate:.2%}")


    ##### Hiring Timelines #####

    # Calculate time between each hiring stage
    data["RPA_to_Appl"] = (data["Application_Closing_Date"] - data["RPA_Initiated_Date"]).dt.days
    data["Appl_to_Cert"] = (data["Cert_Issued_Date"] - data["Application_Closing_Date"]).dt.days
    data["Cert_to_TJO"] = (data["TJO_Accepted_Date"] - data["Cert_Issued_Date"]).dt.days
    data["TJO_to_EOD"] = (data["EOD_Date"] - data["TJO_Accepted_Date"]).dt.days
    
    # Create separate lists for each hiring stage
    rpa_to_appl_pp = []
    appl_to_cert_pp = []
    cert_to_tjo_pp = []
    tjo_to_eod_pp = []
    
    for i in range(len(data)):

        # RPA initiation to application closing
        if pd.notna(data["RPA_to_Appl"].values[i]):
            days = data["RPA_to_Appl"].values[i]
            periods = int(np.ceil(days / pay_period_length))
            rpa_to_appl_pp.append(periods)

        # Application closing to certificate issuance
        if pd.notna(data["Appl_to_Cert"].values[i]):
            days = data["Appl_to_Cert"].values[i]
            periods = int(np.ceil(days / pay_period_length))
            appl_to_cert_pp.append(periods)

        # Certificate issuance to TJO acceptance
        if pd.notna(data["Cert_to_TJO"].values[i]):
            days = data["Cert_to_TJO"].values[i]
            periods = int(np.ceil(days / pay_period_length))
            cert_to_tjo_pp.append(periods)

        # TJO acceptance to EOD
        if pd.notna(data["TJO_to_EOD"].values[i]):
            days = data["TJO_to_EOD"].values[i]
            periods = int(np.ceil(days / pay_period_length))
            tjo_to_eod_pp.append(periods)

    historical_results = {

        # Recruitments per pay period 
        "recruitments_per_pp": recruitments_per_pp,

        # Hiring funnel rates
        "stick_rate": stick_rate,
        "selections_per_recruitment": selections_per_recruitment,
        
        # Hiring Funnel Timelines
        "rpa_to_appl_pp": rpa_to_appl_pp,
        "appl_to_cert_pp": appl_to_cert_pp,
        "cert_to_tjo_pp": cert_to_tjo_pp,
        "tjo_to_eod_pp": tjo_to_eod_pp
    }

    return historical_results
