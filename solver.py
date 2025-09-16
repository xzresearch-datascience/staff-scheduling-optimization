import csv
import random
import math
import copy
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Tuple

# Configure verbose logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('optimization.log'),
        logging.StreamHandler()
    ]
)

class Shift:
    def __init__(self, start_time: str, break_start: str, break_end: str, end_time: str):
        self.start_time = start_time
        self.break_start = break_start
        self.break_end = break_end
        self.end_time = end_time
        self.working_slots = self._get_working_slots()
    
    def _get_working_slots(self) -> List[str]:
        """Get all time slots when workers are present (excluding break)"""
        slots = []
        
        # Parse start and end times
        start_hour = int(self.start_time.split(':')[0])
        start_min = int(self.start_time.split(':')[1])
        end_hour = int(self.end_time.split(':')[0])
        end_min = int(self.end_time.split(':')[1])
        break_start_hour = int(self.break_start.split(':')[0])
        break_end_hour = int(self.break_end.split(':')[0])
        
        # Generate 30-minute slots
        current_hour = start_hour
        current_min = start_min
        
        while (current_hour < end_hour) or (current_hour == end_hour and current_min < end_min):
            # Check if current time is not during break
            if not (break_start_hour <= current_hour < break_end_hour):
                slots.append(f"{current_hour:02d}:{current_min:02d}")
            
            # Increment by 30 minutes
            current_min += 30
            if current_min >= 60:
                current_min = 0
                current_hour += 1
        
        return slots
    
    def __str__(self):
        return f"Shift({self.start_time}-{self.end_time}, break:{self.break_start}-{self.break_end})"

class StaffScheduleSolver:
    def __init__(self, csv_file: str):
        logging.info(f"Initializing StaffScheduleSolver with CSV file: {csv_file}")
        self.csv_file = csv_file
        self.demand_data = self._load_demand_data()
        self.shifts = self._generate_shifts()
        self.solution = {}  # {day: {shift_id: num_workers}}
        logging.info(f"Loaded {len(self.demand_data)} days of demand data and {len(self.shifts)} shift templates")
        
    def _load_demand_data(self) -> Dict[str, Dict[str, int]]:
        """Load demand data from CSV file"""
        demand = {}
        with open(self.csv_file, 'r', newline='', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                date = row['date']
                time = row['time'][:5]  # Keep HH:MM format
                workers_needed = int(row['demand'])
                
                if date not in demand:
                    demand[date] = {}
                demand[date][time] = workers_needed
        
        return demand
    
    def _generate_shifts(self) -> List[Shift]:
        """Generate all possible 9-hour shifts with 1-hour break in the middle"""
        shifts = []
        
        # Generate shifts starting every hour from 00:00 to 15:00 (to end by 24:00)
        for start_hour in range(16):  # 0 to 15
            start_time = f"{start_hour:02d}:00"
            
            # Break starts 4 hours after shift start (middle of 9-hour shift)
            break_start_hour = start_hour + 4
            break_start = f"{break_start_hour:02d}:00"
            break_end = f"{break_start_hour + 1:02d}:00"
            
            # Shift ends 9 hours after start
            end_hour = start_hour + 9
            if end_hour < 24:  # Only create shifts that end within the day
                end_time = f"{end_hour:02d}:00"
                shifts.append(Shift(start_time, break_start, break_end, end_time))
        
        return shifts
    
    def _calculate_coverage(self, day: str, solution: Dict[int, int]) -> Dict[str, int]:
        """Calculate how many workers are covering each time slot for a given day"""
        coverage = {}
        
        # Initialize all time slots with 0 coverage
        if day in self.demand_data:
            for time_slot in self.demand_data[day]:
                coverage[time_slot] = 0
        
        # Add coverage from each shift
        for shift_id, num_workers in solution.items():
            shift = self.shifts[shift_id]
            for time_slot in shift.working_slots:
                if time_slot in coverage:
                    coverage[time_slot] += num_workers
        
        return coverage
    
    def _evaluate_solution(self) -> Tuple[int, int]:
        """Evaluate solution quality: (total_understaffing, total_overstaffing)"""
        total_understaffing = 0
        total_overstaffing = 0
        
        for day in self.demand_data:
            if day in self.solution:
                coverage = self._calculate_coverage(day, self.solution[day])
                
                for time_slot, demand in self.demand_data[day].items():
                    covered = coverage.get(time_slot, 0)
                    if covered < demand:
                        total_understaffing += demand - covered
                    elif covered > demand:
                        total_overstaffing += covered - demand
        
        return total_understaffing, total_overstaffing
    
    def _generate_random_solution(self) -> Dict[str, Dict[int, int]]:
        """Generate a random initial solution"""
        solution = {}
        
        for day in self.demand_data:
            solution[day] = {}
            # Randomly assign 0-5 workers to each shift
            for shift_id in range(len(self.shifts)):
                solution[day][shift_id] = random.randint(0, 5)
        
        return solution
    
    def _local_search_improvement(self, solution: Dict[str, Dict[int, int]]) -> Dict[str, Dict[int, int]]:
        """Improve solution using local search"""
        improved_solution = copy.deepcopy(solution)
        
        for day in improved_solution:
            # Try small adjustments to each shift
            for shift_id in range(len(self.shifts)):
                current_workers = improved_solution[day][shift_id]
                
                # Try increasing/decreasing workers by 1
                for delta in [-1, 1]:
                    if current_workers + delta >= 0:
                        # Test this change
                        test_solution = copy.deepcopy(improved_solution)
                        test_solution[day][shift_id] = current_workers + delta
                        
                        # Calculate improvement
                        old_coverage = self._calculate_coverage(day, improved_solution[day])
                        new_coverage = self._calculate_coverage(day, test_solution[day])
                        
                        old_penalty = self._calculate_day_penalty(day, old_coverage)
                        new_penalty = self._calculate_day_penalty(day, new_coverage)
                        
                        if new_penalty < old_penalty:
                            improved_solution[day][shift_id] = current_workers + delta
        
        return improved_solution
    
    def _calculate_day_penalty(self, day: str, coverage: Dict[str, int]) -> int:
        """Calculate penalty for a single day"""
        penalty = 0
        for time_slot, demand in self.demand_data[day].items():
            covered = coverage.get(time_slot, 0)
            if covered < demand:
                penalty += (demand - covered) * 10  # Heavy penalty for understaffing
            elif covered > demand:
                penalty += (covered - demand) * 1   # Light penalty for overstaffing
        return penalty
    
    def solve_genetic_algorithm(self, population_size: int = 100, generations: int = 500) -> Dict[str, Dict[int, int]]:
        """Solve using genetic algorithm"""
        logging.info(f"Starting Genetic Algorithm optimization")
        logging.info(f"Parameters - Population: {population_size}, Generations: {generations}")
        print(f"Solving with Genetic Algorithm...")
        print(f"Population: {population_size}, Generations: {generations}")
        
        # Initialize population
        population = []
        for _ in range(population_size):
            solution = self._generate_random_solution()
            population.append(solution)
        
        best_solution = None
        best_fitness = float('inf')
        
        for generation in range(generations):
            # Evaluate fitness for each solution
            fitness_scores = []
            for solution in population:
                self.solution = solution
                understaffing, overstaffing = self._evaluate_solution()
                fitness = understaffing * 10 + overstaffing * 1  # Understaffing 10x penalty vs overstaffing
                fitness_scores.append(fitness)
                
                if fitness < best_fitness:
                    best_fitness = fitness
                    best_solution = copy.deepcopy(solution)
            
            # Selection and crossover (simplified)
            new_population = []
            
            # Keep best solutions
            sorted_indices = sorted(range(len(fitness_scores)), key=lambda i: fitness_scores[i])
            for i in range(population_size // 4):  # Keep top 25%
                new_population.append(copy.deepcopy(population[sorted_indices[i]]))
            
            # Generate new solutions through mutation
            while len(new_population) < population_size:
                parent = copy.deepcopy(population[sorted_indices[random.randint(0, population_size // 2)]])
                # Mutate
                for day in parent:
                    for shift_id in range(len(self.shifts)):
                        if random.random() < 0.1:  # 10% mutation rate
                            change = random.randint(-2, 2)
                            parent[day][shift_id] = max(0, parent[day][shift_id] + change)
                new_population.append(parent)
            
            population = new_population
            
            if generation % 20 == 0:
                print(f"Generation {generation}: Best fitness = {best_fitness}")
        
        self.solution = best_solution
        return best_solution
    
    def solve_simulated_annealing(self, initial_temp: float = 5000, cooling_rate: float = 0.995, min_temp: float = 0.01) -> Dict[str, Dict[int, int]]:
        """Solve using simulated annealing with enhanced neighborhood search and profiling"""
        print(f"Solving with Simulated Annealing...")
        print(f"Initial temp: {initial_temp}, Cooling rate: {cooling_rate}, Min temp: {min_temp}")
        
        # Profiling variables
        profile_data = {
            'initialization': 0,
            'neighbor_generation': 0,
            'solution_evaluation': 0,
            'acceptance_decision': 0,
            'solution_copying': 0,
            'total_iterations': 0
        }
        
        # Start with improved initial solution using local search
        start_time = time.time()
        current_solution = self._generate_random_solution()
        current_solution = self._local_search_improvement(current_solution)
        
        self.solution = current_solution
        understaffing, overstaffing = self._evaluate_solution()
        current_fitness = understaffing * 10 + overstaffing * 1
        
        best_solution = copy.deepcopy(current_solution)
        best_fitness = current_fitness
        profile_data['initialization'] = time.time() - start_time
        
        temperature = initial_temp
        iteration = 0
        stagnation_count = 0
        last_improvement = 0
        
        while temperature > min_temp and stagnation_count < 5000:
            # Multiple neighborhood moves per iteration for better exploration
            for _ in range(3):
                # Neighbor generation timing
                neighbor_start = time.time()
                neighbor = copy.deepcopy(current_solution)
                
                # Enhanced neighborhood generation
                if random.random() < 0.7:
                    # Single shift modification (70% probability)
                    day = random.choice(list(neighbor.keys()))
                    shift_id = random.randint(0, len(self.shifts) - 1)
                    change = random.randint(-3, 3)
                    neighbor[day][shift_id] = max(0, min(10, neighbor[day][shift_id] + change))
                else:
                    # Multi-shift modification (30% probability)
                    day = random.choice(list(neighbor.keys()))
                    num_shifts_to_modify = random.randint(2, min(4, len(self.shifts)))
                    shifts_to_modify = random.sample(range(len(self.shifts)), num_shifts_to_modify)
                    
                    for shift_id in shifts_to_modify:
                        change = random.randint(-2, 2)
                        neighbor[day][shift_id] = max(0, min(10, neighbor[day][shift_id] + change))
                
                profile_data['neighbor_generation'] += time.time() - neighbor_start
                
                # Solution evaluation timing
                eval_start = time.time()
                self.solution = neighbor
                understaffing, overstaffing = self._evaluate_solution()
                neighbor_fitness = understaffing * 10 + overstaffing * 1
                profile_data['solution_evaluation'] += time.time() - eval_start
                
                # Acceptance decision timing
                accept_start = time.time()
                delta = neighbor_fitness - current_fitness
                
                if delta < 0:
                    # Better solution - always accept
                    copy_start = time.time()
                    current_solution = neighbor
                    current_fitness = neighbor_fitness
                    stagnation_count = 0
                    
                    if neighbor_fitness < best_fitness:
                        best_solution = copy.deepcopy(neighbor)
                        best_fitness = neighbor_fitness
                        last_improvement = iteration
                        print(f"New best at iteration {iteration}: fitness = {best_fitness}")
                    profile_data['solution_copying'] += time.time() - copy_start
                elif temperature > 0:
                    # Worse solution - accept with probability
                    probability = math.exp(-delta / temperature)
                    if random.random() < probability:
                        copy_start = time.time()
                        current_solution = neighbor
                        current_fitness = neighbor_fitness
                        stagnation_count = 0
                        profile_data['solution_copying'] += time.time() - copy_start
                    else:
                        stagnation_count += 1
                else:
                    stagnation_count += 1
                
                profile_data['acceptance_decision'] += time.time() - accept_start
            
            # Adaptive cooling with restart mechanism
            if stagnation_count > 2000:
                # Restart with higher temperature if stuck
                temperature = initial_temp * 0.3
                stagnation_count = 0
                print(f"Restarting at iteration {iteration} with temp {temperature}")
            else:
                temperature *= cooling_rate
            
            iteration += 1
            profile_data['total_iterations'] = iteration
            
            if iteration % 2000 == 0:
                print(f"Iteration {iteration}: Best = {best_fitness}, Current = {current_fitness:.1f}, Temp = {temperature:.3f}")
                self._print_profile_stats(profile_data, iteration)
        
        # Final profiling report
        print("\n=== SIMULATED ANNEALING PROFILING REPORT ===")
        self._print_profile_stats(profile_data, iteration, final=True)
        
        self.solution = best_solution
        return best_solution
    
    def _print_profile_stats(self, profile_data: Dict[str, float], iteration: int, final: bool = False):
        """Print profiling statistics"""
        total_time = sum(profile_data.values()) - profile_data['total_iterations']
        
        if final:
            print(f"Total runtime: {total_time:.2f} seconds")
            print(f"Total iterations: {iteration}")
            print(f"Average time per iteration: {total_time/iteration*1000:.2f} ms")
        
        print("Component breakdown:")
        for component, time_spent in profile_data.items():
            if component != 'total_iterations':
                percentage = (time_spent / total_time * 100) if total_time > 0 else 0
                avg_per_iter = (time_spent / iteration * 1000) if iteration > 0 else 0
                print(f"  {component:20}: {time_spent:6.2f}s ({percentage:5.1f}%) - {avg_per_iter:.3f}ms/iter")
        
        if final:
            # Performance recommendations
            print("\nPerformance bottlenecks (>20% of runtime):")
            for component, time_spent in profile_data.items():
                if component != 'total_iterations':
                    percentage = (time_spent / total_time * 100) if total_time > 0 else 0
                    if percentage > 20:
                        print(f"  ⚠️  {component}: {percentage:.1f}% - Consider optimization")
        print()
    
    def print_solution_summary(self):
        """Print a summary of the current solution"""
        if not self.solution:
            print("No solution available")
            return
        
        understaffing, overstaffing = self._evaluate_solution()
        print(f"\n=== SOLUTION SUMMARY ===")
        print(f"Total Understaffing: {understaffing}")
        print(f"Total Overstaffing: {overstaffing}")
        print(f"Fitness Score: {understaffing * 10 + overstaffing}")
        
        print(f"\nSchedule by Day:")
        for day in sorted(self.solution.keys()):
            print(f"\n{day}:")
            day_solution = self.solution[day]
            active_shifts = [(shift_id, workers) for shift_id, workers in day_solution.items() if workers > 0]
            
            if not active_shifts:
                print("  No shifts assigned")
            else:
                for shift_id, workers in active_shifts:
                    shift = self.shifts[shift_id]
                    print(f"  Shift {shift_id + 1}: {workers} workers ({shift.start_time}-{shift.end_time})")
    
    def save_solution_to_csv(self, filename: str):
        """Save the current solution to a CSV file"""
        if not self.solution:
            print("No solution to save")
            return
        
        with open(filename, 'w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(['date', 'shift_id', 'shift_start', 'shift_end', 'workers_assigned'])
            
            for day in sorted(self.solution.keys()):
                day_solution = self.solution[day]
                for shift_id, workers in day_solution.items():
                    if workers > 0:
                        shift = self.shifts[shift_id]
                        writer.writerow([day, shift_id + 1, shift.start_time, shift.end_time, workers])

def main():
    print("Staff Schedule Optimization Solver")
    print("=" * 40)
    
    # Initialize solver
    solver = StaffScheduleSolver('staff_schedule.csv')
    
    print(f"Loaded demand data for {len(solver.demand_data)} days")
    print(f"Generated {len(solver.shifts)} possible shifts")
    
    print("\nAvailable shifts:")
    for i, shift in enumerate(solver.shifts):
        print(f"  {i}: {shift}")
    
    # Choose solving method
    print("\nChoose solving method:")
    print("1. Genetic Algorithm")
    print("2. Simulated Annealing")
    
    choice = input("Enter choice (1 or 2): ").strip()
    
    if choice == "1":
        solution = solver.solve_genetic_algorithm(population_size=30, generations=50)
    elif choice == "2":
        solution = solver.solve_simulated_annealing()
    else:
        print("Invalid choice, using Genetic Algorithm")
        solution = solver.solve_genetic_algorithm(population_size=30, generations=50)
    
    # Print results
    solver.print_solution_summary()
    
    # Save solution
    solver.save_solution_to_csv('shift_assignments.csv')
    print(f"\nSolution saved to 'shift_assignments.csv'")

if __name__ == "__main__":
    main()
