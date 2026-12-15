import numpy as np
import matplotlib.pyplot as plt
from historical_processing import process_historical_data
from HiringFunnelSimulation_analysis import plot_results

# Assumptions
# - Assumes a one-to-one ratios of recruitments to certificates (one recruitment = exactly one certificate)

# THINGS TO CHANGE
# - New vacancies are created with a Poisson distribution, we should get actual historical data
# - The first two iterations of the MC simulation do not really continue from the current state (i.e. 
# it does not account for hires already in the pipeline)

def main():
    
    # Trying different numbers of simulation
    N = [10, 20, 50, 100, 500, 1000]
    
    # Number of pay periods to simulate
    simulation_periods = 78 # 3 years
    
    # Array to store relative standard error results 
    RSE_results = np.zeros((len(N), simulation_periods + 1))
    
    # Run Monte Carlo Simulation
    trial = 0
    for n in N:
        RSE_results[trial, :] = run_simulation(n, simulation_periods)
        trial += 1
        
        
    ### Plot RSE vs Number of Simulations 
    
    pay_periods = np.arange(simulation_periods + 1)
    
    plt.figure(figsize=(10, 5))
    
    plt.plot(
        pay_periods,
        RSE_results[0, :] * 100,
        label="N = 10"
    )
    
    plt.plot(
        pay_periods,
        RSE_results[1, :] * 100,
        label="N = 20"
    )
    
    plt.plot(
            pay_periods,
            RSE_results[2, :] * 100,
            label="N = 50"
        )
    
    plt.plot(
            pay_periods,
            RSE_results[3, :] * 100,
            label="N = 100"
        )
    
    plt.plot(
            pay_periods,
            RSE_results[4, :] * 100,
            label="N = 500"
        )
    
    plt.plot(
                pay_periods,
                RSE_results[5, :] * 100,
                label="N = 1000"
            )
    
    plt.xlabel("Pay Period")
    plt.ylabel("Relative Standard Error (Percentage Points)")
    plt.title("Monte Carlo Relative Standard Error of Vacancy Rate")
    plt.grid()
    plt.legend()
    
    plt.show()
    
    plt.figure(figsize=(10, 5))
    
    plt.plot(N, RSE_results[:,-1])
    
    plt.xlabel("Number of Simulations")
    plt.ylabel("Relative Standard Error (Percentage Points)")
    plt.title("Monte Carlo Relative Standard Error of Vacancy Rate During Pay Period 78")
    plt.grid()
    plt.legend()
    
    plt.show()

    
def run_simulation(number_of_simulations, simulation_periods):
    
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
    average_new_vacancies_per_pp = 20
    
    # Set random seed
    rng = np.random.default_rng(42)
    
    
    ##### Scenario Parameters #####
    
    # For simulating GOVERNMENT SHUTDOWN (HIRING FREEZE)
    # Pay periods when a hiring freeze is in effect
    # hiring_freeze_periods = [20, 21, 22, 23]
    hiring_freeze_periods = []

    # For simulating End-of-Year increased departures
    # Pay periods when new vacancies increase
    # vacancy_spike_periods = [26, 52]
    vacancy_spike_periods = []

    # Multiplier applied to average new vacancies during the spike
    vacancy_spike_multiplier = 2.5
    
    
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
    rpa_to_appl_pp = historical["rpa_to_appl_pp"]
    appl_to_cert_pp = historical["appl_to_cert_pp"]
    cert_to_tjo_pp = historical["cert_to_tjo_pp"]
    tjo_to_eod_pp = historical["tjo_to_eod_pp"]
    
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
        
        # Initialize number of vacancies and store initial conditions in results
        current_vacancies = starting_vacancies
        vacancy_rate_results[simulation, 0] = (current_vacancies / total_positions)  
        vacancy_queue_results[simulation, 0] = starting_vacancies
        recruitment_pipeline_results[simulation, 0] = 0
        
        # Store vacancies waiting for recruitment initiation.
        vacancy_queue = [starting_vacancies]

        # Store recruitment actions currently in progress.
        recruitment_pipeline = []
        
        for period in range(simulation_periods):
            
            # Track hiring outcomes during this pay period
            # external_hires_completed = 0
            # internal_hires_completed = 0
            # total_hires_completed = 0
            
            # If period is during a vacancy spike period
            if period in vacancy_spike_periods:
                
                # Multiply by spike multiplier
                vacancy_rate_mean = (average_new_vacancies_per_pp * vacancy_spike_multiplier)
                
            # Otherwise, use historical mean
            else:
                vacancy_rate_mean = average_new_vacancies_per_pp

            # Generate new vacancies from employee departures
            new_vacancies = rng.poisson(vacancy_rate_mean)
            
            # Do not generate more vacancies than currently filled positions
            new_vacancies = min(new_vacancies, total_positions - current_vacancies)
            
            # Update total organizational vacancies
            current_vacancies += new_vacancies
            
            # Add new vacancies to vacancy queue
            vacancy_queue.append(new_vacancies)
                
            # Determine whether hiring is frozen this pay period
            if period in hiring_freeze_periods:

                # No new recruitment actions can be initiated
                recruitments_created = 0
                
                for recruitment in recruitment_pipeline:

                    # Shift future milestones forward by one pay period
                    if recruitment["period_applicantlist"] >= period:
                        recruitment["period_applicantlist"] += 1

                    if recruitment["period_cert"] >= period:
                        recruitment["period_cert"] += 1

                    if recruitment["period_tjo"] >= period:
                        recruitment["period_tjo"] += 1

                    if recruitment["period_eod"] >= period:
                        recruitment["period_eod"] += 1
                
            else:
                
                # Otherwise sample the number of recruitments from historical data       
                recruitments_created = rng.choice(recruitments_per_pp)
                
                # New vacancies that are ready to enter recruitment pipeline
                if period + 1 > vacancy_to_recruitment_delay:
                    eligible_vacancies = sum(vacancy_queue[:period + 1 - vacancy_to_recruitment_delay])
                else:
                    eligible_vacancies = 0
            
                # Cannot initiate more recruitments than eligible vacancies
                recruitments_created = min(recruitments_created, eligible_vacancies)
                
            # Sample all recruitment timelines for this pay period
            rpa_samples = rng.choice(rpa_to_appl_pp, size=recruitments_created)
            appl_samples = rng.choice(appl_to_cert_pp, size=recruitments_created)
            cert_samples = rng.choice(cert_to_tjo_pp, size=recruitments_created)
            eod_samples = rng.choice(tjo_to_eod_pp, size=recruitments_created)
            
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
                rpa_to_appl = rpa_samples[i]
                appl_to_cert = appl_samples[i]
                cert_to_tjo = cert_samples[i]
                tjo_to_eod = eod_samples[i]
                
                # Create recruitment dictionary
                recruitment = {
                    
                    "period_initiated": period,
                    
                    # Scheduled completion periods
                    "period_applicantlist": period + rpa_to_appl,
                    "period_cert": period + rpa_to_appl + appl_to_cert,
                    "period_tjo": period + rpa_to_appl + appl_to_cert + cert_to_tjo,
                    "period_eod": period + rpa_to_appl + appl_to_cert + cert_to_tjo + tjo_to_eod,
                    
                    # Hiring outcomes
                    "number_of_selections": None,
                    "number_of_hires": None,
                    "internal_hires": 0,
                    "external_hires": 0,
                    
                    # Prevent processing a completed action again
                    "resolved": False
                }
                
                # Add to recruitment pipeline
                recruitment_pipeline.append(recruitment)
                
            for recruitment in recruitment_pipeline:
                
                # Skip recruitment actions already completed
                if recruitment["resolved"]:
                    continue
                    
                if (recruitment["period_cert"] <= period and recruitment["number_of_selections"] is None):
                    
                    # Sample the number of selections from historical data
                    recruitment["number_of_selections"] = rng.choice(selections_per_recruitment)
                    
                    # If there are no selections, close recruitment
                    if recruitment["number_of_selections"] == 0:
                        
                        # Return unsuccessful recruitment to the vacancy queue
                        vacancy_queue[period + 1] += 1
                        
                        # Recruitment is finished
                        recruitment["resolved"] = True
                    
                # Generate number of hires for eligible selections
                if (not recruitment["resolved"] and recruitment["period_tjo"] <= period and recruitment["number_of_hires"] is None):

                    # Determine number of selections that become hires
                    recruitment["number_of_hires"] = rng.binomial(recruitment["number_of_selections"],stick_rate)
                    
                    # Cannot hire more people than there are vacancies
                    recruitment["number_of_hires"] = min(recruitment["number_of_hires"], current_vacancies)

                    # If there are no hires, close the recruitment 
                    if recruitment["number_of_hires"] == 0:
                        
                        # Return unsuccessful recruitment to the vacancy queue
                        vacancy_queue[period + 1] += 1
                        
                        # Close recruitment
                        recruitment["resolved"] = True
                        
                # Complete hires that reach EOD
                if (not recruitment["resolved"] and recruitment["period_eod"] <= period):
                    
                    # Determine number of internal hires
                    recruitment["internal_hires"] = rng.binomial(recruitment["number_of_hires"], internal_hire_probability)

                    # Calculate number of external hires
                    recruitment["external_hires"] = (recruitment["number_of_hires"] - recruitment["internal_hires"])
                    
                    # Close recruitment
                    recruitment["resolved"] = True
                    
                    # Remove additional hires from the vacancy queue is recruitment resulted in multiple hires
                    vacancy_queue[period + 1] -= (recruitment["number_of_hires"] - 1)
                    
                    # Add new vacancies to queue for interal hires
                    vacancy_queue[period + 1] += recruitment["internal_hires"]
                    
                    # Update number of vacancies for external hires
                    current_vacancies -= recruitment["external_hires"]
                    
                    # Track hires completed during this pay period
                    # total_hires_completed += recruitment["number_of_hires"]
                    # internal_hires_completed += recruitment["internal_hires"]
                    # external_hires_completed += recruitment["external_hires"]

            remaining_pipeline = []

            for recruitment in recruitment_pipeline:

                # Keep recruitment actions that have not reached EOD
                if (not recruitment["resolved"]):

                    remaining_pipeline.append(recruitment)
                    
                if recruitment["period_applicantlist"] > period:
                    applicantlist_results[simulation, period + 1] += 1

                elif recruitment["period_cert"] is not None and recruitment["period_cert"] > period:
                    certificate_results[simulation, period + 1] += 1

                elif recruitment["period_tjo"] is not None and recruitment["period_tjo"] > period:
                    tjo_results[simulation, period + 1] += 1

                elif recruitment["period_eod"] is not None and recruitment["period_eod"] > period:
                    eod_results[simulation, period + 1] += 1  

            recruitment_pipeline = remaining_pipeline
            
            # Record total vacancies waiting for recruitment
            vacancy_queue_results[simulation, period + 1] = sum(vacancy_queue)

            # Record total recruitment actions in progress
            recruitment_pipeline_results[simulation, period + 1] = len(recruitment_pipeline)    

            # Calculate vacancy rate
            vacancy_rate_results[simulation, period + 1] = (current_vacancies / total_positions)
            
            #### Print outputs for troubleshooting
            # print(
                # f"Period: {period + 1}, "
                # f"New Vacancies: {new_vacancies}, "
                # f"Total Hires: {total_hires_completed}, "
                # f"Internal Hires: {internal_hires_completed}, "
                # f"External Hires: {external_hires_completed}, "
                # f"Current Vacancies: {current_vacancies}"
            # ) 

    ##### Analyze and Plot Results #####
    
    results = plot_results(
        vacancy_rate_results,
        vacancy_queue_results,
        recruitment_pipeline_results,
        applicantlist_results,
        certificate_results,
        tjo_results,
        eod_results,
        simulation_periods,
        total_positions,
        starting_vacancies,
        number_of_simulations, 
    )
    
    return results["vacancy_rate_rse"]
    
if __name__ == "__main__":
    main()
