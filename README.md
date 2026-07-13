# MCP Chat

MCP Chat is a command-line interface application that enables interactive chat capabilities with AI models through the Anthropic API. The application supports document retrieval, command-based prompts, and extensible tool integrations via the MCP (Model Control Protocol) architecture.

## Prerequisites

- Python 3.9+
- Anthropic API Key

## Setup

### Step 1: Configure the environment variables

1. Create or edit the `.env` file in the project root and verify that the following variables are set correctly:

```
ANTHROPIC_API_KEY=""  # Enter your Anthropic API secret key
```

### Step 2: Install dependencies

#### Option 1: Setup with uv (Recommended)

[uv](https://github.com/astral-sh/uv) is a fast Python package installer and resolver.

1. Install uv, if not already installed:

```bash
pip install uv
```

2. Create and activate a virtual environment:

```bash
uv venv
source .venv/bin/activate  # On Windows Git Bash: source .venv/Scripts/activate
# On Windows PowerShell: .\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```bash
uv pip install -e .
```

4. Run the project

```bash
uv run main.py
```

> If you want to use `mcp dev mcp_server.py`, install Node.js and npm first because the MCP CLI uses `npx` internally.

#### Option 2: Setup without uv

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows Git Bash: source .venv/Scripts/activate
# On Windows PowerShell: .\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```bash
pip install anthropic python-dotenv prompt-toolkit "mcp[cli]==1.8.0"
```

3. Run the project

```bash
python main.py
```

## Usage

### Basic Interaction

Simply type your message and press Enter to chat with the model.

### Document Retrieval

Use the @ symbol followed by a document ID to include document content in your query:

```
> Tell me about @deposition.md
```

### Commands

Use the / prefix to execute commands defined in the MCP server:

```
> /summarize deposition.md
```

Commands will auto-complete when you press Tab.

### Session and token controls

The CLI now supports local session controls:

- `/clear` or `clear` — clears the current conversation history but preserves cumulative token counts.
- `/reset`, `reset`, `/clear --full`, `/reset --full` — clears both conversation history and all token history.

After each response, the CLI prints a token usage summary showing:

- current query input tokens
- current query output tokens
- cumulative input tokens
- cumulative output tokens

## Development

### Adding New Documents

Edit the `mcp_server.py` file to add new documents to the `docs` dictionary.

### Implementing MCP Features

To fully implement the MCP features:

1. Complete the TODOs in `mcp_server.py`
2. Implement the missing functionality in `mcp_client.py`

### Linting and Typing Check

There are no lint or type checks implemented.

## MCP Inspector (Windows)

Recent versions of the MCP CLI add proxy authentication, and on Windows the default `uv run --with mcp` invocation causes a file-lock conflict because `mcp.exe` is already held by the `mcp dev` process. Use the following workaround to connect the inspector:

1. Start the inspector as usual:

```bash
mcp dev mcp_server.py
```

2. Open the full URL printed in the terminal (including the `MCP_PROXY_AUTH_TOKEN` query parameter) in your browser.

3. In the inspector UI, change the connection settings before clicking Connect:
   - **Command:** `C:\path\to\your\project\.venv\Scripts\python.exe` (full path to your venv's Python)
   - **Arguments:** `mcp_server.py`

4. Click **Connect**. The inspector should complete the handshake and show the Tools, Resources, and Prompts tabs.

> The root cause is that the inspector defaults to `uv run --with mcp mcp run mcp_server.py`, which tells uv to install/update `mcp` on every connection attempt. Since `mcp.exe` is already running, Windows blocks the file write. Pointing directly to the venv Python bypasses uv entirely.