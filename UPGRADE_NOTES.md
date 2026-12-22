# Nyamal upgrade notes

## Included changes

- Expanded the persistent Nyamal persona in both FastAPI and Cloudflare Worker system prompts. The instructions cover emotional context, natural variation, honest AI identity, respectful boundaries, and Thok Naath language handling.
- Kept the personality in the server-side system layer so model/provider changes do not replace it.
- Added the Thok Naath (Nuer) dictionary view and imported the user-supplied Nuer-English Dictionary snapshot. The 1,021 source entries contain 996 distinct Nuer-English pairs after deduplication.
- Added idempotent local startup/seed imports and the D1 migration `migrations/0008_thok_naath_dictionary.sql`.
- Rebuilt the admin experience with operational metrics, recent audit activity, knowledge review filters/actions, and cited-source management.
- Added matching admin dashboard and knowledge-list APIs to FastAPI and the Worker.
- Fixed the local API middleware so the intended public web-chat route can reach its own conversation validation, and aligned the knowledge-review API with the Worker request format while retaining the legacy route/query compatibility.
- Kept credentials server-side. The deliverable intentionally excludes `.env`, virtual environments, Wrangler state/cache, and Python caches.

## Local verification

Run:

```bash
python -m pytest -q
node --check worker/index.js
node --check static/app.js
```

Run the current project tests and syntax checks before deployment:

```bash
python -m pytest -q
node --test worker/*.test.mjs
node --check worker/index.js
node --check static/app.js
```

## Cloudflare deployment

For an existing D1 database where migrations 0001–0007 have already been applied:

```bash
npx wrangler d1 execute nyamal-ai --remote --file=migrations/0008_thok_naath_dictionary.sql
npx wrangler deploy
```

Keep `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `JWT_SECRET`, `ADMIN_EMAILS`, and Telegram credentials in Worker secrets/environment configuration. Do not add them to source files or `wrangler.toml`.

## Dictionary provenance

The imported lexical data came from the Nuer-English Dictionary HTML file supplied with this project. Entries are attributed as a user-provided Nuer Lexicon snapshot and include a note that dialect and usage may vary. Treat translations as reference material and confirm important usage with fluent speakers; the import does not certify every entry for every Nuer variety.

## Social personality and Telegram community features (December 2026)

Nyamal now has a warmer, feminine, cheerful, and playful conversational style in both the FastAPI and Cloudflare Worker prompts. Telegram welcomes new human members by first name, supports `/fun` icebreakers and `/goodnight` on demand, and supports recurring goodnight messages.

Before deploying, apply migration `0009_nyamal_social_presence.sql`. Group administrators can enable or disable recurring group messages with `/goodnight_on` and `/goodnight_off`. Individuals can opt in to recurring private goodnight messages with `/goodnight_on` in their private chat and opt out with `/goodnight_off`. The default time is 9:00 PM Africa/Juba. The Cloudflare Worker checks schedules every minute. Private goodnight messages are opt-in.

## Production dashboard and account security

The standalone dashboard now uses live Worker APIs for overview metrics, Telegram history, scheduled announcements, integration status, and administrator accounts. Superadministrators can create and manage roles for email addresses already in `ADMIN_EMAILS`. Worker authorization checks the account's current D1 role on each request; self-demotion and demotion of the final superadministrator are blocked. New account passwords require at least 12 characters and are stored as PBKDF2-HMAC-SHA-256 hashes. Existing legacy hashes are upgraded after successful login.

No schema migration is required for these dashboard and role-management changes; they use the existing `users` and `audit_logs` tables. Unsupported social platform connectors, publishing, media uploads, moderation queues, cross-platform inbox assignment, and event notifications remain explicitly unavailable. Verify tests and the configured Cloudflare `JWT_SECRET` before deploying. Deploy with:

```bash
npx wrangler deploy
```

First-admin setup now also requires a random `INITIAL_ADMIN_SECRET` of at least 32 characters, in addition to the `ADMIN_EMAILS` allowlist. Configure it as a Worker secret or local `.env` value before initial setup, and remove it after the first account is created. Both the Worker and FastAPI bootstrap reject missing or incorrect secrets and refuse to create a second initial account.
