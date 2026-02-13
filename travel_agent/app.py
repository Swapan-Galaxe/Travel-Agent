import streamlit as st
from langchain_agent import LangChainTravelAgent
from langgraph_agent import LangGraphTravelAgent
from judge_llm import JudgeLLM
from dotenv import load_dotenv
import os
import json

load_dotenv()

st.set_page_config(page_title="AI Travel Agent", page_icon="✈️", layout="wide")

st.markdown("""
<style>
    .main-header {text-align: center; padding: 1.5rem; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); border-radius: 10px; margin-bottom: 1rem;}
    .main-header h1 {color: white; margin: 0; font-size: 2.5rem;}
    .stButton>button {border-radius: 20px; font-weight: 600;}
</style>
""", unsafe_allow_html=True)

if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'bookings' not in st.session_state:
    st.session_state.bookings = []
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
    st.session_state.use_judge = True

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    st.error("⚠️ OPENAI_API_KEY not set!")
    st.stop()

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
    st.error(f"❌ Error: {str(e)}")
    st.stop()

st.markdown('<div class="main-header"><h1>✈️ AI Travel Booking Agent</h1></div>', unsafe_allow_html=True)

col1, col2, col3 = st.columns([1, 1, 1])
with col1:
    mode = st.radio("Mode", ["🔀 LangGraph", "💬 LangChain"], horizontal=True, label_visibility="collapsed")
    st.session_state.mode = 'langgraph' if 'LangGraph' in mode else 'langchain'
with col2:
    st.session_state.use_judge = st.toggle("⚖️ Judge LLM", value=st.session_state.use_judge)
with col3:
    if st.button("🔄 Reset", use_container_width=True):
        st.session_state.messages = []
        st.session_state.langgraph_state = None
        if st.session_state.langchain_agent:
            st.session_state.langchain_agent.reset_conversation()
        st.rerun()

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(["💬 Chat", "📋 My Bookings", "✈️ Delhi Flights", "🌍 Global Flights", "🏨 Hotels", "🎯 Tours", "📍 Search"])

with tab1:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    if prompt := st.chat_input("Ask about destinations, book trips, or plan itineraries..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    if st.session_state.mode == 'langgraph':
                        response, state = langgraph_agent.chat(prompt, st.session_state.langgraph_state)
                        st.session_state.langgraph_state = state
                        
                        if st.session_state.use_judge:
                            evaluation = judge_llm.evaluate_response(prompt, response)
                            if evaluation.get("score", 10) < 8:
                                response = judge_llm.improve_response(prompt, response, evaluation.get("improvements", ""))
                                st.caption(f"⚖️ Improved (Score: {evaluation.get('score')}/10)")
                        
                        st.markdown(response)
                        if state.get('stage'):
                            st.caption(f"🔀 {state['stage']}")
                        
                        st.session_state.messages.append({"role": "assistant", "content": response})
                    
                    else:
                        response = langchain_agent.chat(prompt)
                        
                        if st.session_state.use_judge:
                            evaluation = judge_llm.evaluate_response(prompt, response)
                            if evaluation.get("score", 10) < 8:
                                response = judge_llm.improve_response(prompt, response, evaluation.get("improvements", ""))
                                st.caption(f"⚖️ Improved (Score: {evaluation.get('score')}/10)")
                        
                        st.markdown(response)
                        st.caption("💬 Memory + RAG")
                        
                        st.session_state.messages.append({"role": "assistant", "content": response})
                    
                except Exception as e:
                    error_msg = f"❌ Error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
        
        st.rerun()
    
    st.divider()
    st.markdown("### ⚡ Quick Actions")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("💰 Budget < $500", use_container_width=True):
            st.session_state.messages.append({"role": "user", "content": "Suggest destinations under $500"})
            st.rerun()
    with col2:
        if st.button("🏖️ Beaches", use_container_width=True):
            st.session_state.messages.append({"role": "user", "content": "I love beaches and food"})
            st.rerun()
    with col3:
        if st.button("📅 Thailand 7D", use_container_width=True):
            st.session_state.messages.append({"role": "user", "content": "Plan a 7-day trip to Thailand"})
            st.rerun()

with tab2:
    st.markdown("### 📋 My Bookings")
    
    if st.session_state.bookings:
        for idx, booking in enumerate(st.session_state.bookings, 1):
            with st.expander(f"Booking #{idx} - {booking['type']} - {booking['title']}"):
                st.markdown(booking['details'])
                if st.button(f"🗑️ Remove", key=f"remove_{idx}"):
                    st.session_state.bookings.pop(idx-1)
                    st.rerun()
        
        st.divider()
        if st.button("🗑️ Clear All Bookings", type="secondary"):
            st.session_state.bookings = []
            st.rerun()
    else:
        st.info("📭 No bookings yet. Book flights or tours to see them here!")

with tab3:
    st.markdown("### ✈️ Flights from Delhi")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        currency_rates = {"INR": 83, "USD": 1}
        selected_currency = st.selectbox("Currency", ["INR (₹)", "USD ($)"])
        currency_code = "INR" if "INR" in selected_currency else "USD"
        currency_symbol = "₹" if currency_code == "INR" else "$"
        rate = currency_rates[currency_code]
    with col3:
        travel_date = st.date_input("📅 Travel Date")
    
    flights_delhi_path = os.path.join(os.path.dirname(__file__), 'flights_delhi.json')
    try:
        with open(flights_delhi_path, 'r') as f:
            flights_delhi_data = json.load(f)
    except:
        flights_delhi_data = {}
    
    hotels_path = os.path.join(os.path.dirname(__file__), 'hotels.json')
    try:
        with open(hotels_path, 'r') as f:
            hotels_data = json.load(f)
    except:
        hotels_data = {}
    
    if flights_delhi_data:
        with col2:
            flight_country_delhi = st.selectbox("Destination", list(flights_delhi_data.keys()))
        
        if flight_country_delhi:
            flights = flights_delhi_data[flight_country_delhi]['from_delhi']
            
            for flight in flights:
                price_converted = int(flight['price'] * rate)
                timings_count = len(flight.get('timings', []))
                
                with st.expander(f"✈️ {flight['airline']} - {currency_symbol}{price_converted:,} | {flight['departure']} → {flight['arrival']} | {timings_count} flights | {flight['duration']}"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Distance", f"{flight['distance_km']} km")
                    with col2:
                        st.metric("Type", flight['type'])
                    with col3:
                        st.metric("Flights/Day", timings_count)
                    
                    st.markdown("---")
                    st.markdown("**🕐 Available Timings:**")
                    
                    for idx, timing in enumerate(flight.get('timings', []), 1):
                        col1, col2, col3 = st.columns([2, 2, 1])
                        with col1:
                            st.markdown(f"**Flight {idx}**")
                        with col2:
                            st.markdown(f"🛫 {timing['depart']} → 🛬 {timing['arrive']}")
                        with col3:
                            if st.button("Book", key=f"fd_{flight_country_delhi}_{flight['airline']}_{idx}"):
                                booking_title = f"{flight['airline']} - Delhi to {flight_country_delhi}"
                                
                                # Get local tours for destination
                                agents_path = os.path.join(os.path.dirname(__file__), 'agents.json')
                                try:
                                    with open(agents_path, 'r') as f:
                                        agents_data = json.load(f)
                                    local_tours = ""
                                    if flight_country_delhi in agents_data:
                                        local_tours = "\n\n**🎯 Local Tours Available:**\n"
                                        for agent in agents_data[flight_country_delhi]['agents']:
                                            local_tours += f"\n**{agent['name']}** ({agent['rating']}⭐)\n"
                                            for tour in agent['tours']:
                                                local_tours += f"- {tour['name']} ({tour['duration']}, ${tour['price']})\n"
                                        local_tours += "\n**Payment Options:**\n- [Viator](https://www.viator.com/)\n- [GetYourGuide](https://www.getyourguide.com/)\n- [Klook](https://www.klook.com/)\n"
                                except:
                                    local_tours = ""
                                
                                booking_details = f"""✈️ **Flight Booking**

**Airline:** {flight['airline']}
**Route:** Delhi DEL → {flight['arrival']}
**Travel Date:** {travel_date.strftime('%d %b %Y')}
**Departure:** {timing['depart']}
**Arrival:** {timing['arrive']}
**Duration:** {flight['duration']}
**Distance:** {flight['distance_km']} km
**Price:** {currency_symbol}{price_converted} ({currency_code})

**💳 Payment Options:**
- [MakeMyTrip](https://www.makemytrip.com/flights/)
- [Goibibo](https://www.goibibo.com/flights/)
- [Cleartrip](https://www.cleartrip.com/flights/)
- [Yatra](https://www.yatra.com/flights/){local_tours}
"""
                                st.session_state.bookings.append({
                                    "type": "Flight",
                                    "title": booking_title,
                                    "details": booking_details
                                })
                                st.success("✅ Added to My Bookings!")
                                st.rerun()

with tab4:
    st.markdown("### 🌍 Global Flights")
    
    flights_path = os.path.join(os.path.dirname(__file__), 'flights.json')
    try:
        with open(flights_path, 'r') as f:
            flights_data = json.load(f)
    except:
        flights_data = {}
    
    hotels_path = os.path.join(os.path.dirname(__file__), 'hotels.json')
    try:
        with open(hotels_path, 'r') as f:
            hotels_data = json.load(f)
    except:
        hotels_data = {}
    
    flight_country = st.selectbox("Select Destination", list(flights_data.keys()))
    
    if flight_country:
        flights = flights_data[flight_country]['flights']
        
        for flight in flights:
            with st.expander(f"✈️ {flight['airline']} - ${flight['price']} | {flight['duration']} | {flight['type']}"):
                col1, col2, col3 = st.columns([2, 2, 1])
                with col1:
                    st.markdown(f"**Route:** {flight['departure']} → {flight['arrival']}")
                with col2:
                    st.markdown(f"**Duration:** {flight['duration']}")
                with col3:
                    if st.button("Book", key=f"gf_{flight_country}_{flight['airline']}_{flight['departure']}"):
                        booking_title = f"{flight['airline']} to {flight_country}"
                        
                        # Get local tours for destination
                        agents_path = os.path.join(os.path.dirname(__file__), 'agents.json')
                        try:
                            with open(agents_path, 'r') as f:
                                agents_data = json.load(f)
                            local_tours = ""
                            if flight_country in agents_data:
                                local_tours = "\n\n**🎯 Local Tours Available:**\n"
                                for agent in agents_data[flight_country]['agents']:
                                    local_tours += f"\n**{agent['name']}** ({agent['rating']}⭐)\n"
                                    for tour in agent['tours']:
                                        local_tours += f"- {tour['name']} ({tour['duration']}, ${tour['price']})\n"
                                local_tours += "\n**Payment Options:**\n- [Viator](https://www.viator.com/)\n- [GetYourGuide](https://www.getyourguide.com/)\n- [Klook](https://www.klook.com/)\n"
                        except:
                            local_tours = ""
                        
                        booking_details = f"""✈️ **Flight Booking**

**Airline:** {flight['airline']}
**Route:** {flight['departure']} → {flight['arrival']}
**Duration:** {flight['duration']}
**Type:** {flight['type']}
**Price:** ${flight['price']}

**💳 Payment Options:**
- [Expedia](https://www.expedia.com/Flights)
- [Kayak](https://www.kayak.com/flights)
- [Skyscanner](https://www.skyscanner.com/)
- [Google Flights](https://www.google.com/travel/flights){local_tours}
"""
                        st.session_state.bookings.append({
                            "type": "Flight",
                            "title": booking_title,
                            "details": booking_details
                        })
                        st.success("✅ Added to My Bookings!")
                        st.rerun()

with tab5:
    st.markdown("### 🏨 Hotels")
    
    hotels_path = os.path.join(os.path.dirname(__file__), 'hotels.json')
    try:
        with open(hotels_path, 'r') as f:
            hotels_data = json.load(f)
    except:
        hotels_data = {}
    
    col1, col2 = st.columns([1, 3])
    with col1:
        hotel_filter = st.radio("Filter by Type", ["All", "5-Star", "4-Star", "3-Star"])
    with col2:
        hotel_country = st.selectbox("Select Destination", list(hotels_data.keys()), key="hotel_country")
    
    if hotel_country:
        hotels = hotels_data[hotel_country]['hotels']
        if hotel_filter != "All":
            hotels = [h for h in hotels if h['type'] == hotel_filter]
        
        # Group hotels by city
        cities = {}
        for hotel in hotels:
            city = hotel.get('city', 'Unknown')
            if city not in cities:
                cities[city] = []
            cities[city].append(hotel)
        
        # Display hotels grouped by city
        for city, city_hotels in cities.items():
            st.markdown(f"#### 🏛️ {city}")
            for hotel in city_hotels:
                with st.expander(f"🏨 {hotel['name']} - ${hotel['price_per_night']}/night | {hotel['rating']}⭐ | {hotel['type']}"):
                    col1, col2 = st.columns([1, 2])
                    with col1:
                        st.image(hotel.get('image', 'https://images.unsplash.com/photo-1566073771259-6a8506099945?w=400'), use_container_width=True)
                    with col2:
                        st.markdown(f"**Type:** {hotel['type']}")
                        st.markdown(f"**Rating:** {hotel['rating']}⭐")
                        st.markdown(f"**Price:** ${hotel['price_per_night']}/night")
                        
                        st.markdown("**💳 Quick Payment:**")
                        pay_col1, pay_col2, pay_col3 = st.columns(3)
                        with pay_col1:
                            st.link_button("Booking.com", "https://www.booking.com/", use_container_width=True)
                        with pay_col2:
                            st.link_button("Agoda", "https://www.agoda.com/", use_container_width=True)
                        with pay_col3:
                            st.link_button("Hotels.com", "https://www.hotels.com/", use_container_width=True)
            st.markdown("---")

with tab6:
    st.markdown("### 🎯 Local Tour Agents")
    
    agents_path = os.path.join(os.path.dirname(__file__), 'agents.json')
    try:
        with open(agents_path, 'r') as f:
            agents_data = json.load(f)
    except:
        agents_data = {}
    
    selected_country = st.selectbox("Select Country", list(agents_data.keys()))
    
    if selected_country:
        agents = agents_data[selected_country]['agents']
        
        for agent in agents:
            with st.expander(f"⭐ {agent['name']} - {agent['rating']}/5"):
                for tour in agent['tours']:
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        st.markdown(f"**{tour['name']}**")
                    with col2:
                        st.caption(f"⏱️ {tour['duration']}")
                    with col3:
                        st.caption(f"💰 ${tour['price']}")
                
                if st.button(f"📞 Book {agent['name']}", key=f"{selected_country}_{agent['name']}"):
                    booking_title = f"{agent['name']} - {selected_country}"
                    tours_list = "\n".join([f"- {tour['name']} ({tour['duration']}, ${tour['price']})" for tour in agent['tours']])
                    booking_details = f"""🎯 **Tour Booking**

**Agent:** {agent['name']}
**Country:** {selected_country}
**Rating:** {agent['rating']}/5

**Tours:**
{tours_list}

**Payment Options:**
- [Viator](https://www.viator.com/)
- [GetYourGuide](https://www.getyourguide.com/)
- [Klook](https://www.klook.com/)
- [TripAdvisor](https://www.tripadvisor.com/Attractions)
- [Airbnb Experiences](https://www.airbnb.com/experiences)
"""
                    st.session_state.bookings.append({
                        "type": "Tour",
                        "title": booking_title,
                        "details": booking_details
                    })
                    st.success("✅ Added to My Bookings!")
                    st.rerun()

with tab7:
    st.markdown("### 📍 Find Destinations by Distance")
    
    from travel_agent import TravelAgent
    temp_agent = TravelAgent()
    
    col1, col2 = st.columns(2)
    with col1:
        departure_city = st.text_input("Departure City", value="Delhi")
    with col2:
        max_distance = st.slider("Maximum Distance (km)", 1000, 10000, 5000, 500)
    
    if st.button("🔍 Search Destinations", use_container_width=True):
        try:
            from geopy.geocoders import Nominatim
            from geopy.exc import GeocoderTimedOut, GeocoderServiceError
            geolocator = Nominatim(user_agent="travel_agent")
            location = geolocator.geocode(departure_city)
            
            if location:
                departure_coords = (location.latitude, location.longitude)
                nearby = []
                for country, info in temp_agent.destinations.items():
                    distance = temp_agent.calculate_distance(departure_coords, info["coords"])
                    if distance <= max_distance:
                        nearby.append({
                            "country": country,
                            "distance_km": round(distance),
                            "cost_per_day": info["cost_per_day"],
                            "highlights": info["highlights"]
                        })
                nearby = sorted(nearby, key=lambda x: x["distance_km"])
                
                if nearby:
                    st.success(f"✅ Found {len(nearby)} destinations within {max_distance}km from {departure_city}")
                    
                    for dest in nearby:
                        with st.expander(f"📍 {dest['country']} - {dest['distance_km']} km"):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.metric("Distance", f"{dest['distance_km']} km")
                            with col2:
                                st.metric("Cost/Day", f"${dest['cost_per_day']}")
                            st.markdown(f"**Highlights:** {dest['highlights']}")
                else:
                    st.warning(f"No destinations found within {max_distance}km")
            else:
                st.error("City not found. Try another city name.")
        except:
            st.error("Error finding city. Make sure geopy is installed.")

st.divider()
col1, col2, col3 = st.columns(3)
with col1:
    st.caption("🔗 **LangChain**: Memory + RAG")
with col2:
    st.caption("🔀 **LangGraph**: Workflows")
with col3:
    st.caption("⚖️ **Judge LLM**: Quality Control")
