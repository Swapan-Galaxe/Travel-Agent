import gradio as gr
from langchain_agent import LangChainTravelAgent
from langgraph_agent import LangGraphTravelAgent
from travel_agent import TravelAgent
from dotenv import load_dotenv
import os
import json

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY not set in .env file")

langchain_agent = LangChainTravelAgent(api_key)
langgraph_agent = LangGraphTravelAgent(api_key)
travel_agent = TravelAgent()

with open('agents.json', 'r') as f:
    agents_data = json.load(f)

with open('flights.json', 'r') as f:
    flights_data = json.load(f)

with open('hotels.json', 'r') as f:
    hotels_data = json.load(f)

langgraph_state = None

def get_nearby_from_textbox(city):
    if not city:
        return "Please enter a city name"
    
    try:
        from geopy.geocoders import Nominatim
        geolocator = Nominatim(user_agent="travel_agent")
        location = geolocator.geocode(city)
        
        if location:
            departure_coords = (location.latitude, location.longitude)
            nearby = []
            for country, info in travel_agent.destinations.items():
                dist = travel_agent.calculate_distance(departure_coords, info["coords"])
                if dist <= 5000:
                    nearby.append(f"• {country}: {round(dist)} km - ${info['cost_per_day']}/day")
            
            if nearby:
                return f"📍 Destinations within 5000km from {city}:\n\n" + "\n".join(nearby)
            else:
                return f"No destinations found within 5000km from {city}"
        else:
            return f"Could not find location: {city}"
    except Exception as e:
        return f"Error: {str(e)}"

def book_flight(country):
    if not country or country not in flights_data:
        return "Please select a destination"
    
    flight = flights_data[country]['flights'][0]
    return f"✈️ Flight Booked!\n\n{flight['airline']}\n{flight['departure']} → {flight['arrival']}\n{flight['duration']}\nPrice: ${flight['price']}\n\n✅ Confirmation sent to email!"

def book_hotel(country, nights):
    if not country or country not in hotels_data:
        return "Please select a destination"
    
    hotel = hotels_data[country]['hotels'][0]
    total = hotel['price_per_night'] * nights
    return f"🏨 Hotel Booked!\n\n{hotel['name']} ({hotel['type']})\n⭐ {hotel['rating']}/5\n{nights} nights x ${hotel['price_per_night']}/night\nTotal: ${total}\n\n✅ Confirmation sent to email!"

def book_tour(country):
    if not country or country not in agents_data:
        return "Please select a destination"
    
    agent = agents_data[country]['agents'][0]
    tour = agent['tours'][0]
    return f"🎯 Tour Booked!\n\n{tour['name']}\nAgent: {agent['name']} (⭐ {agent['rating']}/5)\nDuration: {tour['duration']}\nPrice: ${tour['price']}\n\n✅ Confirmation sent to email!"

def smart_chat(message, history, mode):
    global langgraph_state
    
    msg_lower = message.lower()
    
    # Smart distance detection - extract city dynamically
    if any(word in msg_lower for word in ['near', 'distance', 'from', 'km', 'close', 'around']):
        try:
            from geopy.geocoders import Nominatim
            
            # Extract city name from message
            city = None
            words = message.split()
            
            # Look for city after keywords
            for i, word in enumerate(words):
                if word.lower() in ['near', 'from', 'around', 'in']:
                    if i + 1 < len(words):
                        # Get next 1-2 words as city name
                        city = ' '.join(words[i+1:min(i+3, len(words))])
                        city = city.strip('?,.')
                        break
            
            # If no keyword found, try to find a capitalized word (likely a city)
            if not city:
                for word in words:
                    if word[0].isupper() and word.lower() not in ['show', 'what', 'find', 'destinations']:
                        city = word
                        break
            
            if city:
                geolocator = Nominatim(user_agent="travel_agent")
                location = geolocator.geocode(city)
                
                if location:
                    departure_coords = (location.latitude, location.longitude)
                    nearby = []
                    for country, info in travel_agent.destinations.items():
                        dist = travel_agent.calculate_distance(departure_coords, info["coords"])
                        if dist <= 5000:
                            nearby.append(f"• {country}: {round(dist)} km - ${info['cost_per_day']}/day")
                    
                    if nearby:
                        return f"📍 Destinations within 5000km from {city}:\n\n" + "\n".join(nearby[:10])
                    else:
                        return f"No destinations found within 5000km from {city}"
                else:
                    return f"Could not find location: {city}. Try another city name."
        except Exception as e:
            pass
    
    # Check for flight query
    if any(word in msg_lower for word in ['flight', 'fly', 'airline']):
        for country in flights_data.keys():
            if country.lower() in msg_lower:
                result = f"✈️ Non-Stop Flights to {country}:\n\n"
                for flight in flights_data[country]['flights'][:3]:
                    result += f"• {flight['airline']}: {flight['departure']} → {flight['arrival']}\n"
                    result += f"  {flight['duration']} | ${flight['price']} ✅\n\n"
                return result
    
    # Check for tour query
    if any(word in msg_lower for word in ['tour', 'activity', 'sightseeing', 'things to do']):
        for country in agents_data.keys():
            if country.lower() in msg_lower:
                result = f"🎯 Tours in {country}:\n\n"
                agent = agents_data[country]['agents'][0]
                result += f"⭐ {agent['name']} ({agent['rating']}/5)\n"
                for tour in agent['tours'][:3]:
                    result += f"• {tour['name']} - ${tour['price']}\n"
                return result
    
    # Use AI agents for complex queries
    if mode == "LangChain":
        response = langchain_agent.chat(message)
    else:
        response, langgraph_state = langgraph_agent.chat(message, langgraph_state)
    
    return response

def auto_suggest(country):
    if not country:
        return "", "", "", ""
    
    # Auto-populate tours
    tours = ""
    if country in agents_data:
        tours = f"🎯 Tours in {country}:\n\n"
        for agent in agents_data[country]['agents']:
            tours += f"⭐ {agent['name']} ({agent['rating']}/5)\n"
            for tour in agent['tours']:
                tours += f"  • {tour['name']} - {tour['duration']} - ${tour['price']}\n"
            tours += "\n"
    
    # Auto-populate flights
    flights = ""
    if country in flights_data:
        flights = f"✈️ Non-Stop Flights to {country}:\n\n"
        for flight in flights_data[country]['flights']:
            flights += f"{flight['airline']}\n"
            flights += f"  {flight['departure']} → {flight['arrival']}\n"
            flights += f"  {flight['duration']} | ${flight['price']} ✅\n\n"
    
    # Auto-populate hotels
    hotels = ""
    if country in hotels_data:
        hotels = f"🏨 Hotels in {country}:\n\n"
        for hotel in hotels_data[country]['hotels']:
            hotels += f"{hotel['name']} ({hotel['type']})\n"
            hotels += f"  ⭐ {hotel['rating']}/5 | ${hotel['price_per_night']}/night\n\n"
    
    # Auto-populate budget info
    budget = ""
    if country in travel_agent.destinations:
        info = travel_agent.destinations[country]
        budget = f"💰 Budget Info for {country}:\n\n"
        budget += f"Daily Cost: ${info['cost_per_day']}\n"
        budget += f"7-day Trip: ${info['cost_per_day'] * 7}\n"
        budget += f"Highlights: {info['highlights']}\n"
    
    return tours, flights, hotels, budget

with gr.Blocks(theme=gr.themes.Soft(), title="AI Travel Agent") as app:
    gr.Markdown("""
    # ✈️ Smart AI Travel Agent
    ### Powered by LangChain & LangGraph | Ask anything naturally!
    """)
    
    with gr.Row():
        with gr.Column(scale=2):
            mode = gr.Radio(["LangGraph", "LangChain"], value="LangGraph", label="🤖 AI Mode")
            chatbot = gr.Chatbot(height=500, label="Chat Assistant")
            msg = gr.Textbox(
                placeholder="Try: 'Show me destinations near London' or 'Flights to Thailand' or 'Budget for $500'",
                label="Your Message",
                lines=2
            )
            with gr.Row():
                submit = gr.Button("Send", variant="primary")
                clear = gr.Button("Clear")
        
        with gr.Column(scale=1):
            gr.Markdown("### 🎯 Quick Info")
            
            # Distance filter
            gr.Markdown("**📍 Distance Filter**")
            city_input = gr.Textbox(label="Departure City", placeholder="e.g., London, Tokyo, Mumbai")
            distance_btn = gr.Button("Find Nearby Destinations")
            distance_output = gr.Textbox(label="Results", lines=8, interactive=False)
            
            gr.Markdown("---")
            
            # Booking Section
            gr.Markdown("**📋 Book Now**")
            book_country = gr.Dropdown(choices=list(agents_data.keys()), label="Destination")
            book_nights = gr.Slider(1, 14, value=7, step=1, label="Number of Nights")
            
            with gr.Row():
                book_flight_btn = gr.Button("✈️ Book Flight", size="sm")
                book_hotel_btn = gr.Button("🏨 Book Hotel", size="sm")
                book_tour_btn = gr.Button("🎯 Book Tour", size="sm")
            
            booking_result = gr.Textbox(label="Booking Confirmation", lines=4, interactive=False)
            
            gr.Markdown("---")
            
            # Country selector
            country_select = gr.Dropdown(
                choices=list(agents_data.keys()),
                label="Select Destination",
                interactive=True
            )
            
            budget_info = gr.Textbox(label="💰 Budget", lines=4, interactive=False)
            tour_info = gr.Textbox(label="🎯 Tours", lines=6, interactive=False)
            flight_info = gr.Textbox(label="✈️ Flights", lines=6, interactive=False)
            hotel_info = gr.Textbox(label="🏨 Hotels", lines=6, interactive=False)
    
    # Smart chat
    msg.submit(smart_chat, [msg, chatbot, mode], chatbot)
    submit.click(smart_chat, [msg, chatbot, mode], chatbot)
    clear.click(lambda: None, None, chatbot)
    
    # Distance filter from textbox
    distance_btn.click(get_nearby_from_textbox, city_input, distance_output)
    
    # Booking actions
    book_flight_btn.click(book_flight, book_country, booking_result)
    book_hotel_btn.click(book_hotel, [book_country, book_nights], booking_result)
    book_tour_btn.click(book_tour, book_country, booking_result)
    
    # Auto-suggest on country selection
    country_select.change(auto_suggest, country_select, [tour_info, flight_info, hotel_info, budget_info])
    
    gr.Markdown("""
    ---
    💡 **Smart Features:**
    - Natural language understanding
    - Auto-detects intent (flights, tours, distance)
    - Real-time suggestions
    - Context-aware responses
    """)

if __name__ == "__main__":
    app.launch(share=False)
