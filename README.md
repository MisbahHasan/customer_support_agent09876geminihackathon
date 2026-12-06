# customer_support_agent09876geminihackathon

# Customer Support Live Agent

A real-time customer care agent built with Gemini, Google ADK, and FastAPI. The
application supports microphone audio and text conversations, streams spoken
responses to the browser, and evaluates replacement eligibility using a
BigQuery customer-data table.

## Features

- Live microphone input with 16 kHz PCM audio streaming
- Gemini Live voice responses with browser audio playback
- Text chat in addition to voice input
- Streaming transcripts and interruption handling
- BigQuery lookup tools for product information and customer records
- Replacement eligibility decisions with human-escalation guidance

## Project Structure

| File | Purpose |
| --- | --- |
| `main.py` | FastAPI server, ADK live runner, Gemini agent, and BigQuery tools |
| `live.html` | Browser UI for voice/text sessions and WebSocket audio streaming |

## Requirements

- Python 3.10 or newer
- A Google Cloud project with Gemini Live and BigQuery APIs enabled
- Google Application Credentials for a service account
- A BigQuery table containing the product and warranty information used for
  replacement decisions
- Microphone access through `localhost` or a browser-accessible HTTPS origin

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn python-dotenv google-adk google-genai google-cloud-bigquery google-auth
```

## Google Cloud and BigQuery Configuration

The application currently uses this service-account file:

```text
gemini-hackathon-65761-d3bdc4330eff.json
```

Place the JSON key in the project root with that exact name, or update
`SERVICE_ACCOUNT_FILE` in `main.py`. The service account should have permission
to inspect and query the BigQuery dataset.

The agent is configured to query:

```text
gemini-hackathon-65761.custcarelen.cust_data
```

Create the table or update that fully qualified table name in `main.py` if your
project or dataset uses different values.

> Never commit a service-account key or any customer data containing secrets.
> Keep production credentials outside the repository and use a secret manager
> or workload identity when deploying.

## Run the Application

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8080
```

Open [http://localhost:8080](http://localhost:8080), select **Start Live
Session**, and allow microphone access in the browser.

To change the default port when using `python main.py`:

```bash
PORT=8080 python main.py
```

## Using the Agent

1. Click **Start Live Session** or send a text message.
2. Describe the product model and the problem.
3. The agent asks one clarifying question at a time when details are missing.
4. It checks BigQuery and returns an eligibility decision or escalates the issue.
5. Use **Stop** to end the session and release the microphone.

Text and voice turns share the same WebSocket session. The browser automatically
creates a new session ID for each page connection.

## Deployment

This FastAPI application can be deployed to a service that supports Python,
WebSockets, and persistent inbound connections. Examples include Google Cloud
Run and a VM-based deployment.

Before deploying:

- Set `PORT` to the platform-assigned port if it differs from `8080`.
- Mount or securely provide the service-account credentials.
- Allow WebSocket traffic and serve the application over HTTPS for reliable
  browser microphone access.
- Replace the in-memory session service with a persistent implementation for
  multi-instance or production deployments.

## Troubleshooting

- **Microphone is unavailable:** Allow microphone permission and use
  `localhost` or HTTPS.
- **WebSocket connection fails:** Confirm the server is running and the
  deployment supports WebSocket upgrades.
- **Authentication errors:** Verify the service-account file exists and has
  BigQuery and Gemini permissions.
- **Table not found:** Confirm the table ID and that the credentials can access
  the project and dataset.

## Model Number in database
XPS-15-9530
UX3405-OLED
TP-X1C-G12
MBP-14-M4
SM-S938U
WH-1000XM5
27GP950-B
IPAD-PRO-M4
