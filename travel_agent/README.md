# Travel Agent - LangChain & LangGraph Powered

An intelligent travel booking assistant using LangChain and LangGraph for natural conversations and complex workflows.

## Features
- 🤖 AI-powered natural language understanding
- 💬 Conversation memory and context awareness
- 🔍 RAG-based destination search
- 🔀 Multi-step booking workflows with state management
- 🎯 Intent classification and routing
- ✨ Personalized recommendations
- ⚖️ Judge LLM for response quality control

## Installation

```bash
pip install -r requirements.txt
```

## Setup

1. Create a `.env` file in the project root:
```bash
OPENAI_API_KEY=your-api-key-here
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Unified Chatbot UI
```bash
pip install -r requirements.txt
streamlit run app.py
```

Make sure to set your API key in `.env` file first!

The UI lets you switch between:
- **LangGraph Mode**: Workflow-based with intent routing
- **LangChain Mode**: Conversational with memory + RAG

### LangChain Agent (Conversational AI)
```python
from langchain_agent import LangChainTravelAgent

agent = LangChainTravelAgent()

# Natural conversation
response = agent.chat("I have $500 for a week, love beaches and food")
print(response)

# Budget suggestions
response = agent.suggest_by_budget(500, 7)
print(response)

# Generate itinerary
response = agent.generate_itinerary("Thailand", 7, ["temples", "beaches", "food"])
print(response)

# Cultural insights
response = agent.get_cultural_tips("Vietnam")
print(response)
```

### LangGraph Agent (Workflow Management)
```python
from langgraph_agent import LangGraphTravelAgent

agent = LangGraphTravelAgent()

# Start conversation
response, state = agent.chat("Suggest budget destinations")
print(response)

# Continue with state
response, state = agent.chat("Book Thailand", state)
print(response)
```

## Architecture

### LangChain Features
- **Conversational Memory**: Remembers chat history
- **RAG (Retrieval Augmented Generation)**: Vector search across 15 destinations
- **Prompt Templates**: Consistent, high-quality responses
- **Chains**: Modular, reusable components

### LangGraph Features
- **State Management**: Tracks booking flow across steps
- **Conditional Routing**: Dynamic branching based on intent
- **Multi-Step Workflows**: Complex booking processes
- **Error Recovery**: Handles incomplete information

## Destinations (15 Countries)

**Low Budget** ($35-50/day):
- Vietnam, Indonesia, Thailand, Turkey, Colombia, Morocco, Poland, Hungary, Mexico

**Medium Budget** ($50-80/day):
- Peru, Czech Republic, Croatia, Portugal, Greece, Spain

## Learn More

See [LANGCHAIN_LANGGRAPH_GUIDE.md](LANGCHAIN_LANGGRAPH_GUIDE.md) for detailed explanations, comparisons, and use cases.
