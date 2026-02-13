import streamlit as st
from langchain_agent import LangChainTravelAgent
from langgraph_agent import LangGraphTravelAgent
from judge_llm import JudgeLLM
from dotenv import load_dotenv
import os
import json

# Load environment variables
load_dotenv()

st.set_page_config(page_title="AI Travel Agent", page_icon="✈️", layout="wide")

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'langchain_agent' not in st.session_state:
    st.session_state.langchain_agent = None
if 'langgraph_agent' not in st.session_state:
    st.session_state.langgraph_agent = None
if 'judge_llm' not in st.session_state:
    st.session_state.judge_llm = None
if 'langgraph_state' not in st.session_state:
    st.session_state.langgraph_state = None
if 'mode' not in st.session_state:
    st.session_state.mode = 'langgraph'
if 'use_judge' not in st.session_state:
    st.session_state.use_judge = False

# Check API key
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    st.error("⚠️ OPENAI_API_KEY not set! Set it in environment variables.")
    st.stop()

# Initialize agents
try:
    if st.session_state.langchain_agent is None:
        st.session_state.langchain_agent = LangChainTravelAgent(api_key)
    if st.session_state.langgraph_agent is None:
        st.session_state.langgraph_agent = LangGraphTravelAgent(api_key)
    if st.session_state.judge_llm is None:
        st.session_state.judge_llm = JudgeLLM(api_key)
    langchain_agent = st.session_state.langchain_agent
    langgraph_agent = st.session_state.langgraph_agent
    judge_llm = st.session_state.judge_llm
except Exception as e:
    st.error(f"❌ Error initializing agents: {str(e)}")
    st.stop()

# Header
st.title("✈️ AI Travel Booking Agent")
st.caption("Powered by LangChain (Memory + RAG) & LangGraph (Workflows)")

# Sidebar
with st.sidebar:
    st.header("🤖 Agent Mode")
    
    mode = st.radio(
        "Select Agent:",
        ["LangGraph (Workflows)", "LangChain (Conversational)"],
        index=0 if st.session_state.mode == 'langgraph' else 1
    )
    st.session_state.mode = 'langgraph' if 'LangGraph' in mode else 'langchain'
    
    st.session_state.use_judge = st.checkbox("🧑‍⚖️ Enable Judge LLM", value=st.session_state.use_judge, help="Evaluate and improve response quality")
    
    st.divider()
    
    # Distance filter
    st.header("📍 Distance Filter")
    from travel_agent import TravelAgent
    temp_agent = TravelAgent()
    
    # Delhi coordinates
    delhi_coords = (28.6139, 77.2090)
    
    departure_city = st.text_input("Enter Departure City:", value="Delhi", placeholder="e.g., Delhi, Mumbai, Bangalore")
    max_distance = st.slider("Max Distance (km):", 1000, 10000, 5000, 500)
    
    if st.button("🔍 Find Nearby Destinations") and departure_city:
        # Use LangChain to get city coordinates
        try:
            from geopy.geocoders import Nominatim
            from geopy.exc import GeocoderTimedOut, GeocoderServiceError
            geolocator = Nominatim(user_agent="travel_agent")
            location = geolocator.geocode(departure_city)
            
            if location:
                # Calculate with actual coordinates
                departure_coords = (location.latitude, location.longitude)
                nearby = []
                for country, info in temp_agent.destinations.items():
                    distance = temp_agent.calculate_distance(departure_coords, info["coords"])
                    if distance <= max_distance:
                        nearby.append({
                            "country": country,
                            "distance_km": round(distance),
                            "cost_per_day": info["cost_per_day"]
                        })
                nearby = sorted(nearby, key=lambda x: x["distance_km"])
                
                if nearby:
                    msg = f"Show destinations within {max_distance}km from {departure_city}"
                    st.session_state.messages.append({"role": "user", "content": msg})
                    
                    response = f"📍 **Destinations within {max_distance}km from {departure_city}:**\n\n"
                    for dest in nearby:
                        response += f"• **{dest['country']}** - {dest['distance_km']} km (${dest['cost_per_day']}/day)\n"
                    
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.rerun()
                else:
                    st.warning(f"No destinations found within {max_distance}km")
            else:
                st.error("City not found. Try another city name.")
        except (GeocoderTimedOut, GeocoderServiceError, AttributeError) as e:
            st.error(f"Error finding city: {str(e)}. Make sure geopy is installed: pip install geopy")
    
    st.divider()
    
    # Mode info
    if st.session_state.mode == 'langgraph':
        st.info("""
**LangGraph Mode**
- 🔀 Multi-step workflows
- 🎯 Intent routing
- 📊 State management
- ✅ Booking flow
        """)
    else:
        st.info("""
**LangChain Mode**
- 💬 Conversation memory
- 🔍 RAG search
- 🧠 Context awareness
- 💡 Smart suggestions
        """)
    
    st.divider()
    
    # Quick actions
    st.header("⚡ Quick Actions")
    if st.button("💰 Budget Suggestions"):
        st.session_state.messages.append({"role": "user", "content": "Suggest destinations under $500"})
        st.rerun()
    
    if st.button("🏖️ Beach Destinations"):
        st.session_state.messages.append({"role": "user", "content": "I love beaches and food"})
        st.rerun()
    
    if st.button("📅 Plan Itinerary"):
        st.session_state.messages.append({"role": "user", "content": "Plan a 7-day trip to Thailand"})
        st.rerun()
    
    st.divider()
    
    # Local Agents & Tours
    st.header("🎯 Local Tour Agents")
    
    agents_path = os.path.join(os.path.dirname(__file__), 'agents.json')
    try:
        with open(agents_path, 'r') as f:
            agents_data = json.load(f)
    except FileNotFoundError:
        st.error("agents.json not found")
        agents_data = {}
    except json.JSONDecodeError:
        st.error("Invalid JSON format in agents.json")
        agents_data = {}
    
    selected_country = st.selectbox("Select Destination:", list(agents_data.keys()))
    
    if selected_country:
        st.subheader(f"📍 {selected_country}")
        agents = agents_data[selected_country]['agents']
        
        for agent in agents:
            with st.expander(f"⭐ {agent['name']} - {agent['rating']}/5"):
                for tour in agent['tours']:
                    st.write(f"**{tour['name']}**")
                    st.write(f"⏱️ {tour['duration']} | 💰 ${tour['price']}")
                    st.write("---")
                
                if st.button(f"Book {agent['name']}", key=f"{selected_country}_{agent['name']}"):
                    msg = f"Book tours with {agent['name']} in {selected_country}"
                    st.session_state.messages.append({"role": "user", "content": msg})
                    response = f"🎉 Booking request sent to {agent['name']} in {selected_country}!"
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.rerun()
    
    st.divider()
    
    # Flight Booking from Delhi
    st.header("✈️ Flights from Delhi")
    
    # Currency conversion rates (USD base)
    currency_rates = {"INR": 83, "USD": 1, "EUR": 0.92, "GBP": 0.79, "AED": 3.67, "SGD": 1.34, "MYR": 4.72, "LKR": 325, "NPR": 133, "MVR": 15.4, "OMR": 0.38, "BTN": 83}
    
    selected_currency = st.selectbox("Currency:", ["INR (₹)", "USD ($)"], key="currency_delhi")
    currency_code = "INR" if "INR" in selected_currency else "USD"
    currency_symbol = "₹" if currency_code == "INR" else "$"
    rate = currency_rates[currency_code]
    
    flights_delhi_path = os.path.join(os.path.dirname(__file__), 'flights_delhi.json')
    try:
        with open(flights_delhi_path, 'r') as f:
            flights_delhi_data = json.load(f)
    except FileNotFoundError:
        st.warning("flights_delhi.json not found - showing global flights")
        flights_delhi_data = {}
    except json.JSONDecodeError:
        st.error("Invalid JSON format in flights_delhi.json")
        flights_delhi_data = {}
    
    if flights_delhi_data:
        flight_country_delhi = st.selectbox("Destination from Delhi:", list(flights_delhi_data.keys()), key="flight_delhi_dest")
        
        if flight_country_delhi:
            st.subheader(f"✈️ Flights: Delhi → {flight_country_delhi}")
            flights = flights_delhi_data[flight_country_delhi]['from_delhi']
            
            for flight in flights:
                price_converted = int(flight['price'] * rate)
                timings_count = len(flight.get('timings', []))
                with st.expander(f"{flight['airline']} - {currency_symbol}{price_converted} ({timings_count} flights/day)"):
                    st.write(f"**Route:** {flight['departure']} → {flight['arrival']}")
                    st.write(f"**Duration:** {flight['duration']}")
                    st.write(f"**Type:** {flight['type']}")
                    st.write(f"**Distance:** {flight['distance_km']} km")
                    st.write(f"**Price:** {currency_symbol}{price_converted} ({currency_code})")
                    
                    # Show all available timings with individual book buttons
                    st.write(f"\n**Available Timings:**")
                    for idx, timing in enumerate(flight.get('timings', []), 1):
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.write(f"Flight {idx}: Depart {timing['depart']} → Arrive {timing['arrive']}")
                        with col2:
                            if st.button(f"Book", key=f"flight_delhi_{flight_country_delhi}_{flight['airline']}_{idx}"):
                                msg = f"Book {flight['airline']} flight from Delhi to {flight_country_delhi} - Flight {idx}"
                                st.session_state.messages.append({"role": "user", "content": msg})
                                
                                # Create booking confirmation with timing
                                booking_details = f"""
✈️ **Flight Booking Confirmed!**

**Flight Details:**
- Airline: {flight['airline']}
- Route: Delhi DEL → {flight['arrival']}
- Departure: {timing['depart']}
- Arrival: {timing['arrive']}
- Duration: {flight['duration']}
- Distance: {flight['distance_km']} km
- Price: {currency_symbol}{price_converted} ({currency_code})

**Next Steps:**
1. Complete payment: [Pay Now](https://www.makemytrip.com/flights/)
2. Check-in opens 24 hours before departure
3. Booking reference will be sent to your email

**Alternative Booking Options:**
- MakeMyTrip: https://www.makemytrip.com/flights/
- Goibibo: https://www.goibibo.com/flights/
- Cleartrip: https://www.cleartrip.com/flights/
- Direct Airline: {flight['airline']} official website
"""
                                st.session_state.messages.append({"role": "assistant", "content": booking_details})
                                st.rerun()
    
    st.divider()
    
    # Global Flight Booking
    st.header("✈️ Global Flights")
    
    flights_path = os.path.join(os.path.dirname(__file__), 'flights.json')
    try:
        with open(flights_path, 'r') as f:
            flights_data = json.load(f)
    except FileNotFoundError:
        st.error("flights.json not found")
        flights_data = {}
    except json.JSONDecodeError:
        st.error("Invalid JSON format in flights.json")
        flights_data = {}
    
    flight_country = st.selectbox("Destination:", list(flights_data.keys()), key="flight_dest")
    
    if flight_country:
        st.subheader(f"✈️ Non-Stop Flights to {flight_country}")
        flights = flights_data[flight_country]['flights']
        
        for flight in flights:
            with st.expander(f"{flight['airline']} - ${flight['price']}"):
                st.write(f"**Route:** {flight['departure']} → {flight['arrival']}")
                st.write(f"**Duration:** {flight['duration']}")
                st.write(f"**Type:** {flight['type']} ✅")
                st.write(f"**Price:** ${flight['price']}")
                
                if st.button(f"Book Flight", key=f"flight_{flight_country}_{flight['airline']}_{flight['departure']}"):
                    msg = f"Book {flight['airline']} flight to {flight_country}"
                    st.session_state.messages.append({"role": "user", "content": msg})
                    
                    # Create booking confirmation with payment link
                    booking_details = f"""
✈️ **Flight Booking Confirmed!**

**Flight Details:**
- Airline: {flight['airline']}
- Route: {flight['departure']} → {flight['arrival']}
- Duration: {flight['duration']}
- Type: {flight['type']}
- Price: ${flight['price']}

**Next Steps:**
1. Complete payment: [Pay Now](https://www.expedia.com/Flights)
2. Check-in opens 24 hours before departure
3. Booking reference will be sent to your email

**Alternative Booking Options:**
- Expedia: https://www.expedia.com/Flights
- Kayak: https://www.kayak.com/flights
- Skyscanner: https://www.skyscanner.com/
- Direct Airline: {flight['airline']} official website
"""
                    st.session_state.messages.append({"role": "assistant", "content": booking_details})
                    st.rerun()
    
    st.divider()
    
    if st.button("🔄 Reset Chat"):
        st.session_state.messages = []
        st.session_state.langgraph_state = None
        if st.session_state.langchain_agent:
            st.session_state.langchain_agent.reset_conversation()
        if st.session_state.langgraph_agent:
            st.session_state.langgraph_state = None
        st.rerun()

# Chat display
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "metadata" in message:
            with st.expander("🔍 Debug Info"):
                st.json(message["metadata"])

# Chat input
if prompt := st.chat_input("Ask about destinations, book trips, or plan itineraries..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Get response based on mode
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                if st.session_state.mode == 'langgraph':
                    # LangGraph workflow
                    response, state = langgraph_agent.chat(prompt, st.session_state.langgraph_state)
                    st.session_state.langgraph_state = state
                    
                    # Judge evaluation
                    if st.session_state.use_judge:
                        with st.spinner("Judge evaluating..."):
                            evaluation = judge_llm.evaluate_response(prompt, response)
                            
                            if evaluation.get("score", 10) < 8:
                                response = judge_llm.improve_response(prompt, response, evaluation.get("improvements", ""))
                                st.caption(f"⚖️ Judge improved response (Score: {evaluation.get('score')}/10)")
                    
                    st.markdown(response)
                    
                    # Show workflow info
                    if state.get('stage'):
                        st.caption(f"🔀 Workflow: {state['stage']}")
                    
                    metadata = {
                        "mode": "langgraph",
                        "stage": state.get('stage', 'N/A'),
                        "messages_count": len(state.get('messages', []))
                    }
                    
                    if st.session_state.use_judge:
                        metadata["judge_score"] = evaluation.get("score", "N/A")
                    
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response,
                        "metadata": metadata
                    })
                
                else:
                    # LangChain conversational
                    response = langchain_agent.chat(prompt)
                    
                    # Judge evaluation
                    if st.session_state.use_judge:
                        with st.spinner("Judge evaluating..."):
                            evaluation = judge_llm.evaluate_response(prompt, response)
                            
                            if evaluation.get("score", 10) < 8:
                                response = judge_llm.improve_response(prompt, response, evaluation.get("improvements", ""))
                                st.caption(f"⚖️ Judge improved response (Score: {evaluation.get('score')}/10)")
                    
                    st.markdown(response)
                    
                    st.caption("💬 Using conversation memory + RAG")
                    
                    metadata = {"mode": "langchain"}
                    if st.session_state.use_judge:
                        metadata["judge_score"] = evaluation.get("score", "N/A")
                    
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response,
                        "metadata": metadata
                    })
                
            except Exception as e:
                error_msg = f"❌ Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })
    
    st.rerun()

# Footer
st.divider()
col1, col2, col3 = st.columns(3)
with col1:
    st.caption("🔗 **LangChain**: Memory + RAG")
with col2:
    st.caption("🔀 **LangGraph**: State workflows")
with col3:
    st.caption("⚖️ **Judge LLM**: Quality control")
