# User Guide

Welcome to **Local NotebookLM** — a private, self-hosted research notebook.

Open the app at **http://localhost:3100** after [installation](./SETUP.md).

## What you can do

- Create up to **5 workspaces**
- Upload up to **10 files per workspace** (max **100 MB** each)
- Ask questions; answers cite your sources
- Track ingest jobs (parsing / embedding)
- Generate a podcast-style overview (when Speaches + LLM are available)
- Add a public web URL as a source (optional)

No OpenAI / Anthropic / Gemini API keys are required for the default local stack.

---

## Visual walkthrough

### 1. Sign in

![Login screen](./images/01-login.png)

- Enter **email or username** and **password**
- Click **Sign in**
- New users: click **Register**

### 2. Create an account

![Register screen](./images/02-register.png)

1. Enter email, username, and password  
   - Password: **8+** characters, **1 uppercase**, **1 digit**  
   - Username: letters, numbers, `_ - .` only
2. Click **Register**
3. You are signed in and sent to MFA setup

### 3. Enable MFA (required)

![MFA enrollment](./images/03-mfa.png)

1. Scan the QR code with an authenticator app (Google Authenticator, Authy, Microsoft Authenticator, etc.)
2. Enter the **6-digit** code
3. Click **Verify & continue**

Without MFA you **cannot** create workspaces.

### 4. App shell (first open)

![Empty app shell](./images/04-app-empty.png)

Left sidebar:

| Control | Purpose |
|---------|---------|
| Workspaces **+** | Create a workspace (max 5) |
| Chats **+** | Start a chat in the active workspace |
| Jobs | Background ingest / podcast status |
| Light / Dark | Theme toggle |
| Logout | End session |

Main area stays empty until you create a workspace and chat.

### 5. Workspace + chat ready

![Workspace with chat](./images/05-app-workspace.png)

Typical flow:

1. Click Workspaces **+** → name it (e.g. `Research Notes`)
2. Click Chats **+** → opens **New chat**
3. Use **Upload** / **Add URL** / **Podcast** in the header
4. Ask questions in **Ask about your sources…** → **Send**

Quota shown as `files n/10` and `max 100 MB each`.

### 6. Jobs drawer

![Jobs drawer](./images/06-jobs-drawer.png)

Open **Jobs** to watch:

- Ingest: queued → parsing → embedding → ready / failed
- Podcast / web crawl jobs
- Source list and sizes

---

## Upload sources

1. Select a workspace
2. Click **Upload** (PDF / TXT / MD recommended)
3. Watch **Jobs** until status is **ready**
4. Then ask questions in chat

### Limits

| Limit | Value |
|-------|-------|
| Workspaces | 5 / user |
| Files / workspace | 10 |
| File size | 100 MB |

## Add a web URL

1. Click **Add URL**
2. Paste a public `http(s)` link (localhost / private IPs are blocked)
3. Wait for the crawl + embed job

## Chat with your sources

1. Create or select a chat
2. Type a question → **Send**
3. Watch streaming tokens
4. Use citation chips `[n]` to see which chunks were used

Tips:

- Wait until sources show **ready**
- Ask about content that exists in your uploads
- On 8 GB GPU setups, only one heavy chat runs at a time

## Podcast

1. Ensure at least one source is ready
2. Click **Podcast**
3. Watch the job in **Jobs** (needs Speaches + LLM when fully enabled)

## Troubleshooting

| Symptom | What to try |
|---------|-------------|
| Cannot create workspace | Finish MFA |
| Upload rejected | Check 10-file / 100 MB limits |
| Weak / empty answers | Wait for `ready`; upload clearer text |
| UI unreachable | Docker UI `:3100`, API `:3101` |
| Slow answers | Normal on CPU LLM; GPU is faster |

## Privacy

Documents stay on your machine (Docker volumes). See [NOTICE](../NOTICE) for attribution.
