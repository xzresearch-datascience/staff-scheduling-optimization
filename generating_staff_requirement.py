import pandas as pd
from datetime import datetime, timedelta

def generate_schedule(start_date, days=7, interval_minutes=30):
    """
    Generate a staff schedule with the specified time interval.
    
    Args:
        start_date (str): Start date in 'YYYY-MM-DD' format
        days (int): Number of days to generate schedule for
        interval_minutes (int): Time interval in minutes
        
    Returns:
        pd.DataFrame: Schedule DataFrame with datetime and demand columns
    """
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt = start_dt + timedelta(days=days)
    
    # Generate time slots
    time_slots = []
    current_dt = start_dt
    
    while current_dt < end_dt:
        time_slots.append(current_dt)
        current_dt += timedelta(minutes=interval_minutes)
    
    # Create DataFrame
    schedule = pd.DataFrame({
        'datetime': time_slots,
        'demand': 0  # Default demand, can be modified later
    })
    
    # Add date and time columns for better readability
    schedule['date'] = schedule['datetime'].dt.date
    schedule['time'] = schedule['datetime'].dt.time
    
    # Reorder columns
    schedule = schedule[['date', 'time', 'datetime', 'demand']]
    
    return schedule

if __name__ == "__main__":
    # Generate schedule starting from today
    start_date = datetime.now().strftime('%Y-%m-%d')
    schedule = generate_schedule(start_date)
    
    # Save to CSV
    output_file = 'staff_schedule.csv'
    schedule.to_csv(output_file, index=False)
    print(f"Schedule generated and saved to {output_file}")
    print(f"Total time slots: {len(schedule)}")
    print("\nSample of the schedule:")
    print(schedule.head())
