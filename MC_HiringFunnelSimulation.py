import numpy as np
import matplotlib.pyplot as plt
from historical_processing import process_historical_data

# Important terminology:
# - Recruitment action: The hiring process initiated through an RPA.
# - Certificate: A list of eligible candidates referred to the hiring manager for consideration.
# - Selection: An individual candidate selected from a certificate.
# - Tentative Job Offer (TJO): A preliminary job offer extended to a selected candidate.
# - Entry on Duty (EOD): The date a selected candidate officially begins employment.

# Assumptions
# - Assumes a one-to-one ratios of recruitments to certificates (one recruitment = exactly one certificate)

# THINGS TO CHANGE
# - New vacancies are created with a Poisson distribution, we should get actual historical data
# - The first two iterations of the MC simulation do not really continue from the current state (i.e. 
# it does not account for hires already in the pipeline)

def main():
    
    ##### Simulation Parameters and Initial Conditions #####
    
    # Pay period is 14 days
    pay_period_length = 14

    # Number of authorized positions in the Coast Guard
    total_positions = 10000 

    # Percentage of authorized positions that are currently vacant
    starting_vacancy_rate = 0.22 

    # Calculate the initial number of vacant positions
    starting_vacancies = int(total_positions * starting_vacancy_rate)

    # Probability that a hire is internal
    internal_hire_probability = 0.42 

    # Number of pay periods between a new vacancy and recruitment process started
    vacancy_to_recruitment_delay = 1 

    # New vacancy generation
    average_new_vacancies_per_pp = 36

    # Number of pay periods to simulate
    simulation_periods = 78 # 3 years

    # Number of Monte Carlo simulations
    number_of_simulations = 100
    
    
    ##### Import and Process Historical Data #####

    # Process historical hiring data
    historical_data_file = "synthetic_federal_hiring_data.csv"
    historical = process_historical_data(historical_data_file, pay_period_length)

    # Historical number of recruitments per pay period
    recruitments_per_pp = historical["recruitments_per_pp"]
    
    # Array of selections per recruitment
    selections_per_recruitment = historical["selections_per_recruitment"]
    
    # Probability a selection results in a hire
    stick_rate = historical["stick_rate"]
    
    # Historical hiring timeline  by pay periods
    historical_timelines_pp = historical["historical_timelines_pp"]
    
    
    ##### Arrays to Store Simulation Results #####

    # Vacancy rate after each pay period across all simulations
    vacancy_rate_results = np.zeros((number_of_simulations, simulation_periods + 1))
    
    # Array to store the number of vacancies in vacancy queue in each pay period across all simulations
    vacancy_queue_results = np.zeros((number_of_simulations, simulation_periods + 1))
    
    # Array to store the number of recruitments in the recruitment pipeline in each pay period across all simulations
    recruitment_pipeline_results = np.zeros((number_of_simulations, simulation_periods + 1))
    
    # Recruitment pipeline results by stage for visualizations
    applicantlist_results = np.zeros((number_of_simulations, simulation_periods + 1))
    certificate_results = np.zeros((number_of_simulations, simulation_periods + 1))
    tjo_results = np.zeros((number_of_simulations, simulation_periods + 1))
    eod_results = np.zeros((number_of_simulations, simulation_periods + 1))
    
    
    ##### Monte Carlo Simulation #####

    for simulation in range(number_of_simulations):
        
        print(simulation)
        
        # Initialize number of vacancies
        current_vacancies = starting_vacancies
        vacancy_rate_results[simulation, 0] = (current_vacancies / total_positions)
        
        # Store vacancies waiting for recruitment initiation.
        vacancy_queue = [starting_vacancies]

        # Store recruitment actions currently in progress.
        recruitment_pipeline = []
        
        for period in range(simulation_periods):

            # Generate new vacancies from employee departures
            new_vacancies = np.random.poisson(average_new_vacancies_per_pp)
            vacancy_queue.append(new_vacancies)

            # New vacancies that are ready to enter recruitment pipeline
            if period + 1 > vacancy_to_recruitment_delay:
                 eligible_vacancies = sum(vacancy_queue[:period + 1 - vacancy_to_recruitment_delay])
            else:
                eligible_vacancies = 0
                
            # Sample the number of recruitments from historical data
            recruitments_created = np.random.choice(recruitments_per_pp)
            
            # Cannot initiate more recruitments than eligible vacancies
            recruitments_created = min(recruitments_created, eligible_vacancies)
            
            # Remove recruited vacancies from the vacancy queue, starting with the oldest
            remaining_recruitments = recruitments_created
            
            # Iterate over vacancy queue
            for i in range(period + 1 - vacancy_to_recruitment_delay):
                
                # Initiate recruitments for eligble vacancies
                vacancies_recruited = min(vacancy_queue[i], remaining_recruitments)
                
                # Subtract initiated recruitments from queue 
                vacancy_queue[i] -= vacancies_recruited
                remaining_recruitments -= vacancies_recruited

                if remaining_recruitments == 0:
                    break

            # Create new recruitment actions
            for i in range(recruitments_created):
                
                # Randomly select a historical recruitment timeline
                eta1= np.random.randint(len(historical_timelines_pp))
                stage_durations = historical_timelines_pp[eta1]
                
                # Create recruitment dictionary
                recruitment = {
                    
                    "period_initiated": period,
                    
                    # Sampled stage durations
                    "rpa_to_appl_duration": stage_durations[0],
                    "appl_to_cert_duration": stage_durations[1],
                    "cert_to_tjo_duration": stage_durations[2],
                    "tjo_to_eod_duration": stage_durations[3],
                    
                    # Scheduled completion periods
                    "period_applicantlist": period + stage_durations[0],
                    "period_cert": None,
                    "period_tjo": None,
                    "period_eod": None,
                    
                    # Hiring outcomes
                    "number_of_selections": 0,
                    "number_of_hires": 0,
                    "internal_hires": 0,
                    "external_hires": 0
                }
                
                # Add to recruitment pipeline
                recruitment_pipeline.append(recruitment)
                
            for recruitment in recruitment_pipeline:
                
                # Advance recruitments where Applicant List has been created
                if (recruitment["period_applicantlist"] <= period and recruitment["period_cert"] is None):
                    
                    # Update Certificate period
                    recruitment["period_cert"] = recruitment["period_applicantlist"] + recruitment["appl_to_cert_duration"]
                
                # Generate selections for eligible recruitments                
                if (recruitment["period_cert"] is not None and recruitment["period_cert"] <= period and recruitment["period_tjo"] is None):
                    
                    # Sample the number of selections from historical data
                    recruitment["number_of_selections"] = np.random.choice(selections_per_recruitment)
                    
                    # Update TJO period
                    recruitment["period_tjo"] = recruitment["period_cert"] + recruitment["cert_to_tjo_duration"]
                    
                # Generate TJOs for eligible selections
                if (recruitment["period_tjo"] is not None and recruitment["period_tjo"] <= period and recruitment["period_eod"] is None):

                    # Determine number of selections that become hires
                    recruitment["number_of_hires"] = np.random.binomial(recruitment["number_of_selections"],stick_rate)

                    # If there are no hires, close the recruitment 
                    if recruitment["number_of_hires"] == 0:
                        recruitment["period_eod"] = period
                        
                    else:
                        # Update EOD period
                        recruitment["period_eod"] = (recruitment["period_tjo"] + recruitment["tjo_to_eod_duration"])
                        
                # Complete hires that reach EOD
                if (recruitment["period_eod"] is not None and recruitment["period_eod"] <= period):
                    
                    # Cannot hire more people than there are vacancies
                    recruitment["number_of_hires"] = min(recruitment["number_of_hires"], current_vacancies)
                    
                    # Determine number of internal hires
                    recruitment["internal_hires"] = np.random.binomial(recruitment["number_of_hires"], internal_hire_probability)

                    # Calculate number of external hires
                    recruitment["external_hires"] = (recruitment["number_of_hires"] - recruitment["internal_hires"])

                    # Update number of vacancies for external hires
                    current_vacancies -= recruitment["external_hires"]

                    # Add new vacancies to queue for interal hires
                    vacancy_queue[period] += recruitment["internal_hires"]


            remaining_pipeline = []

            for recruitment in recruitment_pipeline:

                # Keep recruitment actions that have not reached EOD
                if (recruitment["period_eod"] is None or recruitment["period_eod"] > period):

                    remaining_pipeline.append(recruitment)

            recruitment_pipeline = remaining_pipeline
            
            # Record total vacancies waiting for recruitment
            vacancy_queue_results[simulation, period + 1] = sum(vacancy_queue)

            # Record total recruitment actions in progress
            recruitment_pipeline_results[simulation, period + 1] = len(recruitment_pipeline)    
            
            # Count recruitment actions in each pipeline stage
            for recruitment in recruitment_pipeline:

                if recruitment["period_applicantlist"] > period:
                    applicantlist_results[simulation, period + 1] += 1

                elif recruitment["period_cert"] is not None and recruitment["period_cert"] > period:
                    certificate_results[simulation, period + 1] += 1

                elif recruitment["period_tjo"] is not None and recruitment["period_tjo"] > period:
                    tjo_results[simulation, period + 1] += 1

                elif recruitment["period_eod"] is not None and recruitment["period_eod"] > period:
                    eod_results[simulation, period + 1] += 1        

            # Calculate vacancy rate
            vacancy_rate_results[simulation, period + 1] = (current_vacancies / total_positions)

    # ============================================================
    # ANALYZE MONTE CARLO RESULTS
    # ============================================================

    # Calculate average vacancy rate across all simulations
    average_vacancy_rate = np.mean(vacancy_rate_results, axis=0)

    # Calculate standard deviation across all simulations
    vacancy_rate_std = np.std(vacancy_rate_results, axis=0)
    
    # Average vacancy queue and recruitment pipeline
    average_vacancy_queue = np.mean(vacancy_queue_results, axis=0)
    average_recruitment_pipeline = np.mean(recruitment_pipeline_results, axis=0)

    # Average recruitment actions by stage
    average_applicantlist = np.mean(applicantlist_results, axis=0)
    average_certificate = np.mean(certificate_results, axis=0)
    average_tjo = np.mean(tjo_results, axis=0)
    average_eod = np.mean(eod_results, axis=0)

    # Average vacancy rate
    average_vacancy_rate = np.mean(vacancy_rate_results, axis=0)

    # ============================================================
    # PLOT SIMULATION RESULTS
    # ============================================================

    pay_periods = np.arange(simulation_periods + 1)
    
    plt.figure(figsize=(10, 6))

    plt.stackplot(
        pay_periods,
        average_applicantlist,
        average_certificate,
        average_tjo,
        average_eod,
        labels=[
            "Awaiting Applicant List",
            "Awaiting Certificate",
            "Awaiting TJO",
            "Awaiting EOD"
        ],
        alpha=0.8
    )

    plt.xlabel("Pay Period")
    plt.ylabel("Number of Recruitment Actions")
    plt.title("Average Recruitment Pipeline by Stage")

    plt.legend(loc="upper left")
    plt.grid(alpha=0.3)

    plt.tight_layout()
    plt.show()
    

    plt.figure(figsize=(10, 6))

    plt.plot(
        pay_periods,
        average_vacancy_queue,
        label="Vacancies Waiting for Recruitment"
    )

    plt.plot(
        pay_periods,
        average_recruitment_pipeline,
        label="Recruitment Actions in Progress"
    )

    plt.xlabel("Pay Period")
    plt.ylabel("Average Number")
    plt.title("Vacancy Queue vs. Recruitment Pipeline")

    plt.legend()
    plt.grid(alpha=0.3)

    plt.tight_layout()
    plt.show()
    
    # Calculate 5th and 95th percentile vacancy rates
    lower_percentile = np.percentile(vacancy_rate_results, 5, axis=0)
    upper_percentile = np.percentile(vacancy_rate_results, 95, axis=0)

    plt.figure(figsize=(10, 6))

    # Plot average vacancy rate
    plt.plot(
        pay_periods,
        average_vacancy_rate * 100,
        label="Average Vacancy Rate"
    )

    # Plot uncertainty range
    plt.fill_between(
        pay_periods,
        lower_percentile * 100,
        upper_percentile * 100,
        alpha=0.2,
        label="5th–95th Percentile"
    )

    # Plot initial vacancy rate
    plt.axhline(
        starting_vacancies / total_positions * 100,
        linestyle="--",
        label="Initial Vacancy Rate"
    )

    plt.xlabel("Pay Period")
    plt.ylabel("Vacancy Rate (%)")
    plt.title("Monte Carlo Simulation: Vacancy Rate Over Time")

    plt.legend()
    plt.grid(alpha=0.3)

    plt.tight_layout()
    plt.show()

    plt.figure(figsize=(10, 5))

    plt.plot(
        pay_periods,
        average_vacancy_rate * 100,
        label="Average Vacancy Rate"
    )

    plt.xlabel("Pay Period")
    plt.ylabel("Vacancy Rate (%)")
    plt.title("Projected Organizational Vacancy Rate")
    plt.grid()
    plt.legend()

    plt.show()

if __name__ == "__main__":
    main()
