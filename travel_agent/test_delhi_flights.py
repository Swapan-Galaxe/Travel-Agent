from travel_agent import TravelAgent
import json
import os
import sys

# Fix encoding for Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

def test_delhi_flights():
    print("=" * 60)
    print("DESTINATIONS WITHIN 5000 KM FROM DELHI")
    print("=" * 60)
    
    # Delhi coordinates
    delhi_coords = (28.6139, 77.2090)
    
    # Load destinations
    agent = TravelAgent()
    
    # Calculate distances from Delhi
    nearby = []
    for country, info in agent.destinations.items():
        distance = agent.calculate_distance(delhi_coords, info["coords"])
        if distance <= 5000:
            nearby.append({
                "country": country,
                "distance_km": round(distance),
                "cost_per_day": info["cost_per_day"],
                "highlights": info["highlights"]
            })
    
    nearby = sorted(nearby, key=lambda x: x["distance_km"])
    
    print(f"\n✅ Found {len(nearby)} destinations within 5000 km from Delhi:\n")
    
    for dest in nearby:
        print(f"📍 {dest['country']}")
        print(f"   Distance: {dest['distance_km']} km")
        print(f"   Cost: ${dest['cost_per_day']}/day")
        print(f"   Highlights: {dest['highlights']}\n")
    
    # Load Delhi flights
    print("=" * 60)
    print("AVAILABLE FLIGHTS FROM DELHI")
    print("=" * 60)
    
    flights_path = os.path.join(os.path.dirname(__file__), 'flights_delhi.json')
    try:
        with open(flights_path, 'r') as f:
            flights_data = json.load(f)
        
        print(f"\n✅ Found flights to {len(flights_data)} destinations:\n")
        
        for country, data in flights_data.items():
            flights = data['from_delhi']
            cheapest = min(flights, key=lambda x: x['price'])
            print(f"✈️  {country}")
            print(f"   Cheapest: {cheapest['airline']} - ${cheapest['price']}")
            print(f"   Duration: {cheapest['duration']}")
            print(f"   Distance: {cheapest['distance_km']} km\n")
    
    except FileNotFoundError:
        print("❌ flights_delhi.json not found")
    except json.JSONDecodeError:
        print("❌ Invalid JSON in flights_delhi.json")

if __name__ == "__main__":
    test_delhi_flights()
