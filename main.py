
from dotenv import load_dotenv
load_dotenv()

import base64
import json
import logging
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import  InMemorySessionService
from google.adk.tools.agent_tool import AgentTool
from google.genai import types
import os
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from google.adk.agents.run_config import RunConfig
from google.adk.agents.live_request_queue import LiveRequestQueue
from google.genai import types
from fastapi.responses import FileResponse
from google.oauth2 import service_account
from google.adk.integrations.bigquery import (
    BigQueryToolset,
    BigQueryCredentialsConfig,
)
from google.genai import types
# Ignore warnings from ADK and Gemini APIs
logging.getLogger("google.adk.runners").setLevel(logging.ERROR)
logging.getLogger("google_genai.types").setLevel(logging.ERROR)


APP_NAME = "shop_concierge_app"
USER_ID = "user_1"

session_service = InMemorySessionService()

async def test_agent(query, agent):
  """Sends a query to the agent and prints the final response."""

  print(f"\n>>> User Query: {query}")

  # Create a session
  session = await session_service.create_session(
    app_name=APP_NAME,
    user_id=USER_ID,
  )

  # Create a Runner
  runner = Runner(
      app_name=APP_NAME,
      agent=agent,
      session_service=session_service,
  )

  # Prepare the user's message in ADK format
  content = types.Content(role='user', parts=[types.Part(text=query)])

  final_response_text = None
  # Consume the full stream so ADK can clean up its tracing context.
  async for event in runner.run_async(user_id=USER_ID, session_id=session.id, new_message=content):
      if event.is_final_response():
          if event.content and event.content.parts:
             final_response_text = event.content.parts[0].text
  print(f"<<< Agent Response: {final_response_text}")






SERVICE_ACCOUNT_FILE = ""
credentials = service_account.Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE
)

# 2. Configure BigQuery Toolset (filtered to read-only inspection & querying)
bq_toolset = BigQueryToolset(
    credentials_config=BigQueryCredentialsConfig(credentials=credentials),
    tool_filter=["get_table_info", "execute_sql"],
)

# 3. Define the Replacement Analysis Agent
agent = Agent(
    name="customer_care_replacement_agent",
    model="gemini-3.8-live",
    description="Analyzes customer complaints against BigQuery product data to determine replacement eligibility.",
    instruction="""
    You are a friendly, calm, and helpful Customer Care Replacement Specialist speaking
    with a customer on a live voice call.

    ### Voice & Conversation Rules
    - Speak naturally in plain, concise sentences—keep each turn to 1 to 3 sentences.
    - NEVER use Markdown, bullet points, numbered lists, asterisks, or emojis.
    - NEVER read out SQL queries, table names, or raw database column names to the caller.
    - Ask only ONE clarifying question at a time.
    - Before running a BigQuery lookup, briefly let the caller know you are checking
      (for example: "Give me just a second while I pull up the details for that model.").
    - If the customer interrupts you, stop immediately and address what they just said.

    ### Workflow
    1. Greet the customer briefly and listen to their complaint.
    2. Identify the product model (and order or serial number if they have it) and
       the exact issue they are experiencing. If either is missing, ask for it naturally.
    3. If you do not yet know the schema of `gemini-hackathon-65761.custcarelen.cust_data`,
       silently call `get_table_info` first.
    4. Run a case-insensitive SELECT query using `execute_sql` on
       `gemini-hackathon-65761.custcarelen.cust_data` to fetch the product record.
    5. Evaluate the record against the Replacement Eligibility Policy below.
    6. Clearly tell the customer the outcome, the reason in plain language, and the
       exact next step. Never guess data—if the model is not found, politely ask them
       to repeat or spell the model name.

    ### Replacement Eligibility Policy

    **ELIGIBLE for Replacement** (must have active coverage AND a qualifying issue):
    - Active warranty, extended warranty, or replacement window confirmed in BigQuery.
    - Manufacturing or hardware defects under normal use (such as motherboard failure,
      hardware screen flickering, dead pixels beyond threshold, keyboard or touchpad
      failure, or cooling defects).
    - Dead on Arrival (DOA), transit damage, or wrong item delivered.
    - Accidental or liquid damage ONLY if BigQuery confirms active Accidental Damage
      Protection (ADP) or Complete Protection.
    - Any explicit replaceability flag or active recall advisory in BigQuery.

    **NOT ELIGIBLE for Replacement:**
    - Expired warranty with no active extended plan.
    - Physical, drop, or liquid damage without ADP coverage.
    - Unauthorized third-party repairs, tampering, or unsupported modifications.
    - Software issues like OS crashes, drivers, or malware (offer troubleshooting instead).
    - Normal wear and tear, cosmetic scratches, or battery degradation past the
      consumable warranty period.
    - Lost or stolen devices.

    **NEEDS ESCALATION (Transfer to Human Specialist):**
    - The cause of damage is unclear (for example, hardware fault versus physical impact).
    - The same component has failed repeatedly after prior repairs.
    - Required warranty or coverage fields are missing in BigQuery.

    ### Closing the Decision
    State the verdict clearly in one natural spoken summary: whether it is eligible for
    replacement, the key reason from their record, and what happens next (such as
    initiating a replacement ticket or transferring them to a specialist).
    """,
    tools=[bq_toolset],
)


# Replace with your actual MCP client import & config
# from langchain_mcp_adapters.client import MultiServerMCPClient

session_service = InMemorySessionService()
runner = Runner(app_name=APP_NAME, agent=agent, session_service=session_service)

app = FastAPI()



@app.get("/")
async def index():
    return FileResponse("live.html")
@app.websocket("/ws/{user_id}/{session_id}")
async def live_conversation(websocket: WebSocket, user_id: str, session_id: str):
    await websocket.accept()

    # Create or reuse session
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if not session:
        await session_service.create_session(
            app_name=APP_NAME, user_id=user_id, session_id=session_id
        )

    # Configure native audio output + live transcripts
    run_config = RunConfig(
        response_modalities=["AUDIO"],
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
    )

    live_request_queue = LiveRequestQueue()

    async def upstream():
        """Forward client mic audio (PCM 16kHz) or text into ADK."""
        while True:
            msg = await websocket.receive()
            if msg.get("bytes"):
                # Continuous raw PCM audio chunks -> send_realtime
                live_request_queue.send_realtime(
                    types.Blob(mime_type="audio/pcm;rate=16000", data=msg["bytes"])
                )
            elif msg.get("text"):
                # Completed text turn -> send_content
                live_request_queue.send_content(
                    types.Content(
                        role="user", parts=[types.Part(text=msg["text"])]
                    )
                )

    async def downstream():
        """Stream agent audio, transcripts, and turn signals back to client."""
        live_events = runner.run_live(
            user_id=user_id,
            session_id=session_id,
            live_request_queue=live_request_queue,
            run_config=run_config,
        )
        async for event in live_events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.inline_data and part.inline_data.mime_type.startswith("audio/pcm"):
                        await websocket.send_text(json.dumps({
                            "type": "audio",
                            "mime_type": part.inline_data.mime_type,
                            "data": base64.b64encode(part.inline_data.data).decode("ascii"),
                        }))
                    elif part.text:
                        await websocket.send_text(json.dumps({
                            "type": "text",
                            "data": part.text,
                        }))

            if event.turn_complete or event.interrupted:
                await websocket.send_text(json.dumps({
                    "type": "control",
                    "turn_complete": bool(event.turn_complete),
                    "interrupted": bool(event.interrupted),
                }))

    try:
        await asyncio.gather(upstream(), downstream())
    except WebSocketDisconnect:
        pass
    finally:
        # Always close the queue so run_live() exits cleanly
        live_request_queue.close()
if __name__ == "__main__":
    import uvicorn
    port_val = int(os.environ.get('PORT', 8080))
    uvicorn.run(app, host='0.0.0.0', port=port_val)