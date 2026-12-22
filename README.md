# Nyamal AI

**A digital companion for Naath heritage, language, knowledge, and community.**

Nyamal brings conversational AI and cultural knowledge into one platform. It combines a web dashboard, Telegram assistance, a Nuer–English dictionary, heritage resources, and administration tools—with a clear distinction between features that are live and integrations that still require implementation.

[**Open the live Nyamal AI dashboard →**](https://nyamal-ai.tienkuoth12.workers.dev/dashboard)

![Status](https://img.shields.io/badge/status-in%20development-64748b?style=flat-square)
![Platform](https://img.shields.io/badge/platform-web%20%2B%20Telegram-2563eb?style=flat-square)
![Backend](https://img.shields.io/badge/backend-FastAPI-009688?style=flat-square)
![Database](https://img.shields.io/badge/database-SQLite%20%2B%20Cloudflare%20D1-7c3aed?style=flat-square)

---

## At a glance

| | |
|:--|:--|
| **Product** | Nyamal AI |
| **Purpose** | Naath heritage, language, research, and community assistance |
| **Live dashboard** | [nyamal-ai.tienkuoth12.workers.dev/dashboard](https://nyamal-ai.tienkuoth12.workers.dev/dashboard) |
| **Web application** | Python · FastAPI · SQLite |
| **Edge services** | Cloudflare Workers · D1 |
| **Messaging** | Telegram bot and webhook integration |
| **AI providers** | OpenAI · OpenRouter · Cloudflare Workers AI |

## What Nyamal brings together

### Conversations
Ask questions and get assistance through the web experience or Telegram. The application can use configured AI providers, with server-side provider selection and fallback behavior.

### Naath heritage
A growing knowledge space for cultural history, oral traditions, stories, and community knowledge. Contributions are not automatically treated as verified facts; submitted material can be reviewed before it is used as approved heritage context.

### Thok Naath dictionary
A searchable Nuer–English dictionary backed by stored language records. The import process deduplicates entries and can be run idempotently.

### Telegram community assistant
Nyamal supports Telegram bot interactions, group welcomes, selected commands, and scheduled group announcements through the deployed Worker workflow.

### Administration
The dashboard brings platform operations into one navigation experience:

- Overview and platform activity
- Chat, Heritage, and Thok Naath
- Telegram message history
- Scheduled announcements
- Admin Console and user management
- Integrations and account settings

---

## Product status

The dashboard is designed to show real platform records and to avoid presenting unfinished integrations as working features.

| Area | Current status |
|:--|:--|
| Web dashboard and navigation | Available in the deployed dashboard |
| AI chat | Available; depends on configured provider credentials and service availability |
| Heritage knowledge | Available; community submissions require review |
| Thok Naath dictionary | Available; dictionary data is stored in the application database |
| Telegram bot | Supported through the configured bot and Worker integration |
| Telegram history | Shows retained messages where group history is enabled |
| Scheduled Telegram announcements | Supported by the existing scheduled Worker job |
| Facebook, Instagram, WhatsApp Business, X, TikTok | Not implemented in this deployment |
| Social publishing, unified social inbox, and campaign analytics | Not available in this deployment |

> **Important:** A dashboard section or future integration should not be interpreted as a completed connection. Social platforms require their own developer applications, permissions, OAuth flows, secure token storage, and callback configuration.

## Architecture

```mermaid
flowchart TD
    U[Community members and administrators] --> WEB[Web dashboard]
    U --> TG[Telegram]
    WEB --> API[FastAPI application]
    TG --> WORKER[Cloudflare Worker / Telegram webhook]
    WORKER --> API
    API --> DB[(SQLite database)]
    WORKER --> D1[(Cloudflare D1)]
    API --> AI[Configured AI provider]
    AI --> OAI[OpenAI]
    AI --> OR[OpenRouter]
    AI --> CF[Cloudflare Workers AI]
    API --> KNOW[Heritage and dictionary records]
```

The local application and deployed Worker have distinct responsibilities. Configure each environment using its own secrets and deployment settings; do not assume a local `.env` file configures Cloudflare.

## Run locally

### Requirements

- Python 3.10 or newer (use the version supported by the project dependencies)
- pip
- A Telegram bot token if you want to run Telegram features
- Credentials for at least one supported AI provider if you want provider-backed responses

### 1. Get the source

```bash
git clone <YOUR_REPOSITORY_URL>
cd <YOUR_PROJECT_DIRECTORY>
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

Edit `.env` and set the values required by your environment. Keep secrets out of source control.

### 5. Prepare the database and start the server

```bash
python seed.py
uvicorn app:app --reload
```

Open **http://127.0.0.1:8000** in your browser.

---

## AI provider configuration

Provider selection is performed on the server. The public chat interface does not allow visitors to select private provider credentials or models.

| Setting | Purpose |
|:--|:--|
| `AI_PROVIDER` | Select `auto`, `openai`, or `openrouter` |
| `OPENAI_API_KEY` | OpenAI credential when using OpenAI |
| `OPENROUTER_API_KEY` | OpenRouter credential when using OpenRouter |
| Cloudflare Worker AI binding/secrets | Configure the Workers AI fallback in the Worker environment |

With `AI_PROVIDER=auto`, the application selects OpenAI when its key is configured; otherwise it can use OpenRouter when configured. The deployed Worker can use Cloudflare Workers AI as its fallback. Exact behavior depends on the configuration and code deployed in each environment.

## Telegram setup

The project supports a local polling process and a Cloudflare webhook workflow.

### Local polling

Configure the relevant values in the local environment:

- `TELEGRAM_BOT_TOKEN`
- `BOT_SERVICE_TOKEN`
- `NYAMAL_API_URL`

Run the bot process using the project's `bot.py` entry point:

```bash
python bot.py
```

The bot uses the `X-Bot-Service-Token` header when communicating with the application service.

### Cloudflare webhook

The deployed webhook accepts Telegram updates at:

```text
POST /telegram/webhook
```

Supported command flows include `/start`, `/help`, `/ask`, `/research`, `/translate`, `/fun`, `/goodnight`, `/goodnight_on`, `/goodnight_off`, `/nyamal_on`, and `/nyamal_off`. Group behavior depends on the bot being present and the relevant group settings; group replies can be triggered by `/ask` or a mention.

The Worker also supports group welcomes and scheduled announcements. Group history is retained only where memory/history has been enabled.

## Security and administrator setup

Treat deployment secrets as credentials, not application content.

- Never commit `.env`, API keys, bot tokens, or database credentials.
- If a Telegram token has been exposed, revoke it through BotFather and replace the deployed secret.
- Configure Cloudflare secrets through the secure deployment settings, not through chat or public dashboard fields.
- Set a strong `JWT_SECRET` before enabling administrator authentication.
- Configure `ADMIN_EMAILS` with the administrator email addresses allowed by the deployment.
- Use `INITIAL_ADMIN_SECRET` only for the initial administrator setup. It must be at least 32 characters; remove it after the initial account has been created.
- Only a superadministrator can manage roles. A new administrator email must already be allowed by `ADMIN_EMAILS`.
- Password storage uses PBKDF2-HMAC-SHA-256 with 600,000 iterations; the minimum password length is 12 characters.

Never paste secrets into an issue, README, screenshot, or support message.

## Database migrations

Apply migrations in their intended order. The project history includes migrations `0001` through `0011`; the dictionary migration is `0008`, and migrations `0010` and `0011` follow `0001`–`0009`.

For Cloudflare D1, use the migration workflow configured by the project and verify the target database before applying changes. Back up important data before production migrations.

## API reference

The application exposes the following routes. Availability and authorization depend on the environment and account role.

| Method | Route | Purpose |
|:--|:--|:--|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/auth/register` | Register an account |
| `POST` | `/api/auth/login` | Sign in |
| `POST` | `/api/chat` | Send a chat request |
| `GET` | `/api/nuer` | Retrieve dictionary entries |
| `POST` | `/api/nuer` | Create dictionary entries (admin) |
| `GET` | `/api/dashboard` | Dashboard data |
| `GET` | `/api/admin/integrations` | Integration status |
| `GET` / `POST` | `/api/admin/users` | List or create administrator users |
| `PUT` | `/api/admin/users/{id}` | Update a user |
| `GET` | `/api/admin/telegram/history` | Retrieve retained Telegram history |
| `GET` / `POST` | `/api/admin/announcements` | Read or schedule announcements |
| `GET` | `/api/research?q=...` | Search research sources |
| `POST` | `/api/nuer/contributions` | Submit a dictionary contribution |
| `GET` / `POST` / `DELETE` | `/api/admin/research/sources` | Manage local research sources |

## Research and knowledge quality

Research features can use sources such as Wikipedia and OpenAlex. Research results are references for further checking; they are not automatically verified heritage facts. Only reviewed and approved knowledge should be treated as approved context for heritage responses.

Naath Heritage material may draw on cultural knowledge, oral history, and folk traditions. Community submissions should remain clearly distinguished from reviewed records. A knowledge review should include a source URL and an evidence summary. The current review workflow does not accept binary file uploads as evidence.

The deployed heritage feed is not currently synchronized from `naath.site.je`: the available site responses have not provided a usable JSON feed or accessible article API. A Worker ingestion path can run on a six-hour schedule when a JSON Feed is configured; local automatic sync is not implemented.

## Current limitations

- Facebook Pages, Instagram, WhatsApp Business, X, and TikTok are not connected in the current deployment.
- Cross-platform publishing, a unified social inbox, campaign management, and social analytics are not active features.
- A local Telegram polling bot does not provide dashboard-managed group schedules, group memory, or proactive participation by itself.
- Telegram history cannot display messages that were not retained under the group's history setting.
- Research output needs source review; it should not be treated as automatically authoritative.

## Contributing

Contributions that improve reliability, accessibility, language quality, documentation, and cultural knowledge review are welcome.

Before submitting a change:

1. Explain the issue or improvement clearly.
2. Keep secrets and private community data out of commits.
3. Test the affected workflow locally.
4. Document any new environment variables, migrations, or deployment steps.
5. For heritage or dictionary content, include provenance and supporting evidence where possible.

## License

No license is specified in this README. Unless a license is added to the repository, reuse and redistribution permissions should not be assumed.

---

**Nyamal AI**  
*Preserving knowledge. Supporting language. Connecting community.*
