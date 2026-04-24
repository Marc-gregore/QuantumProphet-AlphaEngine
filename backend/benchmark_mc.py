import time
import numpy as np
from ai_tools.monte_carlo import run_monte_carlo_simulation

def benchmark():
    print("--- Monte Carlo Performance Benchmark ---")
    
    # Warmer run
    _ = run_monte_carlo_simulation(1.5, 1.2, num_simulations=1000)
    
    start_time = time.time()
    num_runs = 1
    sim_size = 10000
    
    for i in range(num_runs):
        _ = run_monte_carlo_simulation(
            xg_home=1.8, 
            xg_away=1.1,
            league_id=39,
            num_simulations=sim_size
        )
    
    end_time = time.time()
    avg_time = (end_time - start_time) / num_runs
    print(f"Average time for {sim_size} simulations: {avg_time:.4f} seconds")
    print(f"Simulations per second: {sim_size / avg_time:.0f}")

if __name__ == "__main__":
    benchmark()

