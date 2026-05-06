from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    # add_messages ensures new messages are appended, not overwritten
    messages: Annotated[list, add_messages]
    
    # We will extract these details from the incoming alert
    incident_description: str
    severity: str
    status: str