import json
from datetime import datetime
from math import radians, sin, cos, sqrt, atan2
import os

class TravelAgent:
    def __init__(self):
        json_path = os.path.join(os.path.dirname(__file__), 'destinations.json')
        try:
            with open(json_path, 'r') as f:
                data = json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"destinations.json not found at {json_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format in destinations.json: {e}")
        
        # Convert coords from list to tuple
        self.destinations = {}
        for country, info in data.items():
            self.destinations[country] = info.copy()
            self.destinations[country]['coords'] = tuple(info['coords'])
    
    def calculate_distance(self, coord1, coord2):
        """Calculate distance between two coordinates in km using Haversine formula"""
        lat1, lon1 = radians(coord1[0]), radians(coord1[1])
        lat2, lon2 = radians(coord2[0]), radians(coord2[1])
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return 6371 * c
    
    def suggest_by_budget(self, max_budget, days=7):
        suggestions = []
        for country, info in self.destinations.items():
            total_cost = info.get("cost_per_day", 0) * days
            if total_cost <= max_budget:
                suggestions.append({
                    "country": country,
                    "total_cost": total_cost,
                    "cost_per_day": info.get("cost_per_day", 0),
                    "highlights": info.get("highlights", ""),
                    "budget_category": info.get("budget", "unknown")
                })
        return sorted(suggestions, key=lambda x: x["total_cost"])
    
    def get_all_destinations(self):
        result = []
        for country, info in self.destinations.items():
            result.append({
                "country": country,
                "recommended_days": info.get("days", 7),
                "cost_per_day": info.get("cost_per_day", 0),
                "total_cost_estimate": info.get("cost_per_day", 0) * info.get("days", 7),
                "budget_category": info.get("budget", "unknown"),
                "highlights": info.get("highlights", "")
            })
        return sorted(result, key=lambda x: x["total_cost_estimate"])

def main():
    try:
        agent = TravelAgent()
    except (FileNotFoundError, ValueError) as e:
        print(f"Error initializing Travel Agent: {e}")
        return
    
    print("=" * 60)
    print("TRAVEL AGENT - BUDGET DESTINATIONS")
    print("=" * 60)
    
    print("\n📊 ALL DESTINATIONS (Sorted by Cost):\n")
    for dest in agent.get_all_destinations():
        print(f"🌍 {dest['country']}")
        print(f"   💰 ${dest['total_cost_estimate']} total (${dest['cost_per_day']}/day)")
        print(f"   📅 {dest['recommended_days']} days | Budget: {dest['budget_category'].upper()}")
        print(f"   ✨ {dest['highlights']}\n")

if __name__ == "__main__":
    main()
