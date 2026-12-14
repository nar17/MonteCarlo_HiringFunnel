import numpy as np
import matplotlib.pyplot as plt

def plot_results(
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
    number_of_simulations
):
    
    # Calculate average vacancy rate across all simulations
    average_vacancy_rate = np.mean(vacancy_rate_results, axis=0)

    # Calculate standard deviation across all simulations
    vacancy_rate_std = np.std(vacancy_rate_results, axis=0)

   #############################################
   
    # Calculate standard error 
    vacancy_rate_se = vacancy_rate_std / np.sqrt(number_of_simulations)
    
    # Calculate relative standard error
    vacancy_rate_rse = vacancy_rate_se / average_vacancy_rate

    ##### PLOT MONTE CARLO STANDARD ERROR #####

    pay_periods = np.arange(simulation_periods + 1)

    plt.figure(figsize=(10, 5))
    
    plt.plot(
        pay_periods,
        vacancy_rate_se * 100,
        label="Monte Carlo Standard Error"
    )
    
    plt.axhline(
        y=0.10,
        linestyle="--",
        label="Illustrative Precision Target (0.10 percentage points)"
    )
    
    plt.xlabel("Pay Period")
    plt.ylabel("Standard Error (Percentage Points)")
    plt.title("Monte Carlo Standard Error of Vacancy Rate")
    plt.grid()
    plt.legend()
    
    plt.show()
    
    
    ##### PRINT FINAL-PERIOD PRECISION #####
    
    print("\nMONTE CARLO PRECISION")
    print("-----------------------------------")
    print(f"Number of simulations: {number_of_simulations}")
    print(f"Final average vacancy rate: {average_vacancy_rate[-1] * 100:.3f}%")
    print(f"Final standard deviation: {vacancy_rate_std[-1] * 100:.3f} percentage points")
    print(f"Final standard error: {vacancy_rate_se[-1] * 100:.3f} percentage points")
    #####################################
    
    # Average vacancy queue and recruitment pipeline
    average_vacancy_queue = np.mean(vacancy_queue_results, axis=0)
    average_recruitment_pipeline = np.mean(recruitment_pipeline_results, axis=0)

    # Average recruitment actions by stage
    average_applicantlist = np.mean(applicantlist_results, axis=0)
    average_certificate = np.mean(certificate_results, axis=0)
    average_tjo = np.mean(tjo_results, axis=0)
    average_eod = np.mean(eod_results, axis=0)
    

    ##### Plot Simulation Results #####

    # Generate pay period numbers for x-axis
    pay_periods = np.arange(simulation_periods + 1)
    
    # Plot Recruitment Pipeline by Stage in the Hiring Funnel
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
    

    # Plot Number of Vacancies in Queue and Number of Recruitments in Pipeline 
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
    
    
    # Plot Average Vacancy Rate with 5th and 95th Percentile
    plt.figure(figsize=(10, 6))
    
    # Calculate 5th and 95th percentile vacancy rates
    lower_percentile = np.percentile(vacancy_rate_results, 5, axis=0)
    upper_percentile = np.percentile(vacancy_rate_results, 95, axis=0)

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

    plt.xlabel("Pay Period")
    plt.ylabel("Vacancy Rate (%)")
    plt.title("Monte Carlo Simulation: Vacancy Rate Over Time")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.show()
    
    return {
        "average_vacancy_rate": average_vacancy_rate,
        "vacancy_rate_std": vacancy_rate_std,
        "lower_percentile": lower_percentile,
        "upper_percentile": upper_percentile,
        "average_vacancy_queue": average_vacancy_queue,
        "average_recruitment_pipeline": average_recruitment_pipeline,
        "average_applicantlist": average_applicantlist,
        "average_certificate": average_certificate,
        "average_tjo": average_tjo,
        "average_eod": average_eod,
        "vacancy_rate_rse": vacancy_rate_rse
    }
