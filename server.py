from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import csv
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Path to the CSV file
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
            return jsonify({
                'success': True,
                'data': data
            })
        else:
            return jsonify({
                'success': False,
                'error': 'CSV file not found'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/save_csv', methods=['POST'])
def save_csv():
    """Save updated data to the CSV file"""
    try:
        data = request.json
        schedule_data = data.get('scheduleData', [])
        
        # Convert schedule data back to CSV format
        csv_rows = []
        for day_index, day_data in enumerate(schedule_data):
            for slot in day_data:
                # Parse the date string to get proper format
                try:
                    date_obj = datetime.strptime(slot['date'], '%a %b %d %Y')
                    date_str = date_obj.strftime('%Y-%m-%d')
                except:
                    # Fallback if date parsing fails
                    date_str = slot['date']
                
                time_str = slot['time'] + ':00'
                datetime_str = f"{date_str} {time_str}"
                
                csv_rows.append({
                    'date': date_str,
                    'time': time_str,
                    'datetime': datetime_str,
                    'demand': slot['demand']
                })
        
        # Write to CSV file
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
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/status', methods=['GET'])
def status():
    """Check if CSV file exists and get basic info"""
    try:
        if os.path.exists(CSV_FILE_PATH):
            with open(CSV_FILE_PATH, 'r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                row_count = sum(1 for row in reader) - 1  # Subtract header
            return jsonify({
                'success': True,
                'file_exists': True,
                'total_records': row_count,
                'file_path': os.path.abspath(CSV_FILE_PATH)
            })
        else:
            return jsonify({
                'success': True,
                'file_exists': False,
                'file_path': os.path.abspath(CSV_FILE_PATH)
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

if __name__ == '__main__':
    print(f"Starting server...")
    print(f"CSV file path: {os.path.abspath(CSV_FILE_PATH)}")
    print(f"Server will run at: http://localhost:5000")
    app.run(debug=True, port=5000)
