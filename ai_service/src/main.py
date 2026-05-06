from fastapi import FastAPI, Response
from pydantic import BaseModel
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from src.agent.graph import create_incident_agent

app = FastAPI(title="OpsAgent AI Service", description="AI-driven incident responder")

# -- SRE Observability Metrics --
HEALTH_CHECK_REQUESTS = Counter('health_check_requests_total', 'Total health checks')
AGENT_INVOCATIONS = Counter('agent_invocations_total', 'Total AI agent runs')
AGENT_LATENCY = Histogram('agent_latency_seconds', 'Time taken for agent reasoning')

# Initialize the LangGraph Agent
agent_workflow = create_incident_agent()

# Pydantic schema for the incoming webhook
class AlertPayload(BaseModel):
    description: str

@app.get("/health")
async def health_check():
    HEALTH_CHECK_REQUESTS.inc()
    return {"status": "healthy"}

@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/api/v1/resolve-incident")
async def resolve_incident(payload: AlertPayload):
    """Webhook endpoint for Prometheus/Alertmanager to trigger the AI."""
    AGENT_INVOCATIONS.inc()
    
    with AGENT_LATENCY.time():
        # Trigger the LangGraph state machine
        from langchain_core.messages import HumanMessage
        initial_state = {"messages": [HumanMessage(content=payload.description)]}
        result = agent_workflow.invoke(initial_state)
        
    return {
        "severity_detected": result.get("severity"),
        "resolution_plan": result["messages"][-1].content
    }