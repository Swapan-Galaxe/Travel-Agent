from typing import TypedDict, Annotated, Union
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import os

class TravelState(TypedDict):
    messages: list[Union[HumanMessage, AIMessage]]
    country: str
    budget: int
    dates: dict
    booking_details: dict
    stage: str

class LangGraphTravelAgent:
    def __init__(self, api_key=None):
        self.llm = ChatOpenAI(model="gpt-4", api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self.destinations = {
            "Thailand": {"cost_per_day": 40, "highlights": "Beaches, Temples, Street Food"},
            "Vietnam": {"cost_per_day": 35, "highlights": "Culture, Nature, Cuisine"},
            "Portugal": {"cost_per_day": 70, "highlights": "History, Beaches, Wine"},
            "Greece": {"cost_per_day": 75, "highlights": "Islands, Ancient Sites, Food"},
            "Mexico": {"cost_per_day": 50, "highlights": "Beaches, Ruins, Culture"},
            "Poland": {"cost_per_day": 45, "highlights": "History, Architecture, Food"},
            "Turkey": {"cost_per_day": 40, "highlights": "History, Bazaars, Cuisine"},
            "Czech Republic": {"cost_per_day": 60, "highlights": "Architecture, Beer, Castles"},
            "Indonesia": {"cost_per_day": 35, "highlights": "Beaches, Temples, Nature"},
            "Hungary": {"cost_per_day": 50, "highlights": "Thermal Baths, Architecture, Wine"},
            "Morocco": {"cost_per_day": 45, "highlights": "Deserts, Markets, Culture"},
            "Colombia": {"cost_per_day": 40, "highlights": "Coffee, Nature, Colonial Cities"},
            "Spain": {"cost_per_day": 80, "highlights": "Culture, Beaches, Cuisine"},
            "Croatia": {"cost_per_day": 65, "highlights": "Coast, Islands, History"},
            "Peru": {"cost_per_day": 50, "highlights": "Machu Picchu, Cuisine, Nature"}
        }
        self.graph = self._build_graph()
    
    def _build_graph(self):
        workflow = StateGraph(TravelState)
        
        workflow.add_node("understand_intent", self.understand_intent)
        workflow.add_node("suggest_destinations", self.suggest_destinations)
        workflow.add_node("collect_booking_info", self.collect_booking_info)
        workflow.add_node("generate_itinerary", self.generate_itinerary)
        workflow.add_node("confirm_booking", self.confirm_booking)
        workflow.add_node("handle_general", self.handle_general)
        
        workflow.set_entry_point("understand_intent")
        
        workflow.add_conditional_edges(
            "understand_intent",
            self.route_intent,
            {
                "suggest": "suggest_destinations",
                "book": "collect_booking_info",
                "itinerary": "generate_itinerary",
                "end": "handle_general"
            }
        )
        
        workflow.add_edge("suggest_destinations", END)
        workflow.add_edge("collect_booking_info", "confirm_booking")
        workflow.add_edge("generate_itinerary", END)
        workflow.add_edge("confirm_booking", END)
        workflow.add_edge("handle_general", END)
        
        return workflow.compile()
    
    def understand_intent(self, state: TravelState) -> TravelState:
        last_message = state["messages"][-1].content if state["messages"] else ""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a travel intent classifier. Classify user intent as: 'suggest' (destination recommendations), 'book' (booking request), 'itinerary' (trip planning), or 'general' (other)."),
            ("user", f"User message: {last_message}\n\nClassify intent (one word only):")
        ])
        
        response = self.llm.invoke(prompt.format_messages())
        state["stage"] = response.content.lower().strip()
        return state
    
    def route_intent(self, state: TravelState) -> str:
        stage = state.get("stage", "general")
        if "suggest" in stage or "recommend" in stage:
            return "suggest"
        elif "book" in stage:
            return "book"
        elif "itinerary" in stage or "plan" in stage:
            return "itinerary"
        return "end"
    
    def suggest_destinations(self, state: TravelState) -> TravelState:
        last_message = state["messages"][-1].content if state["messages"] else ""
        
        destinations_text = "\n".join([f"{k}: ${v['cost_per_day']}/day - {v['highlights']}" 
                                       for k, v in self.destinations.items()])
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", f"You are a travel expert. Available destinations:\n{destinations_text}\n\nProvide personalized recommendations based on user preferences."),
            ("user", last_message)
        ])
        
        response = self.llm.invoke(prompt.format_messages())
        state["messages"].append(AIMessage(content=response.content))
        return state
    
    def collect_booking_info(self, state: TravelState) -> TravelState:
        last_message = state["messages"][-1].content if state["messages"] else ""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", "Extract booking details: country, dates, travelers, preferences. Ask for missing information conversationally."),
            ("user", last_message)
        ])
        
        response = self.llm.invoke(prompt.format_messages())
        state["messages"].append(AIMessage(content=response.content))
        return state
    
    def generate_itinerary(self, state: TravelState) -> TravelState:
        country = state.get("country", "")
        days = state.get("dates", {}).get("duration", 7)
        
        if not country:
            state["messages"].append(AIMessage(content="Please specify a destination for your itinerary."))
            return state
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", f"Create a detailed {days}-day itinerary for {country} including activities, food recommendations, and cultural experiences."),
            ("user", f"Generate itinerary for {country}")
        ])
        
        response = self.llm.invoke(prompt.format_messages())
        state["messages"].append(AIMessage(content=response.content))
        return state
    
    def confirm_booking(self, state: TravelState) -> TravelState:
        booking = state.get("booking_details", {})
        
        if not booking.get('country') or not booking.get('dates'):
            state["messages"].append(AIMessage(content="Please provide destination and travel dates to complete your booking."))
            return state
        
        confirmation = f"""
🎉 Booking Confirmed!
Destination: {booking.get('country', 'N/A')}
Dates: {booking.get('dates', 'N/A')}
Total: ${booking.get('total', 0)}
"""
        state["messages"].append(AIMessage(content=confirmation))
        return state
    
    def handle_general(self, state: TravelState) -> TravelState:
        """Handle general queries that don't fit specific intents"""
        last_message = state["messages"][-1].content if state["messages"] else ""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a helpful travel assistant. Answer the user's question about travel."),
            ("user", last_message)
        ])
        
        response = self.llm.invoke(prompt.format_messages())
        state["messages"].append(AIMessage(content=response.content))
        return state
    
    def chat(self, user_message: str, state: TravelState = None) -> tuple:
        if state is None:
            state = {
                "messages": [],
                "country": "",
                "budget": 0,
                "dates": {},
                "booking_details": {},
                "stage": ""
            }
        
        state["messages"].append(HumanMessage(content=user_message))
        result = self.graph.invoke(state)
        
        last_response = result["messages"][-1].content if result["messages"] else "How can I help?"
        return last_response, result
