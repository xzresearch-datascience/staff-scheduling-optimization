# Staff Scheduling Optimization System

A comprehensive staff scheduling optimization system using meta-heuristic algorithms (Genetic Algorithm and Simulated Annealing) with real-time visualization and interactive demand editing.

## Features

- **Interactive Demand Editor**: Web-based interface for editing staff demand by time slots
- **Dual Optimization Algorithms**: 
  - Genetic Algorithm (population-based)
  - Simulated Annealing (trajectory-based with profiling)
- **Real-time Visualization**: 
  - Demand vs Coverage analysis charts
  - Gantt chart for shift assignments
  - Interactive chart editing
- **Performance Profiling**: Built-in profiling for algorithm optimization
- **CSV Data Management**: Import/export demand data and solutions

## Requirements

- Python 3.13+
- Flask 2.3.3
- Flask-CORS 4.0.0

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Web Interface
```bash
python server.py
```
Navigate to `http://localhost:5000` for the interactive web interface.

### Command Line Solver
```bash
python solver.py
```
Choose between Genetic Algorithm (1) or Simulated Annealing (2).

## Project Structure

- `solver.py` - Core optimization algorithms with profiling
- `server.py` - Flask web server
- `webinput.py` - Web API endpoints
- `index.html` - Frontend interface with Chart.js
- `staff_schedule.csv` - Demand data
- `Technical_Report_Staff_Scheduling_Optimization.md` - Comprehensive technical analysis

## Algorithm Details

### Genetic Algorithm
- Population: 100 individuals
- Generations: 500
- Fitness: 10×understaffing + 1×overstaffing

### Simulated Annealing
- Initial Temperature: 5000
- Cooling Rate: 0.995
- Enhanced neighborhood search with restart mechanism
- Built-in performance profiling

## Performance

- Typical runtime: 45-60 seconds for full optimization
- Solution quality: 15-25% improvement over random assignment
- Memory usage: ~50MB peak

## Contributing

See `Technical_Report_Staff_Scheduling_Optimization.md` for detailed implementation analysis and future development roadmap.
