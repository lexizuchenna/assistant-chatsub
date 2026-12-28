# ChatSub Assistant Workflow

Repo: `assistant-chatsub`  
Local folder: `~/CODES/chatsub/assistant`  
Goal: build Python assistant in batches, independent services first, then Telegram, WhatsApp and AI confirmation flow.

## Stage 1: Environment setup

Batch 1.1: Repo skeleton

- Initialise Python 3.14 project with uv and FastAPI.
- No `src` folder. Folder structure inside assistant repo root: `app`, `constants`, `constants/config`, `channels`, `core_client`, `parser`, `ai`, `conversation`, `lib`, `tests`, `docs`, `infra`, `scripts`, `.github`.
- Add `.env.example`, `.gitignore`, README, pre-commit hooks and GitHub Actions CI.
- Add staging and main branch workflow.

Exit check: `uv sync`, lint, format check, type check and empty test pass.

Batch 1.2: Config and constants

- Env validation at startup.
- Config loader for `constants/config` JSON files.
- Pydantic config schemas: channel flags, confirmation expiry, AI model settings, rate limits, health cache and support messages.
- Constants: intents, services, networks, channels, error codes and message templates.

Exit check: invalid config fails startup clearly, valid config loads locally and staging.

## Stage 2: Independent services

Batch 2.1: Logging, errors and health

- Structured JSON logger with request ID and conversation reference.
- Standard error response shape matching core error format.
- Cached `/health` endpoint with core reachability summary.
- Safe chat error messages by core error code.

Exit check: health endpoint works, logs contain no PIN, OTP, BVN or secrets.

Batch 2.2: Core client

- HTTP client for core API `/v1`.
- Signed request helper: timestamp, nonce, signature and idempotency key.
- Quote request method.
- Confirmed action method.
- Timeout and retry rules that do not duplicate purchases.
- Contract fixtures for quote and action responses.

Exit check: contract tests pass against core fixtures, replayed nonce is rejected by core staging.

Batch 2.3: Standard schemas

- `InterpretedIntent` Pydantic model with extra fields rejected.
- `AssistantQuoteRequest` model.
- `AssistantQuoteResponse` model.
- `AssistantConfirmedActionRequest` model.
- `AssistantActionResponse` model.
- Validation for phone, amount, network, service, confidence and missing fields.

Exit check: invalid AI output is rejected before core quote request.

Batch 2.4: Deterministic parser

- Parse commands and button payloads.
- Extract Nigerian phone numbers, networks, data sizes, airtime amounts and validity hints.
- Normalise network names and service names.
- Detect support, balance, transaction status and withdrawal intent where safe.

Exit check: parser tests pass for common Nigerian English and Pidgin examples.

Batch 2.5: Conversation state

- Conversation record by channel and linked account reference.
- Pending confirmation state with quote ID, nonce reference, expiry and summary.
- Clarification state for missing fields.
- Cancellation and expiry handling.
- Rate limit per chat account.

Exit check: expired confirmation cannot execute, cancelled confirmation cannot execute.

Batch 2.6: AI adapter

- OpenAI GPT-6 Luna adapter behind interface.
- Prompt that returns strict `InterpretedIntent` JSON only.
- Structured output validation and repair or clarification path.
- AI usage logging: model, tokens, estimated cost, confidence and validation result.
- Fallback to buttons and clarification when AI fails.

Exit check: AI evaluation set passes agreed threshold, AI never returns price, balance, provider or plan slug.

## Stage 3: Telegram flow

Batch 3.1: Telegram webhook

- Webhook endpoint with secret verification.
- Update parsing for messages, commands and callback buttons.
- Test bot for staging, live bot for production.
- Message sending helpers with buttons.

Batch 3.2: Account linking

- Deep link and one-time code flow through core.
- Linked account check before purchase.
- Unlink and relink safety rules.

Batch 3.3: Purchase confirmation

- Quote request to core.
- Exact summary message with confirm and cancel buttons.
- Confirmed action request after user confirms.
- Result rendering from core response only.

Exit check: Telegram staging mock data and airtime purchases work end to end.

## Stage 4: WhatsApp flow

Batch 4.1: Meta Cloud API setup

- Meta app, WhatsApp Business Account, phone number and display name.
- Webhook verification and signature checks.
- Template messages for outside 24-hour service window.
- Staging number or test flow before live number.

Batch 4.2: WhatsApp conversation

- Message and interactive button handling.
- Account linking flow.
- Quote confirmation flow shared with Telegram.
- Support handoff message and rate limits.

Exit check: WhatsApp staging message can request quote, confirm and receive core result.

## Stage 5: Sensitive actions

Batch 5.1: OTP step-up

- Core quote returns `requiresOtp`.
- Assistant asks for OTP only where core requires it.
- Cash withdrawal from chat always requires OTP.
- OTP is sent by core through email first, SMS later.
- Assistant never stores OTP plaintext in logs or conversation state.

Batch 5.2: Withdrawal chat flow

- Interpret withdrawal intent.
- Request core quote with amount and destination reference.
- Show gross amount, fee, net amount and destination summary from core.
- Require OTP and explicit confirmation.
- Send confirmed action to core and render result.

Exit check: withdrawal without OTP is rejected, withdrawal with valid OTP reaches core review or transfer path in staging.

## Stage 6: Connect to core

- Freeze assistant contract version with core.
- Run contract tests in both repos.
- Staging integration: Telegram purchase, WhatsApp purchase, clarification, cancellation, expired quote, reused nonce, low balance, provider failure and withdrawal OTP.
- Production deploy through `main` PR.
- Monitor AI cost, webhook failures, core reachability and confirmation expiry rate.

Exit check: assistant executes only confirmed actions through standard core API format.

## Repo boundary

This repo is pushed individually. Its `docs`, `infra`, `scripts` and `.github` folders live inside this repo folder. Do not depend on parent-level `~/CODES/chatsub/docs`, `~/CODES/chatsub/infra` or `~/CODES/chatsub/scripts`.
