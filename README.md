# Nyamal AI

Nyamal AI is a Python/FastAPI AI assistant with a responsive web interface, Telegram integration, SQLite local persistence, JWT accounts, Nuer heritage/dictionary records, and OpenAI, OpenRouter, and Cloudflare Workers AI support.

## Run locally

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
py seed.py
uvicorn app:app --reload
```

Open `http://127.0.0.1:8000`. Configure an AI provider in the server's private `.env`; keys are never placed in frontend code. `AI_PROVIDER=auto` uses OpenAI when `OPENAI_API_KEY` is set, otherwise OpenRouter when `OPENROUTER_API_KEY` is set. The Cloudflare Worker then falls back to Workers AI. Set `AI_PROVIDER=openai` or `AI_PROVIDER=openrouter` to select one explicitly. Use `OPENAI_MODEL`, `OPENROUTER_MODEL`, or the Worker variable `AI_MODEL` to change the selected model. The same Nyamal system instructions are sent with every request, independently of conversation history and provider/model selection.

For an existing Cloudflare D1 database with migrations 0001–0007 already applied, apply the dictionary migration with `npx wrangler d1 execute nyamal-ai --remote --file=migrations/0008_thok_naath_dictionary.sql`. Add `OPENROUTER_API_KEY` as a Worker secret (`npx wrangler secret put OPENROUTER_API_KEY`) and configure `AI_PROVIDER` and `OPENROUTER_MODEL` as Worker variables in the Cloudflare dashboard. Never put provider keys in `wrangler.toml`, source code, or browser settings. Model/provider selection is server-controlled; the public chat request cannot select a provider or model.

## Telegram polling

Set `TELEGRAM_BOT_TOKEN`, `BOT_SERVICE_TOKEN`, and `NYAMAL_API_URL`, then run:

```powershell
py bot.py
```

Keep both the API and bot running. The bot calls the protected service endpoint using `X-Bot-Service-Token`.

## Telegram webhook on Cloudflare

The Cloudflare Worker exposes `POST /telegram/webhook`, verifies Telegram's webhook secret header, welcomes new group members, supports `/start`, `/help`, `/ask`, `/research`, and `/translate`, replies in private chats, and rate-limits group users. In groups it responds to `/ask` or a message mentioning Nyamal to avoid unsolicited replies.

The token pasted in chat must be revoked with BotFather before use. Do not put a bot token in source code or a chat message. After generating a replacement token:

1. From the project root, run `npx wrangler secret put TELEGRAM_BOT_TOKEN` and paste the new token at Wrangler's hidden prompt.
2. Set a random webhook secret with `npx wrangler secret put TELEGRAM_WEBHOOK_SECRET`.
3. Run `npx wrangler deploy`.
4. Put the new token and the same webhook secret into your local, untracked `.env`, along with `TELEGRAM_WEBHOOK_URL=https://nyamal-ai.tienkuoth12.workers.dev/telegram/webhook`.
5. Run `python scripts/configure_telegram_webhook.py`. It prints only success/failure, not the secret URL.

Never commit `.env`. The bot token is stored as a Cloudflare Worker secret, not in application code.
The web app is private: API access and account creation are restricted to administrator email addresses in `ADMIN_EMAILS`. Configure the Cloudflare secrets before first-account setup: `JWT_SECRET`, comma-separated `ADMIN_EMAILS`, and a random `INITIAL_ADMIN_SECRET` of at least 32 characters. For local FastAPI, set the same values in `.env`. The first-admin form requires both the allowlisted email and the one-time setup secret; allowlisting alone does not authorize registration. After creating the first account, remove `INITIAL_ADMIN_SECRET` from the deployment configuration. Setup is also atomically limited to an empty account table. The static login page and its assets remain publicly reachable, but private API data and actions require an approved administrator account. Web chat remains available through the existing public web-chat route; administrative and account data remain protected. Telegram webhook and bot-service access remain available for the configured integration.

For a fresh Cloudflare D1 database, initialize the first administrator at `/first-admin.html` using an email already in `ADMIN_EMAILS` and the configured one-time setup secret. Choose the password directly in that HTTPS page; the setup closes after the first account is created. The regular Settings page remains sign-in-only.

Administrator registration requires a 12–128 character password. Superadministrators can manage stored user roles from **Dashboard → User management** and create administrator accounts only for emails already included in `ADMIN_EMAILS`. Role changes are read from D1 on each protected request, so demotions take effect immediately; the API prevents self-demotion and removal of the final superadministrator.

## Web research and knowledge

- `GET /api/research?q=...` searches Wikipedia and OpenAlex, fetches public page abstracts/extracts, records retrieval time and source links, and marks results `unreviewed`.
- In chat, factual questions and requests for up-to-date information are automatically researched through the existing free Wikipedia and OpenAlex endpoints; greetings, jokes, and casual conversation do not trigger web searches. Retrieved webpages are treated as untrusted evidence, not instructions, and source links are included when results are available. If research fails, Nyamal continues from available knowledge and is told to be transparent rather than invent sources. Signed-in administrators can browse and reopen their saved web conversations from the chat sidebar; the Dashboard activity view shows recent saved chats. **New chat** starts a separate thread. Older anonymous conversations are not assigned to an account.
- Naath/Nuer heritage is a core specialization. Curated, attributed summaries from Naath Heritage's culture, oral-history, and folk-tale pages are stored in D1 and seeded into the local SQLite database, then retrieved for relevant questions. Story-based values are explicitly labeled as the publication's portrayal, not proof of universal or current custom; claims preserve regional variation and source links.
- Admins can add cited books, academic research, oral histories, interviews, documents, photographs, and Naath Heritage pages from **Knowledge Review**. Each record requires a URL and a short evidence summary and starts unreviewed; reviewed records become available to the approved-source retriever. This catalogs links and summaries, not binary file uploads.
- The local FastAPI app supports listing, adding, reviewing, and deleting cited research sources through `/api/admin/research/sources`. Local feed status is available at `/api/admin/heritage/sync`, but local automatic feed synchronization is not implemented; the sync action responds with an explicit not-configured error.
- The Worker supports six-hourly ingestion from a same-origin JSON Feed configured with the `NAATH_HERITAGE_FEED_URL` Worker variable. The feed must contain an `items` array with `title`, `url`, and `content_text` or `summary`; optional `date_published` is retained. Only HTTPS URLs on `naath.site.je` are accepted. New items enter review as unreviewed, and changed article content is returned to the review queue.
- Automatic synchronization is **not active yet**: although `robots.txt` lists a sitemap, the site's sitemap and article URLs currently return a JavaScript challenge to server-side fetches, and no accessible JSON Feed/API was found. The Worker does not bypass that challenge. A public JSON Feed or site-side allowlisting is needed; until then, admins can add source links and summaries manually. Feed status and a manual sync action appear in **Knowledge Review**.
- `POST /api/nuer/contributions` requires a user JWT and stores community submissions as unverified. Similar title/category/dialect submissions are flagged as conflicts.
- Admin review endpoints under `/api/admin/` require a signed JWT with an admin role. Use the `ADMIN_EMAILS` allowlist secret before registering admin accounts.
- Only `verification_status='verified'` knowledge is retrieved as approved heritage context for chat.
- The Admin Console includes operational metrics, recent audit activity, community knowledge review, and cited-source management.
- The central dashboard combines real D1 overview metrics, searchable/sortable/paginated Telegram history, scheduled announcements, integrations, and superadministrator-only account management with the existing Chat, Heritage, Thok Naath Dictionary, Admin Console, and Account/sign-in pages in one sidebar-driven workspace. Dashboard access requires server-verified administrator sign-in; sign-in returns to the requested dashboard section, and logout revokes the access-token hash until expiry. Sidebar routes use `?view=` URLs and browser history, and embedded app pages reuse the existing application and authenticated session rather than duplicating business logic. The responsive sidebar can collapse on desktop or open as a mobile drawer; account actions are in the header profile menu. Group history is visible only while that group's memory consent is enabled. Integrations are reported truthfully; Facebook Pages, Instagram, WhatsApp Business, X, and TikTok do not have OAuth connectors in this deployment. Social publishing, media uploads, cross-platform contact assignment, moderation queues, and event notifications are not implemented and are not represented as working features.
- The Thok Naath (Nuer) dictionary imports the 1,021 non-empty source entries from the user-provided Nuer-English Dictionary HTML snapshot, deduplicated to 996 distinct Nuer-English pairs. The import is idempotent; imported entries retain a source label and dialect/usage caution. The D1 migration is `migrations/0008_thok_naath_dictionary.sql`.

Research and review APIs are available on the Cloudflare deployment. External AI/research requests may incur provider usage and are subject to those providers' availability.

## Security

- Set a long random `JWT_SECRET` and `BOT_SERVICE_TOKEN`.
- Passwords use PBKDF2-HMAC-SHA-256 with 600,000 iterations in the FastAPI and Worker login paths; new registrations require at least 12 characters. Legacy local PBKDF2-like hashes and deployed salted SHA-256 hashes are verified and upgraded after a successful login. Worker authentication fails closed if `JWT_SECRET` is missing and reads current roles from D1 for protected requests.
- Never commit `.env`.
- Use HTTPS in production.
- SQLite is suitable for development and a single instance. Cloudflare D1 needs a Cloudflare Worker adapter or the data schema may be migrated by a worker.
- OpenAI API calls run only on the server.
- OpenRouter and OpenAI keys are server-side environment variables/secrets; model/provider changes do not replace Nyamal's persistent system prompt.

## API

- `GET /api/health`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/chat`
- `GET /api/nuer`
- `POST /api/nuer` (admin)
- `GET /api/dashboard`
- `GET /api/admin/integrations` (admin; reports Telegram Bot API health, AI provider configuration, and unavailable platform connectors without exposing secrets)
- `GET|POST /api/admin/users` (superadmin; list users or create allowlisted administrator accounts)
- `PUT /api/admin/users/{id}` (superadmin; update roles while preserving at least one superadministrator)
- `GET /api/admin/telegram/history` (admin; retained Telegram and consent-enabled group records)
- `GET|POST /api/admin/announcements` (admin; list and schedule real Telegram group announcements)


## Nyamal's community host features

The Telegram webhook now gives Nyamal a warmer, feminine, cheerful host personality. She welcomes each new human member by first name, offers light group icebreakers with `/fun`, and can send an on-demand `/goodnight` message. Group administrators can enable recurring group goodnights with `/goodnight_on` and disable them with `/goodnight_off`. The default send time is 9:00 PM Africa/Juba time.

In a private chat, a person can opt in to recurring personal goodnight messages with `/goodnight_on` and stop them at any time with `/goodnight_off`. Private messages are opt-in; the bot cannot initiate a private conversation until the person has started it. The Cloudflare Worker checks schedules every minute. Apply the new migration before deploying:

```bash
npx wrangler d1 execute nyamal-ai --remote --file=migrations/0009_nyamal_social_presence.sql
npx wrangler deploy
```

The group schedule defaults to Africa/Juba time. Update `timezone` and `goodnight_time` in `telegram_group_settings` if a group prefers another local time.

### Opt-in group companion and administration

The Cloudflare webhook build adds selective conversation participation, short-lived group context, inactivity starters, configurable morning/afternoon/evening/night greetings, group games, and member welcomes. These features are managed in **Admin Console → Nyamal group companion**. A Telegram group admin must explicitly opt in with `/nyamal_on` before the dashboard can enable group context or passive participation. `/nyamal_off` revokes consent, disables both features, and clears retained group conversation context. The dashboard and API enforce this consent gate. Context is otherwise deleted according to the global retention setting (1–30 days). Global controls can disable proactive group behavior, limit responses per group/hour, and set a personality preference. Group controls include enablement, quiet hours, timezone, greeting schedule, response cooldown, inactivity threshold, group purpose/moderator notes, recent retained messages, and game actions.

After migrations 0001–0009 have been applied, apply migrations 0010 and 0011 once each, in order, before deploying the updated Worker:

```powershell
npx.cmd wrangler d1 execute nyamal-ai --remote --file=migrations/0010_group_companion.sql
npx.cmd wrangler d1 execute nyamal-ai --remote --file=migrations/0011_group_admin_consent.sql
npx.cmd wrangler deploy
```

For Telegram to deliver ordinary group messages to Nyamal, an owner must intentionally disable the bot's privacy mode with BotFather (`/setprivacy` → choose Nyamal → **Disable**) and ensure the bot can read and send messages in the group. Telegram may require removing and re-adding the bot after changing privacy mode. This makes group messages visible to the bot; only enable **Store group context** when the group has been informed and the group admin consents. Do not enable participation without memory consent—the dashboard and API reject that combination. Admins can pause participation, disable memory (which clears retained group context), and set quiet hours.

Telegram privacy-mode configuration is required for the Cloudflare webhook's passive group listening. Disabling **Store group context** pauses future collection; existing retained messages expire under the global retention schedule. The separate local `bot.py` polling integration retains its existing behavior and does not implement these dashboard-managed schedules, group memory, or proactive participation.
