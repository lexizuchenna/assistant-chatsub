# ChatSub Assistant System Design

Repo: `assistant-chatsub`  
Local folder: `~/CODES/chatsub/assistant`  
Runtime: Python 3.14, uv, FastAPI  
Host: GCP e2-micro in `us-east1-b`

## 1. Purpose

Assistant is the Python chat service for Telegram and WhatsApp. It helps customers ask questions, link accounts, choose plans and buy through chat after explicit confirmation. It exists as a real product service and as Uche's Python learning path.

Assistant never owns wallet balances, prices, provider selection or purchase execution. Core API owns those.

## 2. Responsibilities

- Telegram webhook first.
- WhatsApp webhook through direct Meta WhatsApp Cloud API.
- Account-linking flow with one-time codes or deep links.
- Conversation state and pending confirmations.
- Buttons, commands and deterministic parsing first.
- AI extraction only for messy natural language.
- Validation of extracted intent and missing-field questions.
- Confirmation message with exact plan, recipient, validity and price from core API.
- Signed calls to core API after explicit customer confirmation.
- Health endpoint, structured logs and safe error replies.

## 3. Channel design

Telegram:

- Bot commands and inline buttons for common flows.
- Deep link account linking.
- Test bot for staging, live bot for production.

WhatsApp:

- Direct Meta WhatsApp Cloud API.
- Business number, display name, templates and webhook verification handled through Meta.
- Respect 24-hour customer service window and template rules.
- No unofficial WhatsApp automation.

Both channels share the same conversation engine and core API contract.

## 4. AI design

Model: OpenAI GPT-6 Luna behind an adapter.

Layers:

1. Buttons and commands.
2. Deterministic Python parsing for phone numbers, networks, amounts and plan sizes.
3. AI extraction for messy natural language.
4. Pydantic validation of AI output.
5. Core API lookup for exact plan, price, balance eligibility and limits.
6. Explicit customer confirmation.
7. Core API purchase execution with idempotency key.

AI output contains intent only: action, service, network, recipient phone, amount or plan size, confidence and missing fields.

AI must not decide price, balance, provider or transaction success.

## 5. Core API integration

- Core API base URL from env.
- API version `/v1`.
- Signed service authentication with timestamp, nonce and replay protection.
- Idempotency key on every purchase request.
- Timeouts and retries must not duplicate purchases.
- Errors rendered in plain chat language using core error `code` and safe `detail`.
- Assistant does not connect directly to Postgres for money actions.

Conversation state can start in Postgres through core-owned tables or assistant-owned tables in `chat` schema, with core remaining source of truth for account and money state.

## 6. Security

- No reusable transaction PIN typed into Telegram or WhatsApp.
- No BVN, OTP secret sharing or card details collected in chat.
- Normal low-risk purchase: linked account, confirmation button, short expiry, one-time nonce and limits.
- Risk-based OTP step-up by email first, SMS later, for first purchase after linking, high amount, unusual recipient, velocity, withdrawal or sensitive account change.
- Webhook signature verification where supported.
- Request size limits, rate limits and replay protection.
- Secrets through SOPS with age encryption and server env file `600` permissions.

## 7. Config and secrets

Config location: `constants/config`.

Config covers channel feature flags, confirmation expiry, AI model settings, rate limits, health cache TTL and support messages. Config format is JSON validated by Pydantic. Secrets stay in env.

Env values include Telegram bot token, WhatsApp access token, WhatsApp phone number ID, OpenAI API key, core API base URL and service signing secret.

## 8. Deployment

- GitHub Actions build and test with uv frozen lockfile.
- CI: lint, format check, type check where practical, unit tests, contract tests, secret scan and dependency audit.
- Deploy over SSH to GCP e2-micro.
- systemd service for staging and production where needed.
- Caddy HTTPS reverse proxy for `ai.cs.retospotless.co.uk` and test hostname.
- One FastAPI worker process at first. No local LLM and no heavy background jobs.
- Health check and smoke test after deploy. Rollback on failure.

Branch rules: direct push to `staging` allowed while solo. `main` updates only through passed PR.

## 9. Observability

- One cached `/health` endpoint.
- Structured logs with request ID, channel, conversation reference and safe user reference.
- No PIN, OTP, BVN, full card details or secrets in logs.
- AI usage tracking: model, tokens, estimated cost, validation result and failure reason.
- Alerts for assistant down, core unreachable, webhook failures and AI error spikes.
- Logs retained locally for one month, then archived to R2 with admin-only link metadata.

## 10. Testing

- Unit tests: deterministic parser, phone validation, plan extraction validation, confirmation expiry, error rendering.
- Contract tests: assistant to core request and response shapes.
- Webhook tests: Telegram update fixtures, WhatsApp webhook fixtures, signature failure cases.
- AI evaluation set: Nigerian English and Pidgin purchase requests, ambiguous requests, wrong recipient cases and missing-field cases.
- Smoke tests: health endpoint, Telegram test webhook, mock purchase confirmation flow.

## 11. AI boundary and standard formats

AI does not interact directly with ChatSub data. It has no database access, no wallet access, no catalog access, no provider access and no transaction access. It only interprets natural language into `InterpretedIntent`.

Assistant flow:

1. Receive Telegram or WhatsApp message.
2. Try buttons, commands and deterministic parsing first.
3. If message is messy natural language, send only the needed text to GPT-6 Luna.
4. AI returns strict `InterpretedIntent` JSON.
5. Python validates with Pydantic, rejects extra fields, checks confidence and missing fields.
6. Assistant asks clarification if needed.
7. Assistant sends standard quote request to core API.
8. Core returns exact summary, quote ID, confirmation nonce, expiry and OTP requirement.
9. Assistant shows exact summary to user.
10. User confirms or cancels.
11. Assistant sends standard confirmed action request to core API.
12. Core executes and returns standard result.
13. Assistant renders core result only.

### InterpretedIntent

```json
{
  "intent": "purchase_data",
  "service": "data",
  "network": "mtn",
  "recipientPhone": "08031234567",
  "planSizeGb": 1,
  "amountKobo": null,
  "validityDays": 30,
  "confidence": 0.92,
  "missingFields": [],
  "needsClarification": false
}
```

Allowed intents: `purchase_data`, `purchase_airtime`, `pay_electricity`, `pay_cable`, `check_balance`, `check_transaction`, `withdraw_cash`, `fund_wallet_info`, `support`, `unknown`.

AI must not return price, balance, provider, plan slug, database ID or transaction status.

### AssistantQuoteRequest

`POST /v1/assistant/quotes`

```json
{
  "channel": "telegram",
  "linkedAccountRef": "chat_link_...",
  "intent": "purchase_airtime",
  "service": "airtime",
  "network": "airtel",
  "recipientPhone": "08021234567",
  "planSizeGb": null,
  "validityDays": null,
  "amountKobo": 50000
}
```

### AssistantQuoteResponse

```json
{
  "quoteId": "quote_...",
  "confirmationNonce": "confirm_...",
  "expiresAt": "2026-12-28T00:35:00Z",
  "summary": {
    "service": "airtime",
    "network": "airtel",
    "planSlug": "airtel-airtime",
    "planName": "Airtel Airtime",
    "validityDays": null,
    "recipientPhone": "08021234567",
    "amountKobo": 50000,
    "feeKobo": 0,
    "totalKobo": 50000
  },
  "requiresOtp": false
}
```

### AssistantConfirmedActionRequest

`POST /v1/assistant/actions`

```json
{
  "quoteId": "quote_...",
  "confirmationNonce": "confirm_...",
  "channel": "telegram",
  "linkedAccountRef": "chat_link_...",
  "confirmedAt": "2026-12-28T00:31:00Z",
  "otpCode": null
}
```

Headers: `Idempotency-Key`, `X-ChatSub-Service`, `X-ChatSub-Timestamp`, `X-ChatSub-Nonce`, `X-ChatSub-Signature`.

Cash withdrawal from chat always requires OTP, so `otpCode` must be present for withdrawal action confirmation after core quote says `requiresOtp: true`.

### AssistantActionResponse

```json
{
  "reference": "txn_...",
  "status": "successful",
  "message": "Airtel airtime sent to 08021234567.",
  "amountKobo": 50000,
  "balanceAfterKobo": 240000
}
```

Assistant displays `message` and status from core. It never upgrades pending to successful or invents a refund.
