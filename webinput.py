from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import csv
import json
import os
import subprocess
import threading
import time
from datetime import datetime

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

CSV_FILE_PATH = 'staff_schedule.csv'

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/load_csv', methods=['GET'])
def load_csv():
    """Load the current CSV data"""
    try:
        if os.path.exists(CSV_FILE_PATH):
            data = []
            with open(CSV_FILE_PATH, 'r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    data.append(row)
            return jsonify({'success': True, 'data': data})
        else:
            return jsonify({'success': False, 'error': 'CSV file not found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/save_csv', methods=['POST'])
def save_csv():
    """Save updated data to the CSV file"""
    try:
        data = request.json
        schedule_data = data.get('scheduleData', [])
        
        csv_rows = []
        for day_data in schedule_data:
            for slot in day_data:
                try:
                    date_obj = datetime.strptime(slot['date'], '%a %b %d %Y')
                    date_str = date_obj.strftime('%Y-%m-%d')
                except:
                    date_str = slot['date']
                
                time_str = slot['time'] + ':00'
                datetime_str = f"{date_str} {time_str}"
                
                csv_rows.append({
                    'date': date_str,
                    'time': time_str,
                    'datetime': datetime_str,
                    'demand': slot['demand']
                })
        
        with open(CSV_FILE_PATH, 'w', newline='', encoding='utf-8') as file:
            if csv_rows:
                fieldnames = ['date', 'time', 'datetime', 'demand']
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(csv_rows)
        
        return jsonify({
            'success': True,
            'message': f'Successfully saved {len(csv_rows)} records to {CSV_FILE_PATH}'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# Global variables for solver progress
solver_status = {'running': False, 'progress': '', 'result': None, 'error': None}

@app.route('/run_solver', methods=['POST'])
def run_solver():
    """Run the solver in background"""
    global solver_status
    
    if solver_status['running']:
        return jsonify({'success': False, 'error': 'Solver already running'})
    
    data = request.json
    algorithm = data.get('algorithm', 'genetic')
    
    def run_solver_thread():
        global solver_status
        solver_status = {'running': True, 'progress': 'Starting solver...', 'result': None, 'error': None}
        
        try:
            # Import and run solver
            from solver import StaffScheduleSolver
            
            solver_status['progress'] = 'Loading demand data...'
            solver = StaffScheduleSolver('staff_schedule.csv')
            
            solver_status['progress'] = f'Running {algorithm} algorithm...'
            
            if algorithm == 'genetic':
                solution = solver.solve_genetic_algorithm(population_size=100, generations=500)
            else:
                solution = solver.solve_simulated_annealing(initial_temp=5000, cooling_rate=0.995, min_temp=0.01)
            
            solver_status['progress'] = 'Calculating coverage...'
            
            # Calculate coverage for each day
            coverage_data = {}
            for day in solver.demand_data:
                if day in solver.solution:
                    coverage = solver._calculate_coverage(day, solver.solution[day])
                    coverage_data[day] = {
                        'demand': solver.demand_data[day],
                        'coverage': coverage
                    }
            
            understaffing, overstaffing = solver._evaluate_solution()
            
            solver_status = {
                'running': False,
                'progress': 'Completed!',
                'result': {
                    'coverage_data': coverage_data,
                    'understaffing': understaffing,
                    'overstaffing': overstaffing,
                    'total_penalty': understaffing * 10 + overstaffing * 1,
                    'shifts': [(i, str(shift)) for i, shift in enumerate(solver.shifts)],
                    'assignments': solver.solution
                },
                'error': None
            }
            
        except Exception as e:
            solver_status = {
                'running': False,
                'progress': 'Error occurred',
                'result': None,
                'error': str(e)
            }
    
    # Start solver in background thread
    thread = threading.Thread(target=run_solver_thread)
    thread.daemon = True
    thread.start()
    
    return jsonify({'success': True, 'message': 'Solver started'})

@app.route('/solver_status', methods=['GET'])
def get_solver_status():
    """Get current solver status"""
    return jsonify(solver_status)

if __name__ == '__main__':
    print(f"Staff Schedule Web Input Server")
    print(f"CSV file: {os.path.abspath(CSV_FILE_PATH)}")
    print(f"Server: http://localhost:5000")
    app.run(debug=True, port=5000)
