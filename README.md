# Agent in a Box  
**Prototype – 1st & 2nd Line Support Orchestrator**

A standalone, cross-platform adaptive discovery agent for 1st and 2nd line technical support (Chora Systems style).

Built with strong safety principles:
- Environment discovery + structured Manifest
- Sandbox safety mindset
- Human-in-the-Middle (HITM) gates
- Infrastructure-as-Code awareness
- Policy engine evaluation before mutations

---

## Features (Prototype v0.1)

- Cross-platform (Windows / macOS / Linux)
- Simple CLI interface
- Full adaptive system prompt with discovery, sandbox, HITM and IaC/policy rules
- Environment Manifest generation on startup
- Simulated safety gates (EXECUTE + HITM confirmation)
- Ready for real tool integration later (ITSM, Terraform, Checkov, OPA, etc.)

---

## Quick Start

### 1. Clone / Download

```bash
cd agent-in-a-box
```

### 2. Create virtual environment (recommended)

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API key

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=sk-...
# or
ANTHROPIC_API_KEY=sk-ant-...
```

You can also export the key in your shell.

### 5. Run the agent

From the `agent-in-a-box` folder (venv activated):

```bash
python run.py
```

`run.py` adds `src/` to the path automatically. Alternatives:

```bash
pip install -e .
python -m agent_in_a_box
```

No API key is required for **demo mode** (Discovery + Manifest + placeholder chat replies).

---

## How it works (Prototype)

1. On start the agent runs a **Discovery Phase**:
   - Detects OS, Python version, and tools on PATH (terraform, opa, checkov, kubectl, git, etc.)
   - Loads optional configuration from `agent_config.yaml` (if present)
   - Builds a realistic **Environment Manifest**
2. You acknowledge the Manifest (`ACK`).
3. You then chat with the agent as a 1st/2nd line support orchestrator.
4. Any high-risk or IaC/policy-related action will trigger the safety gates:
   - Sandbox check → reply `EXECUTE`
   - HITM check → reply `OK`

### Optional Configuration (schema-validated)

Copy the example and customise:

```bash
cp agent_config.example.yaml agent_config.yaml
```

The file is **validated against a Pydantic schema** on load:
- Unknown top-level keys are rejected
- Wrong types (e.g. string instead of list) produce clear error messages
- On validation failure the agent still starts, using safe defaults, and records the error in the Manifest

You can declare:
- Environment name (lab / production / customer-x)
- ITSM system name and capabilities
- Extra knowledge sources
- Known IaC tools or policy engines (even if not on PATH)

Environment variables also work (applied after file load):
```bash
export AGENT_ITSM_NAME="ServiceNow"
export AGENT_ENV_NAME="lab"
```

---

## Project Structure

```
agent-in-a-box/
├── README.md
├── requirements.txt
├── .env.example
├── agent_config.example.yaml
├── src/
│   └── agent_in_a_box/
│       ├── __init__.py
│       ├── main.py
│       ├── prompt.py
│       ├── agent.py
│       ├── discovery.py
│       └── config_schema.py      # Pydantic schema for agent_config.yaml
```

---

## Roadmap (future versions)

- Real tool calling (ITSM, Terraform plan, Checkov, OPA, etc.)
- Persistent session / case memory
- Multi-provider LLM support via LiteLLM
- Web UI option
- Docker image
- Proper packaging (`pip install agent-in-a-box`)

---

## License

Prototype – for internal evaluation and further development.
```