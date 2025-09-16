import requests
import json
import time

def test_solver_api():
    """Test the solver API endpoints"""
    base_url = "http://localhost:5000"
    
    print("Testing solver API...")
    
    # Test 1: Start genetic algorithm
    print("\n1. Starting Genetic Algorithm...")
    response = requests.post(f"{base_url}/run_solver", 
                           json={"algorithm": "genetic"})
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Solver started: {result}")
        
        # Test 2: Monitor progress
        print("\n2. Monitoring progress...")
        for i in range(30):  # Check for 30 seconds
            status_response = requests.get(f"{base_url}/solver_status")
            if status_response.status_code == 200:
                status = status_response.json()
                print(f"Progress: {status['progress']} | Running: {status['running']}")
                
                if not status['running']:
                    if status['result']:
                        print("✅ Solver completed successfully!")
                        print(f"Understaffing: {status['result']['understaffing']}")
                        print(f"Overstaffing: {status['result']['overstaffing']}")
                        print(f"Total penalty: {status['result']['total_penalty']}")
                        return True
                    elif status['error']:
                        print(f"❌ Solver error: {status['error']}")
                        return False
                    break
            time.sleep(2)
        
        print("⚠️ Solver still running after 60 seconds")
        return False
    else:
        print(f"❌ Failed to start solver: {response.status_code} - {response.text}")
        return False

if __name__ == "__main__":
    test_solver_api()
