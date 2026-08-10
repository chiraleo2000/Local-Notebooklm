# User Guide

Welcome to **Local NotebookLM** — a private, self-hosted research notebook.

## What you can do
- Create up to **5 workspaces**
- Upload up to **10 files per workspace** (max **100 MB** each)
- Ask questions; answers cite your sources
- Track ingest jobs (parsing / embedding)
- Generate a podcast-style overview (when Speaches + LLM are available)
- Add a public web URL as a source (optional)

No OpenAI / Anthropic / Gemini API keys are required for the default local stack.

## First-time setup (operator)
Follow [SETUP.md](./SETUP.md) and [PORTS.md](./PORTS.md). Then open:

**http://localhost:3100**

## Create an account
1. Click **Register**
2. Enter email, username, and a strong password  
   - At least 8 characters, one uppercase letter, one digit  
   - Username: letters, numbers, `_ - .` only
3. You are signed in and sent to **MFA setup**

## Enable MFA (required)
1. Scan the QR code with an authenticator app (Google Authenticator, Authy, etc.)
2. Enter the 6-digit code
3. Continue to the app

Without MFA you cannot create workspaces.

## Workspaces
- Use **+** in the sidebar to create a workspace (max 5)
- Switch workspaces from the left list
- Quota shows `files n/10`

## Upload sources
1. Select a workspace
2. Click **Upload** and choose a file (PDF/TXT/MD recommended)
3. Open **Jobs** to watch status: queued → parsing → embedding → ready
4. When ready, the file appears under Sources

### Limits
| Limit | Value |
|-------|-------|
| Workspaces | 5 / user |
| Files / workspace | 10 |
| File size | 100 MB |

## Add a web URL
1. Click **Add URL**
2. Paste a public `http(s)` link  
   Private/localhost URLs are blocked for safety
3. Wait for the crawl + embed job

## Chat with your sources
1. Create a chat with **+** under Chats
2. Type a question and **Send**
3. Watch streaming tokens
4. Use citation chips `[n]` to see which source chunks were used

Tips:
- Ask about content that exists in uploaded files
- Wait until sources show **ready** before expecting good answers
- Only one heavy GPU chat runs at a time on 8 GB setups — a second chat may wait briefly

## Podcast
1. Ensure at least one source is ready
2. Click **Podcast**
3. Watch the job in the Jobs drawer  
   Output is stored as an artifact (audio or script fallback)

## Theme & logout
- Toggle **Light/Dark** in the sidebar
- **Logout** clears your session cookie

## Troubleshooting
| Symptom | What to try |
|---------|-------------|
| Cannot create workspace | Complete MFA |
| Upload rejected | Check 10-file / 100 MB limits |
| Chat empty/weak | Wait for embedding `ready`; upload clearer text sources |
| App unreachable | Confirm Docker: UI `:3100`, API `:3101` |
| Slow answers | Normal on CPU-only LLM; GPU llama.cpp is faster |

## Privacy
Your documents stay on your machine (Docker volumes). See [NOTICE](../NOTICE) for attribution and third-party licenses.
