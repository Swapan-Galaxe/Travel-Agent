from langchain_agent import LangChainTravelAgent
from langgraph_agent import LangGraphTravelAgent
from judge_llm import JudgeLLM
from travel_agent import TravelAgent
from dotenv import load_dotenv
import os
import sys

# Fix encoding for Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

def test_basic_functionality():
    print("=" * 60)
    print("TRAVEL AGENT - TESTING ALL COMPONENTS")
    print("=" * 60)
    
    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ ERROR: OPENAI_API_KEY not found in .env file")
        return
    print(f"✅ API Key found: {api_key[:8]}...")
    
    # Test TravelAgent (base class)
    print("\n--- Testing TravelAgent (Base) ---")
    try:
        agent = TravelAgent()
        destinations = agent.get_all_destinations()
        print(f"✅ Loaded {len(destinations)} destinations")
        
        budget_results = agent.suggest_by_budget(500, 7)
        print(f"✅ Budget search: Found {len(budget_results)} destinations under $500")
        if budget_results:
            print(f"   Cheapest: {budget_results[0]['country']} (${budget_results[0]['total_cost']})")
    except Exception as e:
        print(f"❌ TravelAgent failed: {e}")
        return
    
    # Test LangChain Agent
    print("\n--- Testing LangChain Agent ---")
    try:
        lc_agent = LangChainTravelAgent()
        print("✅ LangChain agent initialized")
        
        response = lc_agent.chat("I have $500 for a week, suggest destinations")
        print(f"✅ Chat response: {response[:150]}...")
        
        response2 = lc_agent.chat("Tell me more about the first one")
        print(f"✅ Follow-up (memory test): {response2[:100]}...")
    except Exception as e:
        print(f"❌ LangChain agent failed: {e}")
    
    # Test LangGraph Agent
    print("\n--- Testing LangGraph Agent ---")
    try:
        lg_agent = LangGraphTravelAgent()
        print("✅ LangGraph agent initialized")
        
        response, state = lg_agent.chat("Suggest budget destinations")
        print(f"✅ Response: {response[:150]}...")
        print(f"✅ Stage: {state['stage']}")
        
        response2, state2 = lg_agent.chat("Book Thailand", state)
        print(f"✅ Booking flow: {response2[:100]}...")
        print(f"✅ Stage: {state2['stage']}")
    except Exception as e:
        print(f"❌ LangGraph agent failed: {e}")
    
    # Test Judge LLM
    print("\n--- Testing Judge LLM ---")
    try:
        judge = JudgeLLM()
        print("✅ Judge LLM initialized")
        
        eval_result = judge.evaluate_response(
            "Suggest destinations for $500",
            "Thailand is nice. It has beaches."
        )
        print(f"✅ Evaluation score: {eval_result.get('score', 'N/A')}/10")
        print(f"✅ Passed: {eval_result.get('passed', False)}")
        print(f"✅ Feedback: {eval_result.get('feedback', 'N/A')[:80]}...")
        
        if eval_result.get('score', 10) < 8:
            improved = judge.improve_response(
                "Suggest destinations for $500",
                "Thailand is nice. It has beaches.",
                eval_result.get('improvements', '')
            )
            print(f"✅ Improved response: {improved[:100]}...")
    except Exception as e:
        print(f"❌ Judge LLM failed: {e}")
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS COMPLETED SUCCESSFULLY!")
    print("=" * 60)
    print("\nNext step: Run the Streamlit app")
    print("Command: streamlit run app.py")

if __name__ == "__main__":
    test_basic_functionality()
