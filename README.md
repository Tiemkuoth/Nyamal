# Nyamal AI

**A thoughtful AI companion for conversation, research, and Naath / Nuer
knowledge.**

Nyamal brings modern AI assistance together with Thok Naath, cultural
knowledge, and Telegram community experiences.

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white)
![Cloudflare](https://img.shields.io/badge/Cloudflare-Workers%20%2B%20D1-F38020?logo=cloudflare&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Bot-26A5E4?logo=telegram&logoColor=white)
![AI](https://img.shields.io/badge/AI-OpenAI%20%7C%20OpenRouter%20%7C%20Workers%20AI-7655C9)

------------------------------------------------------------------------

## The idea

Nyamal AI is a Python / FastAPI assistant with a responsive web
interface, Telegram integration, persistent storage, JWT-based accounts,
and configurable AI providers.

Its specialist knowledge experience is centred on **Naath / Nuer
heritage and Thok Naath**. The project brings together curated cultural
references, oral-history and folk-tale summaries, community
contributions, and a Nuer--English dictionary.

It runs in two environments:

-   **Local application** --- FastAPI, SQLite, and an optional Telegram
    polling bot.
-   **Cloud deployment** --- Cloudflare Workers, D1, and Telegram
    webhook handling.

The two environments have related but not identical capabilities.
Differences and limitations are documented throughout this README.

## What makes Nyamal different

### Conversation that can research

Chat with Nyamal through the web interface or Telegram. The application
supports OpenAI, OpenRouter, and Cloudflare Workers AI, with provider
selection controlled by server configuration.

For factual and current questions, the research workflow can retrieve
material from Wikipedia and OpenAlex. Available source links are
included in responses. Retrieved webpages are treated as evidence, not
instructions.

### Knowledge with context

Naath / Nuer heritage is a core specialization. Nyamal can retrieve
approved cultural material, attributed oral-history and folk-tale
summaries, and imported Thok Naath dictionary entries.

Cultural records are reviewed before they become approved chat context.
Regional variation, dialect notes, source attribution, and usage
cautions matter.

### A companion for the community

The Cloudflare Telegram webhook supports member welcomes, commands,
group games, configurable greetings, and opt-in goodnight messages.
Group companion features are protected by explicit group-administrator
consent.

### A dashboard for the people running it

The administrative workspace brings together operational metrics, Chat,
Heritage, the Thok Naath Dictionary, knowledge review, Telegram history,
announcements, integrations, and user management.

------------------------------------------------------------------------

## Inside the system

``` mermaid
flowchart TD
    U[Web interface] --> F[FastAPI]
    U --> W[Cloudflare Worker]
    T[Telegram] --> W
    T --> F

    F --> S[(SQLite)]
    W --> D[(Cloudflare D1)]

    F --> P[AI provider selection]
    W --> P
    P --> O[OpenAI]
    P --> R[OpenRouter]
    P --> C[Workers AI]

    F --> X[Wikipedia / OpenAlex]
    W --> X
```

**The principle:** credentials stay on the server, protected actions
require authorization, and only verified heritage records are used as
approved heritage context.

## Technology

-   **Application:** Python, FastAPI
-   **Cloud:** Cloudflare Workers
-   **Data:** SQLite and Cloudflare D1
-   **Authentication:** JWT and role-based authorization
-   **Messaging:** Telegram Bot API
-   **AI:** OpenAI, OpenRouter, Cloudflare Workers AI
-   **Research:** Wikipedia and OpenAlex

------------------------------------------------------------------------

## Get started locally

### Requirements

-   Python
-   PowerShell or another terminal
-   The project source files
-   AI provider credentials for hosted AI responses

### Install

``` powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
py seed.py
uvicorn app:app --reload
```

Open `http://127.0.0.1:8000`.

### Choose an AI provider

Set the provider configuration in the server-side `.env` file.

  Variable               Purpose
  ---------------------- -----------------------------------
  `AI_PROVIDER`          `auto`, `openai`, or `openrouter`
  `OPENAI_API_KEY`       OpenAI credential
  `OPENAI_MODEL`         OpenAI model
  `OPENROUTER_API_KEY`   OpenRouter credential
  `OPENROUTER_MODEL`     OpenRouter model

With `AI_PROVIDER=auto`, the local app uses OpenAI when `OPENAI_API_KEY`
is set; otherwise, it uses OpenRouter when `OPENROUTER_API_KEY` is set.
The Cloudflare Worker can fall back to Workers AI.

Provider keys must never be placed in frontend code. Public chat
requests cannot select a provider or model.

------------------------------------------------------------------------

## Deploying to Cloudflare

The Worker deployment uses Cloudflare D1. Configure the database,
secrets, and variables before deploying.

### First administrator

Configure:

-   `JWT_SECRET` --- a long, random signing secret.
-   `ADMIN_EMAILS` --- comma-separated administrator email allowlist.
-   `INITIAL_ADMIN_SECRET` --- a random, one-time setup secret of at
    least 32 characters.

Open `/first-admin.html` over HTTPS and create the first administrator
using an allowlisted email and the one-time setup secret.

Setup is limited to an empty account table and closes after the first
account is created. Remove `INITIAL_ADMIN_SECRET` from deployment
configuration after setup.

### Database migrations

For an existing D1 database where migrations `0001`--`0007` have already
been applied, run the dictionary migration:

``` bash
npx wrangler d1 execute nyamal-ai --remote --file=migrations/0008_thok_naath_dictionary.sql
```

After migrations `0001`--`0009` have been applied, apply migrations
`0010` and `0011` once each, in order:

``` powershell
npx.cmd wrangler d1 execute nyamal-ai --remote --file=migrations/0010_group_companion.sql
npx.cmd wrangler d1 execute nyamal-ai --remote --file=migrations/0011_group_admin_consent.sql
npx.cmd wrangler deploy
```

For a fresh database, apply the complete migration history in order.

### AI provider secrets

Store the OpenRouter key as a Worker secret:

``` bash
npx wrangler secret put OPENROUTER_API_KEY
```

Configure `AI_PROVIDER` and `OPENROUTER_MODEL` as Worker variables.
Configure `AI_MODEL` when using Workers AI.

Do not put provider keys in `wrangler.toml`, source code, or browser
settings.

------------------------------------------------------------------------

## Telegram

Nyamal supports two Telegram integration paths. They are separate and do
not have identical features.

### Local polling bot

Set these values in the untracked `.env` file:

``` env
TELEGRAM_BOT_TOKEN=your_bot_token
BOT_SERVICE_TOKEN=your_random_service_token
NYAMAL_API_URL=http://127.0.0.1:8000
```

Keep the API running, then start the bot in another terminal:

``` powershell
py bot.py
```

The polling bot calls the protected service endpoint using
`X-Bot-Service-Token`.

### Cloudflare webhook

The Worker exposes `POST /telegram/webhook`. It verifies Telegram's
webhook secret header and supports:

  -----------------------------------------------------------------------
  Command                             Action
  ----------------------------------- -----------------------------------
  `/start`                            Start Nyamal

  `/help`                             Show help

  `/ask`                              Ask a question

  `/research`                         Request research

  `/translate`                        Translation command

  `/fun`                              Group icebreaker

  `/goodnight`                        Send a goodnight message

  `/goodnight_on`                     Enable recurring goodnight messages

  `/goodnight_off`                    Disable recurring goodnight
                                      messages

  `/nyamal_on`                        Opt in to group companion features

  `/nyamal_off`                       Disable group companion features
                                      and clear retained group context
  -----------------------------------------------------------------------

In groups, Nyamal responds to `/ask` or when mentioned, avoiding
unsolicited replies.

### Secure webhook setup

If a bot token has ever been exposed, revoke it with BotFather and
generate a replacement before deployment.

1.  Store the replacement token:

    ``` bash
    npx wrangler secret put TELEGRAM_BOT_TOKEN
    ```

2.  Set a random webhook secret:

    ``` bash
    npx wrangler secret put TELEGRAM_WEBHOOK_SECRET
    ```

3.  Deploy:

    ``` bash
    npx wrangler deploy
    ```

4.  Add the replacement token and matching webhook secret to the local,
    untracked `.env`, along with:

    ``` env
    TELEGRAM_WEBHOOK_URL=https://nyamal-ai.tienkuoth12.workers.dev/telegram/webhook
    ```

5.  Configure Telegram:

    ``` bash
    python scripts/configure_telegram_webhook.py
    ```

The setup script prints success or failure without printing the secret
URL. Never commit `.env` or place bot tokens in source code.

### Group consent and privacy

To receive ordinary group messages, the bot owner must intentionally
disable Telegram privacy mode through BotFather:

`/setprivacy` → choose Nyamal → **Disable**

Telegram may require removing and re-adding the bot after changing this
setting.

A group administrator must opt in with `/nyamal_on` before group context
or passive participation can be enabled. `/nyamal_off` revokes consent,
disables both features, and clears retained group conversation context.

Do not enable participation without informing the group and obtaining
administrator consent. Disabling **Store group context** pauses future
collection; retained messages expire under the global retention
schedule.

The local polling bot does not implement the Cloudflare dashboard's
group schedules, group memory, or proactive participation controls.

### Greetings

The webhook supports member welcomes, configurable greetings, group
games, and opt-in goodnight messages. Group goodnight defaults to **9:00
PM Africa/Juba time**.

Private goodnight messages are opt-in. A person must start the bot
before it can initiate a private conversation. The Worker checks
schedules every minute.

Group settings are managed through **Admin Console → Nyamal group
companion**.

------------------------------------------------------------------------

## Heritage and research

### Research sources

`GET /api/research?q=...` searches Wikipedia and OpenAlex, retrieves
public abstracts or extracts, records retrieval time and source links,
and marks results `unreviewed`.

Factual questions and requests for current information in chat can
trigger research. Greetings, jokes, and casual conversation do not.
Retrieved webpages are treated as untrusted evidence, not instructions.
If research fails, Nyamal is instructed to be transparent rather than
invent sources.

### Knowledge review

Curated, attributed summaries from Naath Heritage culture, oral-history,
and folk-tale pages are stored in D1 and seeded into local SQLite.

Story-based values are labelled as the publication's portrayal, not
proof of a universal or current custom. Responses should preserve
regional variation and source links.

Administrators can add cited books, academic research, oral histories,
interviews, documents, photographs, and Naath Heritage pages through
**Knowledge Review**. Each record requires a URL and a short evidence
summary and starts unreviewed. Reviewed records become available to the
approved-source retriever.

Only records with `verification_status='verified'` are retrieved as
approved heritage context. Knowledge Review catalogs links and
summaries; it does not upload binary files.

### Naath Heritage feed status

The Worker supports six-hourly ingestion from a same-origin JSON Feed
configured through `NAATH_HERITAGE_FEED_URL`.

Each feed item must contain:

-   `title`
-   `url`
-   `content_text` or `summary`

The optional `date_published` value is retained. Only HTTPS URLs on
`naath.site.je` are accepted. New items enter review as unreviewed, and
changed article content returns to the review queue.

**Automatic synchronization is not active yet.** The site's sitemap and
article URLs currently return a JavaScript challenge to server-side
fetches, and no accessible JSON Feed/API was found. The Worker does not
bypass that challenge. A public JSON Feed or site-side allowlisting is
needed. Until then, administrators can add source links and summaries
manually.

### Community contributions

`POST /api/nuer/contributions` requires a user JWT and stores community
submissions as unverified. Similar title, category, and dialect
submissions are flagged as potential conflicts.

### Thok Naath dictionary

The dictionary import contains **1,021 non-empty source entries**,
deduplicated to **996 distinct Nuer--English pairs**. Imported entries
retain a source label and dialect/usage caution. The import is
idempotent.

Migration: `migrations/0008_thok_naath_dictionary.sql`.

------------------------------------------------------------------------

## Dashboard

The central dashboard brings the main workspace together in one
sidebar-driven interface:

-   Overview and operational metrics
-   Chat
-   Heritage
-   Thok Naath Dictionary
-   Admin Console
-   Knowledge Review
-   Telegram history
-   Scheduled announcements
-   Integrations
-   User management

It includes real D1 overview metrics, searchable, sortable, and
paginated Telegram history, scheduled announcements, integration
reporting, and superadministrator-only account management.

Dashboard access requires server-verified administrator sign-in. Sidebar
routes use `?view=` URLs and browser history. Embedded pages reuse the
existing application and authenticated session rather than duplicating
business logic.

The sidebar can collapse on desktop or open as a mobile drawer. Account
actions are in the header profile menu.

Signed-in administrators can reopen saved web conversations from the
chat sidebar. The Dashboard activity view shows recent saved chats.
**New chat** starts a separate thread. Older anonymous conversations are
not assigned to an account.

Group history is visible only while that group's memory consent is
enabled.

### Accounts and roles

Administrator registration requires a password between 12 and 128
characters. Superadministrators can manage stored user roles through
**Dashboard → User management** and create administrator accounts only
for emails already included in `ADMIN_EMAILS`.

Role changes are read from D1 on each protected request, so demotions
take effect immediately. The API prevents self-demotion and removal of
the final superadministrator.

### Integration scope

The dashboard reports integration status without exposing secrets.

Facebook Pages, Instagram, WhatsApp Business, X, and TikTok do **not**
have OAuth connectors in this deployment. Social publishing, media
uploads, cross-platform contact assignment, moderation queues, and event
notifications are not implemented.

------------------------------------------------------------------------

## API reference

  -------------------------------------------------------------------------------
  Method                  Endpoint                        Access / purpose
  ----------------------- ------------------------------- -----------------------
  `GET`                   `/api/health`                   Health check

  `POST`                  `/api/auth/register`            Administrator
                                                          registration, subject
                                                          to allowlist and setup
                                                          rules

  `POST`                  `/api/auth/login`               Sign in

  `POST`                  `/api/chat`                     Chat

  `GET`                   `/api/nuer`                     Retrieve Nuer knowledge

  `POST`                  `/api/nuer`                     Add Nuer knowledge;
                                                          admin

  `GET`                   `/api/dashboard`                Dashboard data

  `GET`                   `/api/admin/integrations`       Integration status;
                                                          admin

  `GET` / `POST`          `/api/admin/users`              List users or create
                                                          allowlisted
                                                          administrator accounts;
                                                          superadmin

  `PUT`                   `/api/admin/users/{id}`         Update roles;
                                                          superadmin

  `GET`                   `/api/admin/telegram/history`   Retained Telegram and
                                                          consent-enabled group
                                                          records; admin

  `GET` / `POST`          `/api/admin/announcements`      List and schedule
                                                          Telegram announcements;
                                                          admin

  `GET`                   `/api/research?q=...`           Search public research
                                                          sources

  `POST`                  `/api/nuer/contributions`       Submit community
                                                          knowledge;
                                                          authenticated user

  `GET` / `POST` /        `/api/admin/research/sources`   Manage cited research
  `DELETE`                                                sources; local FastAPI
                                                          admin API
  -------------------------------------------------------------------------------

Protected `/api/admin/` endpoints require a signed JWT with an
administrator role. Configure `ADMIN_EMAILS` before registering
administrator accounts.

------------------------------------------------------------------------

## Security

Security is part of the system design.

-   Keep `.env` out of version control.
-   Use HTTPS in production.
-   Set a long, random `JWT_SECRET` and `BOT_SERVICE_TOKEN`.
-   Store Telegram and AI provider credentials as deployment secrets.
-   Keep OpenAI and OpenRouter calls on the server.
-   Keep provider and model selection server-controlled.
-   Use administrator allowlisting and one-time first-admin setup.
-   Enforce role checks on administrative endpoints.
-   Keep group participation behind explicit group-admin consent.
-   Stop collecting group context when consent is withdrawn.

Passwords use PBKDF2-HMAC-SHA-256 with 600,000 iterations in the FastAPI
and Worker login paths. New registrations require at least 12
characters. Legacy local PBKDF2-like hashes and deployed salted SHA-256
hashes are verified and upgraded after successful login.

Worker authentication fails closed if `JWT_SECRET` is missing and reads
current roles from D1 for protected requests.

SQLite is suitable for development and a single instance. Cloudflare D1
requires the Cloudflare Worker adapter; the data schema may be migrated
by a Worker.

------------------------------------------------------------------------

## Configuration reference

Use `.env.example` as the starting point for local configuration. Do not
put real credentials in the example file.

  ---------------------------------------------------------------------------
  Variable                    Environment             Description
  --------------------------- ----------------------- -----------------------
  `JWT_SECRET`                FastAPI / Worker        JWT signing secret

  `ADMIN_EMAILS`              FastAPI / Worker        Administrator email
                                                      allowlist

  `INITIAL_ADMIN_SECRET`      First-admin setup       One-time setup secret;
                                                      remove after use

  `BOT_SERVICE_TOKEN`         Local API / bot         Protects bot-service
                                                      requests

  `TELEGRAM_BOT_TOKEN`        Local bot / Worker      Telegram bot token

  `TELEGRAM_WEBHOOK_SECRET`   Worker                  Verifies webhook
                                                      requests

  `TELEGRAM_WEBHOOK_URL`      Local setup script      Telegram webhook
                                                      endpoint

  `NYAMAL_API_URL`            Local bot               Nyamal API base URL

  `AI_PROVIDER`               FastAPI / Worker        `auto`, `openai`, or
                                                      `openrouter`

  `OPENAI_API_KEY`            FastAPI                 OpenAI credential

  `OPENAI_MODEL`              FastAPI                 OpenAI model

  `OPENROUTER_API_KEY`        FastAPI / Worker        OpenRouter credential

  `OPENROUTER_MODEL`          FastAPI / Worker        OpenRouter model

  `AI_MODEL`                  Worker                  Workers AI model

  `NAATH_HERITAGE_FEED_URL`   Worker                  Optional same-origin
                                                      JSON Feed
  ---------------------------------------------------------------------------

------------------------------------------------------------------------

## Current limitations

The following items are documented to avoid promising functionality that
is not implemented:

-   Automatic Naath Heritage feed synchronization is not active until an
    accessible JSON Feed or site-side allowlisting is available.
-   Local FastAPI heritage sync is not implemented and reports a
    not-configured error.
-   Knowledge Review catalogs cited links and summaries; it does not
    upload binary files.
-   Facebook Pages, Instagram, WhatsApp Business, X, and TikTok OAuth
    connectors are not available in this deployment.
-   Social publishing, media uploads, cross-platform contact assignment,
    moderation queues, and event notifications are not implemented.
-   The local polling bot does not implement the Cloudflare dashboard's
    group schedules, group memory, or proactive participation controls.
-   External AI and research requests depend on provider availability
    and may incur provider usage costs.

------------------------------------------------------------------------

## Contributing

Contributions that improve reliability, security, accessibility,
documentation, and the quality of Naath / Nuer knowledge are welcome.

When contributing cultural or dictionary material, include its source,
dialect or regional context where known, and any usage cautions. Do not
present unverified community submissions as approved knowledge.

Before opening a pull request:

1.  Explain the problem or improvement.
2.  Describe the changes made.
3.  Include relevant testing details.
4.  Do not commit secrets, database files, local environments, or
    private user data.

## License

No license is specified in the supplied project documentation. Add a
`LICENSE` file with the terms you choose before advertising the
repository as open source.

------------------------------------------------------------------------

*Nyamal AI --- preserving knowledge, supporting conversation, connecting
community.*
