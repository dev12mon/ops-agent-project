import os
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from .state import AgentState

# 1. Load .env explicitly
# Using __file__ ensures it finds the .env even if you run from different folders
current_dir = os.path.dirname(os.path.abspath(__file__))
# Look for .env in the ai_service root (two levels up from graph.py)
dotenv_path = os.path.join(current_dir, "../../.env")
load_dotenv(dotenv_path=dotenv_path)

# 2. Get the key and check if it's actually there
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    # Fail fast with a clear message during SRE debugging
    raise ValueError("GOOGLE_API_KEY not found. Check your ai_service/.env file.")

# 3. Initialize LLM with explicit key to bypass Pydantic validation issues
llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-flash", 
    google_api_key=api_key,
    temperature=0
)

# ... rest of your analyze_incident and propose_resolution functions stay the same ...
def analyze_incident(state: AgentState):
    """Node 1: Use LLM to extract severity and categorize the incident."""
    messages = state.get("messages", [])
    last_message = messages[-1].content if messages else "Unknown Alert"
    
    # Prompt the LLM to act as a triage system
    prompt = f"""
    You are an expert SRE Incident Analyzer. 
    Analyze the following alert and determine its severity (LOW, MEDIUM, HIGH, CRITICAL).
    Return ONLY the severity level as a single word.
    
    Alert: {last_message}
    """
    
    response = llm.invoke([HumanMessage(content=prompt)])
    # Clean up the response to ensure it's just the word
    severity = response.content.strip().upper() 
    
    return {
        "incident_description": last_message,
        "severity": severity,
        "status": "Analyzing Environment"
    }

def propose_resolution(state: AgentState):
    """Node 2: Use LLM to draft a resolution plan based on SRE best practices."""
    desc = state.get('incident_description')
    sev = state.get('severity')
    
    # Give the LLM its persona and context
    sys_msg = SystemMessage(content="You are a Principal SRE. Draft a concise, step-by-step mitigation plan for this incident. Focus on observability and infrastructure checks.")
    user_msg = HumanMessage(content=f"Severity: {sev}\nAlert: {desc}")
    
    response = llm.invoke([sys_msg, user_msg])
    
    return {
        "messages": [response],
        "status": "Resolution Proposed"
    }

def create_incident_agent():
    """Compiles the nodes and edges into a LangGraph state machine."""
    workflow = StateGraph(AgentState)
    
    workflow.add_node("analyzer", analyze_incident)
    workflow.add_node("resolver", propose_resolution)
    
    workflow.add_edge(START, "analyzer")
    workflow.add_edge("analyzer", "resolver")
    workflow.add_edge("resolver", END)
    
    return workflow.compile()