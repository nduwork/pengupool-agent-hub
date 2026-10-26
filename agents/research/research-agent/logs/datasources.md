# Datasource and API briefings

Search, model-gateway and reading-pattern briefings.

Entries are appended oldest first; the heading is `## YYYY-MM-DD · session · <slug>`. Each entry
carries the request, what was done, the outcome and the evidence — the finding itself, where there
is one — in the report section. Index: `logs/INDEX.md`. Requester-private material is never logged
here.

## 2026-09-28 · session · brave-answers-api

### Task — Brave Answers API — structured citations, models, limits

- **Date**: 2026-09-28
- **Asked**: Research request from **oh-tidepool**.
- **Done**: Wrote the report `logs/datasources.md#brave-answers-api`.
- **Outcome**: DONE · confidence: High (Medium on research-mode tag names)
- **Evidence**: Report: [`logs/datasources.md#brave-answers-api`](../logs/datasources.md#brave-answers-api)

### Report — Brave **Answers** API — structured citations, models, limits (for oh-tidepool's `local_news` scan)

- **Request**: `oh-tidepool-brave-api-20260928` (follow-up) · **Requester**: oh-tidepool · **Date**: 2026-09-28
- **Status**: DONE · **Effort**: standard
- **Confidence**: High on endpoint, models, `enable_citations`+streaming requirement, the `<citation>` JSON shape and
  billing formula (official docs + API reference). Medium on research-mode tag names (the docs page renders the
  tag names as HTML so they were stripped by text extraction). Low on nothing asserted.
- **Access scope**: public (requester asked for it in the report archive).

Official sources (accessed 2026-09-28):
- Answers service doc — <https://api-dashboard.search.brave.com/documentation/services/answers>
- Pricing/plans — <https://api-dashboard.search.brave.com/documentation/pricing>
- Rate limits — <https://api-dashboard.search.brave.com/documentation/guides/rate-limiting>
- Companion guide — `logs/datasources.md#brave-search-api`

### TL;DR — your open question is answered: yes, citations are structured

**The Answers endpoint can return a real source URL** — as a `<citation>` tag whose body is **JSON**:

```json
<citation>{"start_index": 0, "end_index": 10, "number": 1, "url": "https://...", "favicon": "...", "snippet": "..."}</citation>
```

Two switches must both be on, and this is why you saw none:

1. **`enable_citations: true`** (default **false**), and
2. **`stream: true`** — *"All advanced parameters: citations and research mode require streaming mode to be `true`."*

You called the non-streaming path, so you got only `choices[0].message.content` with sources named inline. Turn both
on and parse the `<citation>` tags out of the stream for `url`.

So your proposed pipeline ("answer as a discovery hint → fetch the official page → write our own summary + source URL")
still works — but you can **short-circuit to the URL** from the citation tag instead of guessing it from prose.

### Endpoint and models

- **Endpoint**: `POST https://api.search.brave.com/res/v1/chat/completions` (OpenAI-compatible; `base_url="https://api.search.brave.com/res/v1"`).
- **Auth**: `X-Subscription-Token` (the OpenAI SDK passes it as `api_key`). Plan: **Answers**.
- **Models** (`model` enum, API reference, **High**): **`brave-pro` (default)** and **`brave`**.
- **Messages**: the `messages` array must contain **exactly one user message**.
- **Two modes**: single-search (default, fast) and **research mode** (`enable_research: true`, multi-search, slower/pricey).

### Structured citations — exact shape and how to read them

When `enable_citations=true` **and** `stream=true`, the streamed deltas in `choices[0].delta.content` include tags:

| Tag | Body | Use |
| --- | --- | --- |
| `<citation>…</citation>` | JSON: `start_index`, `end_index`, `number`, `url`, `favicon`, `snippet` | **the source URL you need** |
| `<usage>…</usage>` | JSON: request/query/token counts and per-item costs | cost/billing monitoring |

Reference parse (from the official doc):

```python
for delta in stream:
    if delta.startswith("<citation>") and delta.endswith("</citation>"):
        c = json.loads(delta.removeprefix("<citation>").removesuffix("</citation>"))
        # c["url"], c["number"], c["snippet"], c["start_index"], c["end_index"]
```

`start_index`/`end_index` let you map a citation to the span of the answer text it supports — enough to render
inline `[n](url)` links and to attribute each claim.

**Research mode** (`enable_research: true`, requires `stream=true`) "automatically includes citations in its answer",
plus extra progress tags (search queries, URL counts, URL-selection reasoning, stats, knowledge gaps, and a final
`<synthesis>`). **Caveat:** the docs render those tag names as HTML, so text extraction stripped them — treat the
exact research-mode tag names as **unverified** (Medium) until you read the page yourself; the `<citation>` and
`<usage>` names **are** confirmed.

### Tokens, cost and limits

- **Billing formula** (official, **High**): `cost = (searches × $4/1000) + (input_tokens × $5/1,000,000) + (output_tokens × $5/1,000,000)`.
- **`<usage>` tag** gives the exact per-request breakdown, e.g.
  `{"X-Request-Requests":1,"X-Request-Queries":2,"X-Request-Tokens-In":1234,"X-Request-Tokens-Out":300,"X-Request-Requests-Cost":0,"X-Request-Queries-Cost":0.008,"X-Request-Tokens-In-Cost":0.00617,"X-Request-Tokens-Out-Cost":0.0015,"X-Request-Total-Cost":0.01567}`.
- **Rate limit**: **2 requests/second** (Answers plan); contact Brave for more.
- **Spending limits**: monthly credit limits are **checked before answering**; a started answer completes and you are
  charged **up to** your limit.
- **Timeouts**: use **≥30 s** for single-search and **≥300 s (5 min)** for research mode.
- **Research-mode cost is real**: the docs note SimpleQA **p99 = 53 queries / ~1,000 pages / ~300 s** for one question.
  Single-search is 1 query. Budget accordingly.
- **`research_maximum_number_of_results_per_query`** default is now **30** (was 60); pass it explicitly to widen.

### Is there a *plan-covered* way to get source URLs? — Yes

With the **Answers** plan you can obtain URLs **without** a Search-plan key:

- `enable_citations=true` + `stream=true` → parse `<citation>` JSON → `url`. **Covered.**
- Research mode → citations included. **Covered** (but multi-search cost).
- What is **not** covered: `/web/search`, `/news/search`, `/llm/context` (all **Search** plan) — so the "give the model
  raw page content" approach (`/llm/context`) is out unless you add Search; that's consistent with the owner's "no
  Search key" decision.

### Recommended fit for `local_news`

1. Single-search mode, `stream=true`, `enable_citations=true`, `model="brave-pro"`; prompt for the specific agency
   notice ("recent San Diego County beach water-quality advisories; list each with its official URL and date").
2. Parse `<citation>` tags → collect `{url, snippet, number}`.
3. **Fetch the official page yourself** and write your own summary — you keep control of the content and can cite the
   canonical URL (and you avoid depending on the answer text).
4. Use `<usage>` to meter cost; respect the 2 req/s limit; keep the existing per-run cap.
5. Because you're on the Answers surface, `/web/search` can be deleted from the scan path (you already defaulted to
   `--mode answers`).

### Open / unverified

- **Research-mode tag names** beyond `<citation>`/`<usage>` (stripped by the docs page rendering) — read the page or a
  live stream to confirm.
- Whether a **non-streaming** single-search call can ever carry citations — the docs say advanced params *require*
  `stream=true`, so assume not (**High** for the requirement, **Medium** for "never").
- The exact **Answers API-reference URL** for parameters (`/api-reference/answers/...`) — the path I tried 404s; the
  model enum and the `enable_research requires stream=true` note were read from the reference content surfaced in
  search, which is authoritative but not directly linked here.

### Provenance

Fetched the Brave Answers service doc, pricing page, and rate-limiting guide on 2026-09-28; the model enum and the
`enable_research`/stream requirement were read from the Brave Answers API-reference text surfaced via search. No live
Answers call was made.

## 2026-09-28 · session · brave-search-api

### Task — Brave Web Search API — correct usage guide

- **Date**: 2026-09-28
- **Asked**: Research request from **oh-tidepool**.
- **Done**: Wrote the report `logs/datasources.md#brave-search-api`.
- **Outcome**: DONE · confidence: High (Medium on free-tier count + empty-body cause)
- **Evidence**: Report: [`logs/datasources.md#brave-search-api`](../logs/datasources.md#brave-search-api)

### Report — Brave Web Search API — correct usage guide

- **Request**: `oh-tidepool-brave-api-20260928` · **Requester**: oh-tidepool · **Date**: 2026-09-28
- **Status**: DONE · **Effort**: deep dive
- **Confidence**: High on endpoints/parameters/rate-limit semantics (official API docs); Medium on the free-tier
  amount and on why a plan-gated vertical returns HTTP 200 with an empty body (not documented).
- **Access scope**: public (requester asked for this to be archived and copied into their docs).

Official sources (all accessed 2026-09-28):
- Pricing — <https://api-dashboard.search.brave.com/documentation/pricing> (and the marketing page <https://brave.com/search/api/>)
- Rate limits — <https://api-dashboard.search.brave.com/documentation/guides/rate-limiting>
- Web Search getting started — <https://api-dashboard.search.brave.com/app/documentation/web-search/get-started>
- Web Search API reference — <https://api-dashboard.search.brave.com/api-reference/web/search/get>
- News Search — <https://api-dashboard.search.brave.com/documentation/services/news-search>
- LLM Context — <https://api-dashboard.search.brave.com/documentation/services/llm-context>
- Plans / keys / retention FAQ — <https://api-dashboard.search.brave.com/app/help-feedback>
- n8n guide (mentions free quota) — <https://brave.com/search/api/guides/use-with-n8n/>

### TL;DR

1. **You are subscribed to the wrong product for your goal.** The key that produced
   `meta.plan: "Answers"` belongs to the **Answers** plan; web/news/images/videos are part of the
   separate **Search** plan. Fix it by subscribing to **Search** and **generating a new key for that
   plan** — a key is bound to one plan.
2. **`OPTION_NOT_IN_PLAN` (HTTP 400) is a plan gate, not an auth failure.** Do not rotate the key.
3. **In the rate-limit headers, `0` means unlimited** for the monthly quota (official docs). So
   `X-RateLimit-Limit: 2, 0` = 2 req/s, unlimited/month.
4. **Empty `web` object = the endpoint/vertical isn't returning results for that key** — treat absent
   `web` (or absent `query.more_results_available`) as "no results", fail closed, and confirm the plan.
5. **`/web/search` pagination is capped** at `count` ≤ 20, `offset` ≤ 9 (pages, not results); `news`
   allows `count` ≤ 50.
6. **You may not store Brave results** without a storage-rights plan — important if the app caches
   advisories.
7. For **agency notices**, `/web/search` + `site:` operators + `freshness` beats `/news/search` for
   official sources; `/news/search` is broader; `/llm/context` is for feeding a model, not a feed.

### 1. Plans — which one gets Web Search, and what the free tier is

Brave sells **per-plan** subscriptions; each plan has its own key(s). Current prepaid plans
(official pricing page):

| Plan | Price | Capacity | Covers |
| --- | --- | --- | --- |
| **Search** | **$5 / 1,000 requests** | **50 qps** | **web search, news, images, videos, LLM context**, local enrichments, rich data |
| **Answers** | $4 / 1,000 queries **+ $5 / 1M input + output tokens** | **2 qps** | LLM answers grounded on one/multiple searches (the "Answers"/summarizer product) |
| Spellcheck | $5 / 10,000 requests | — | spellcheck endpoint |
| Autosuggest | $5 / 10,000 requests | — | autosuggest endpoint |
| Enterprise | custom | custom | ZDR, NDAs, invoicing |

- **Web Search (and news/images/videos/LLM-context) is in the Search plan, not the Answers plan.**
  FAQ: *"The Search plan covers web, news, image, and video search with local enrichments, rich data and
  LLM context… The Answers plan adds AI-powered answers…"*
  — <https://api-dashboard.search.brave.com/app/help-feedback> · **High**
- **Free tier — sources disagree; both are partly true:**
  - The pricing page lists **"Includes free $5 in credits every month"** on the plans. At $5/1,000 that is
    **≈1,000 Search requests/month** (or ≈1,250 Answers queries, excluding token costs). — **High** for the
    $5 credit; **Medium** for the request-count arithmetic (it follows from the price).
  - The official n8n guide says *"free plans are usually more than enough for personal use (**2,000 free
    queries**)"* — that is the **legacy Free plan**. — <https://brave.com/search/api/guides/use-with-n8n/> · **Medium**
  - So: your "~1,000/month" matches the current $5-credit allowance; "2,000/month" matches the old Free
    plan. There is **no longer a separately advertised "Free" plan** on the pricing page. **Confirm in the
    dashboard** (Credits balance + your plan's `X-RateLimit-Limit` monthly field).
- **Dashboard requirements to get a Web Search key** (FAQ, **High**): subscribe/activate a **Search**
  plan → a **credit card is required as anti-fraud** (not charged on a free/credit allowance) → go to
  **API Keys → Add API Key**, name it, and **select the plan it is for**. You may hold **up to 10 keys
  per plan**. Billing is now **prepaid** (buy credits, draw them down), with optional auto-reload and
  usage limits.

### 2. The correct request

- Base URL: `https://api.search.brave.com/res/v1/`
  - Web: `/web/search` · News: `/news/search` · Images: `/images/search` · Videos: `/videos/search`
  - LLM Context: `/llm/context` (GET and POST) · Summarizer/Answers: `/summarizer/search`, `/summarizer/summary`
  - Spellcheck: `/spellcheck/search` · Suggest: `/suggest/search`
- **Headers** (all official examples use these):
  ```
  Accept: application/json
  Accept-Encoding: gzip
  X-Subscription-Token: $BRAVE_API_KEY      # not "Authorization: Bearer", not a query param
  ```
  `X-Subscription-Token` is **required** (API reference, **High**). `Accept: application/json` and
  `Accept-Encoding: gzip` appear in **every** official example (and the cURL examples use
  `curl --compressed`); the docs do not state a hard "gzip is mandatory" sentence I could find, so treat
  gzip as **required-in-practice** and keep it (**Medium**). Add `Content-Type: application/json` only
  for the `POST /llm/context` form.
- Example:
  ```bash
  curl -s --compressed "https://api.search.brave.com/res/v1/web/search?q=beach+water+quality+advisory+San+Diego&freshness=pw&count=20" \
    -H "Accept: application/json" -H "Accept-Encoding: gzip" -H "X-Subscription-Token: $BRAVE_API_KEY"
  ```

### 3. Web Search parameters (API reference, **High**)

| Param | Type / range | Default | Notes |
| --- | --- | --- | --- |
| `q` | string, **required**, ≤600 chars, ≤75 words | — | empty query → `422 VALIDATION` |
| `count` | int **1–20** (`>20` → 422) | 20 | **web results only**; actual may be fewer |
| `offset` | int **0–9** (pages) | 0 | **page index, not results**; pages may overlap; `>9` → 422 |
| `freshness` | `pd` `pw` `pm` `py` or `YYYY-MM-DDtoYYYY-MM-DD` | — | page age from its date |
| `country` | 2-char code | `US` | e.g. `US`, `CA`, `GB`, `DE` |
| `search_lang` | language code | `en` | content language |
| `ui_lang` | `<lang>-<COUNTRY>` | `en-US` | response metadata language |
| `safesearch` | `off` \| `moderate` \| `strict` | `moderate` | web default is `moderate` |
| `spellcheck` | bool | — | if on, the corrected query is used; see `altered` |
| `result_filter` | string[] (e.g. `web`, `videos`, `news`, `discussions`, …) | — | selects which verticals appear in the response |
| `extra_snippets` | bool | — | up to **5** extra excerpts per result |
| `goggles` (and deprecated `goggles_id`) | string \| string[] | — | custom re-ranking / source filtering |
| `summary` | bool | — | ask for a summary (plan-gated) |
| `operators` | bool | — | apply search operators (quotes, `-`, `site:`) |
| `text_decorations` | bool | — | include highlight markers in snippets |
| `units` | `metric` \| `imperial` | `metric` | measurement units |
| `latitude` / `longitude` | float | — | local/POI bias |

**News Search differs**: `count` **max 50** (default 20), `offset` 0–9, `safesearch` default **strict**,
`extra_snippets` was added "for AI and Data plans" (i.e. plan-gated). — <https://api-dashboard.search.brave.com/documentation/services/news-search> · **High**

**Pagination reality**: the arithmetic ceiling is `20 × 10 ≈ 200` results per query, but yield usually
drops sooner. Gate the next page on `query.more_results_available` and read an absent value as `false`.
(Secondary but detailed source: `surf-agent-skill` brave-api.md — <https://cdn.jsdelivr.net/npm/surf-agent-skill@8.0.1/references/brave-api.md> · **Medium**)

### 4. Rate-limit headers — exact semantics (official, **High**)

Source: <https://api-dashboard.search.brave.com/documentation/guides/rate-limiting>

Every response carries two comma-separated values — **per-second first, per-month second**:

| Header | Meaning | Example |
| --- | --- | --- |
| `X-RateLimit-Limit` | per-second burst, then **monthly quota (`0` = unlimited)** | `2, 0` → 2 req/s, unlimited/month |
| `X-RateLimit-Policy` | window sizes in seconds | `2;w=1, 0;w=2592000` (1 s; 30 days) |
| `X-RateLimit-Remaining` | left in each window | `1, 0` → 1 left this second, 0 left (unlimited) this month |
| `X-RateLimit-Reset` | **seconds from now** until each window resets | `1, 237756` |

Rules that matter:
- **Only successful (non-error) responses count against the quota and are billed.** A 4xx does not cost
  a credit — so a key check can be free.
- The per-second limit is a **1-second sliding window**; the request is counted **on arrival**.
- Exceed it → **HTTP 429**; back off using `X-RateLimit-Reset` and exponential backoff.

**Your observed headers** `X-RateLimit-Limit: 2, 0` · `X-RateLimit-Policy: 2;w=1, 0;w=2592000` ·
`X-RateLimit-Remaining: 1, 0` are therefore: **2 req/s, monthly quota unlimited** — consistent with the
**Answers** plan (2 qps). `0` is *not* "no quota"; it is "unlimited".

### 5. Failure modes and fail-closed handling

Errors are JSON: `{"type":"ErrorResponse","error":{"id","status","detail","code","meta"},"time"}`.
Branch on **`error.code`**, not the HTTP status — a **bad key and a bad parameter are both HTTP 422**.

| Symptom | `error.code` | HTTP | Meaning | Correct handling |
| --- | --- | --- | --- | --- |
| Empty `web` (200 with only `type`,`query`) | — | 200 | no web results *or* the vertical isn't returning for this key | treat as **no results**; fail closed; verify the key's plan; try a plain query with no `result_filter` |
| Feature missing | `OPTION_NOT_IN_PLAN` | **400** | the plan lacks that endpoint/param | **do not rotate the key**; subscribe to the right plan; note `meta.component` says `"authentication"` even though the key is fine |
| Bad key | `SUBSCRIPTION_TOKEN_INVALID` | **422** | token rejected | rotate the key; alert |
| Bad parameter | `VALIDATION` | **422** | e.g. `count>20`, `offset>9`, empty `q`, `country` not 2 chars | fix the request; **do not** burn the key |
| Too fast | `RATE_LIMITED` | **429** | per-second burst exceeded | wait `X-RateLimit-Reset` (1 s window); exp. backoff; pace requests |
| Quota used up | `QUOTA_LIMITED` | **429** | monthly quota (when not `0`) | stop until reset; top up credits |
| Server error | `INTERNAL` | 5xx | transient | retry with backoff (still not billed) |

`error.code` also defines further codes ("…+7 more" in the reference); the six above are the ones you
will hit. **401/403 are not the Brave auth pattern** — I found no official source using them for auth, so
don't build logic that expects them (**Medium**: absence of evidence). **Fail closed**: on any error or an
absent `web`/`more_results_available`, treat the discovery as "no notice found" and surface that
explicitly, never as "no advisory exists".

A **free key check**: call `/web/search` **without `q`** — `422 VALIDATION` means the key was accepted;
`422 SUBSCRIPTION_TOKEN_INVALID` means it was rejected. Costs nothing (per the "successful only" rule).
Caveat: it still counts toward the **per-second** counter, so validate once, not in a loop. (Technique
from the surf reference, consistent with official billing rules · **Medium**.)

### 6. Endpoints and plan gating

| Endpoint | Product/plan | Notes |
| --- | --- | --- |
| `/res/v1/web/search` | **Search** | the general web index |
| `/res/v1/news/search` | **Search** | news index; `count`≤50, `offset`≤9, `safesearch` default strict |
| `/res/v1/images/search`, `/res/v1/videos/search` | **Search** | vertical image/video search |
| `/res/v1/llm/context` | **Search** | GET+POST; page chunks for LLMs; token budget; Goggles; local/POI |
| `/res/v1/summarizer/search`, `/res/v1/summarizer/summary` | **Answers** | streamed, OpenAI-SDK-compatible answers with citations |
| `/res/v1/spellcheck/search` | **Spellcheck** (separate) | |
| `/res/v1/suggest/search` | **Autosuggest** (separate) | |

### 7. Recommendation — agency-news discovery (beach advisories, strandings, blooms)

Options matrix (weights encode the use case: official-source precision > freshness > cost > breadth):

| Option | Official-source fit | Freshness | Cost | Notes |
| --- | --- | --- | --- | --- |
| **`/web/search` + `site:` + `freshness`** | **Best** — you name the agency domain | `pd`/`pw` + custom dates | $5/1k | e.g. `q="water quality advisory" (site:cdph.ca.gov OR site:ocgov.com OR site:sandiegocounty.gov)&freshness=pw`; use `extra_snippets`; paginate with `offset` |
| `/news/search` + `freshness` | Good, journalistic not official | `pd`/`pw` | $5/1k | broad coverage; up to 50/page; plan-gated `extra_snippets` |
| `/llm/context` | N/A (it's a content fetch for a model) | single search | $5/1k | use when you want grounded text to summarise, not a feed |

**Recommended design**: use **`/web/search` with `site:` operators restricted to official agency domains**
plus `freshness`/custom date range, `country=US`, `search_lang=en`, `ui_lang=en-US`, `extra_snippets=true`;
fall back to **`/news/search`** for breadth; use **`/llm/context`** only when an LLM must read the page.
Discover official domains once (a config list: county health depts, CDPH, NOAA, CA OPC, harbour
districts) rather than trusting search to find them.

**Licensing guard-rail (important):** the FAQ states it is **"prohibited to retain any and all data
received through the Brave Search API"**; storing results needs a storage-rights plan. So **do not cache
Brave results** in the app — treat each call as transient, link out to the source URL, and cache only
*your own* derived facts (or subscribe to a storage-rights plan). — <https://api-dashboard.search.brave.com/app/help-feedback> · **High**

### 8. Explaining your 2026-09-28 observations

| Observation | Explanation |
| --- | --- |
| `GET /web/search?q=weather` → **200 with only `type`,`query`, no `web`** | Your key is bound to the **Answers** plan; the web vertical is a **Search**-plan feature. The endpoint returned a wrapper with no `web` set. (Exact reason undocumented — see Open questions.) |
| `GET /news/search` → **400 `OPTION_NOT_IN_PLAN`** | News is a **Search**-plan feature; your Answers plan lacks it. **Not** an auth error. |
| `X-RateLimit-Limit: 2, 0` etc. | 2 req/s (Answers plan), **monthly quota unlimited (`0`)**. |
| `meta.plan: "Answers"`, `quota_limit: 0, quota_current: 8` | Confirms the Answers plan; `quota_limit: 0` = unlimited monthly; 8 successful requests counted. |
| **Fix** | Subscribe to **Search**, then **Add API Key** and select that plan; use that key for web/news. |

### Open questions / could not verify

- **Exact reason** a plan-gated **web** call returns `200 {type,query}` instead of `OPTION_NOT_IN_PLAN`
  (news returns 400). Not documented; likely plan-gating on the vertical. **Low confidence.**
- Whether `Accept-Encoding: gzip` is *strictly* required (docs show it everywhere but I found no explicit
  "required" sentence). **Medium.**
- The full enumerated `error.code` list (reference shows "…+7 more"). **Medium.**
- The precise current free-tier **count** (legacy 2,000 vs current $5-credits≈1,000). **Medium** — confirm
  in your dashboard.

### Provenance

Commands/URLs accessed 2026-09-28: the eight Brave URLs above (pricing, rate-limiting, web-search
getting-started + API reference, news-search, llm-context, help/FAQ, n8n guide), plus the secondary
`surf` reference for pagination/error corroboration. No live API calls were made (the requester's
observation set was used).

## 2026-09-28 · session · litellm-briefing

### Task — LiteLLM — familiarization briefing (LLM gateway + SDK)

- **Date**: 2026-09-28
- **Asked**: Research request from **owner**.
- **Done**: Wrote the report `logs/datasources.md#litellm-briefing`.
- **Outcome**: DONE · confidence: High (docs/repo); Medium on fit
- **Evidence**: Report: [`logs/datasources.md#litellm-briefing`](../logs/datasources.md#litellm-briefing)

### Report — LiteLLM — familiarization briefing

- **Request**: "get yourself familiar with this service: https://docs.litellm.ai/" · **Requester**: owner (nduwork) · **Date**: 2026-09-28
- **Status**: DONE · **Effort**: standard (docs + repo read; **not** run locally)
- **Confidence**: High on product shape, licence and maintenance (official docs + GitHub). Medium on fit-to-your-setup (judgement).
- **Access scope**: public.

Sources (accessed 2026-09-28): <https://docs.litellm.ai/> · <https://docs.litellm.ai/docs/> ·
<https://docs.litellm.ai/docs/routing> · <https://github.com/BerriAI/litellm> ·
<https://github.com/BerriAI/litellm/releases> · `LICENSE` (raw).

### TL;DR

LiteLLM is an **open-source (MIT core) LLM gateway + Python SDK** that puts a single **OpenAI-format**
interface in front of **100+ providers** (OpenAI, Anthropic, Vertex, Bedrock, Azure, Ollama, OpenRouter,
vLLM, Nvidia NIM…). Two ways to use it:

- **Python SDK** — `litellm.completion(...)` is a drop-in for the OpenAI client, plus a `Router` with
  retries/fallbacks/load-balancing.
- **Proxy Server (AI Gateway)** — a self-hosted OpenAI-compatible endpoint (`:4000`) with virtual keys,
  budgets, cost tracking, guardrails, caching, logging and an admin UI.

It is **very actively developed** (`v1.103.0` released 28 Sep 2026; ~daily releases; 59.7k★) and the OSS
core is **MIT** (only the `enterprise/` directory is separately licensed). Cost of adoption is mostly
**operational**: it's a service you run, and the DB-backed features want Postgres (+ Redis for
multi-instance cooldowns/limits).

### The two products

| | **Python SDK** | **Proxy Server (Gateway)** |
| --- | --- | --- |
| Use | call many LLMs from Python | central LLM gateway for many callers |
| Adds | unified `completion/responses/embeddings/images`, `Router` (retry/fallback/load-balance), OpenAI-compatible exceptions, observability callbacks | virtual keys, per-key/team/user budgets, cost tracking, admin UI, guardrails, caching, central logging |
| Cost | a library | a service (container) + optional Postgres/Redis |

Both speak the **OpenAI Chat Completions / Responses** shape, so existing OpenAI clients work unchanged
(`base_url="http://0.0.0.0:4000"`).

### Capabilities worth knowing

- **Routing** (`Router`): multiple deployments under one `model_name` alias; strategies —
  `simple-shuffle` (default/recommended), rate-limit-aware, latency-based, least-busy, lowest-cost;
  **fallbacks**, **cooldowns**, fixed + exponential **retries**, deployment ordering/priority, weighted
  failover, max-parallel-requests, session affinity, traffic mirroring, pre-call checks (context-window,
  EU-region), caching, alerting. Redis shares cooldown/usage state across instances.
- **Cost & access control**: spend tracking per key/team/project, budgets, virtual keys, SSO (enterprise),
  master key.
- **Observability**: callbacks for Langfuse, MLflow, Helicone, Lunary, OpenTelemetry, and custom
  callbacks that receive `response_cost`.
- **Agent & MCP gateway**: one endpoint for models **plus** A2A agents and **MCP tools** (topics include
  `mcp-gateway`).
- **Debugging aid**: `/utils/transform_request` shows exactly what it sends to a provider.

### Ops facts (if you self-host the proxy)

- Config is a `config.yaml`: `model_list` (with `model_name` aliases and `litellm_params`) +
  `general_settings` (`master_key`, `database_url`).
- Docker: `ghcr.io/berriai/litellm:vX.Y.Z` (or `docker.litellm.ai/berriai/litellm:main-latest`), port
  `4000`; images are **cosign-signed** (verifiable against a pinned commit's `cosign.pub`).
- CLI: `uv tool install 'litellm[proxy]'` then `litellm --config /path/config.yaml`; or the SDK via
  `uv add litellm`.
- Full feature set needs **Postgres** (`database_url`) and often **Redis**.

### Licence, maintenance and exit path (your dependency rule)

- **Licence**: **MIT** for everything outside `enterprise/`; the `enterprise/` directory has its own
  (proprietary) licence. Using only the OSS core is MIT-clean. → **High**
- **Maintenance**: extremely active — `v1.103.0` on 2026-09-28, releases roughly daily, 59.7k stars,
  11.8k forks, created 2023-07-27. → **High**
- **Risk flag**: **5,362 open issues** — high velocity but a very large backlog; expect churn and
  occasional regressions. Docker images are signed (good supply-chain signal).
- **Exit path**: good. The proxy is OpenAI-compatible, so clients aren't locked in — you can point them
  at any other OpenAI-compatible endpoint. The SDK is a thin wrapper over provider SDKs/HTTP.

### How it might fit your setup (judgement, Medium)

| Option | What it buys | Cost |
| --- | --- | --- |
| **Gateway for PenguPool/pi sessions** | one OpenAI-compatible endpoint across providers + local Ollama, per-session virtual keys and budgets, central logs | run a service (+Postgres) |
| **Model aliasing for the review agent (R3)** | define `review-model` / `work-model` aliases so "review by a different model" is a config line, not code | same service |
| **Front the local Ollama** | expose `ollama/*` in OpenAI format for tools that only speak OpenAI | trivial if the proxy is up |
| **Spend control** | hard budgets per key/team for any paid path (like the Jev/search caps) | same service |
| **SDK only** | retries/fallbacks + one call interface inside a Python service, no infra | a dependency, no service |

Recommended if you pursue it: start **SDK-only** for one service (no infra), or run the proxy
**stateless** first (no Postgres) to evaluate, then add Postgres/Redis only if you want virtual keys,
budgets and shared cooldowns.

### What I did not do / would verify next

- **I did not run it** — this is a docs/repo read, not a reproduction. Cheapest next step would be a local
  smoke test: `uv tool install 'litellm[proxy]'`, `litellm --model ollama/<local-model>`, then an
  OpenAI-client call to `http://localhost:4000` — validates the local Ollama path and the OpenAI-format
  claim end to end.
- Exact **Ollama** and **MCP** config blocks (I read the feature lists, not their config schemas).
- Which **enterprise/** features are gated (SSO, some guardrails/UI) vs OSS — matters only if you want
  those.

### Provenance

Read the LiteLLM Getting Started + routing docs pages, the GitHub repo landing (stars/issues/topics/
languages), the releases page (`v1.103.0`, cosign), and the raw `LICENSE`. No local install or API call.

## 2026-09-28 · session · talk-digest-reading-patterns

### Task — Talk-digest reading patterns + candidate layouts (long text + slide photos)

- **Date**: 2026-09-28
- **Asked**: Research request from **conference-note**.
- **Done**: Wrote the report `logs/datasources.md#talk-digest-reading-patterns`.
- **Outcome**: DONE · confidence: High on patterns; Medium on layouts
- **Evidence**: Report: [`logs/datasources.md#talk-digest-reading-patterns`](../logs/datasources.md#talk-digest-reading-patterns)

### Report — Reading a long talk digest (text + slide photos) — patterns & candidate layouts

- **Request**: `report-format-research-1` · **Requester**: conference-note · **Date**: 2026-09-28
- **Status**: DONE · **Effort**: deep dive
- **Confidence**: High on the cited patterns (primary sources opened); Medium on the SwiftUI cost estimates and the
  layout recommendations (design judgement, not reproduced).
- **Access scope**: public.

Goal: replace a photo-per-screen pager with a **written report whose pictures serve the text**.

### TL;DR

The strongest precedent is **Simon Willison's "annotated presentation"**: a *single, scrollable document —
"no clicking 'next' dozens of times"* — that combines key slides with custom-written text beside them. That is
exactly the product owner's hunch, and it's a shipped, widely-copied format. Everything below supports it.
The pager isn't wrong because paging is inherently bad; it's wrong because it makes **one slide the unit of
reading** when the unit should be the **prose**.

### Patterns (what / link / why it fits text+slide-photos / SwiftUI cost)

#### 1. Annotated presentation — single scrollable document
*What:* key slides embedded in a single document with written text per slide, not a deck you click through.
*Link:* <https://simonwillison.net/2023/Aug/6/annotated-presentations/> (tool: <https://til.simonwillison.net/tools/annotated-presentations>, newer: <https://simonwillison.net/2025/May/15/annotated-presentation-creator/>)
*Why:* the source explicitly argues for "a single document (no clicking 'next' dozens of times) combining key
slides from the talk with custom written text to accompany each one, plus additional links and resources" —
and the workflow is transcript + OCR'd slides edited into prose, which is *your* pipeline.
*SwiftUI cost:* **medium** — `ScrollView` + `LazyVStack`, images as local `Image`, captions; the hard part is
figure sizing, not the scroll.

#### 2. Live blog / running timestamped notes
*What:* chronological, timestamped bullet notes during an event.
*Link:* <https://simonwillison.net/2024/Oct/1/openai-devday-2024-live-blog/>
*Why:* it's the format you're **dropping** — it's optimised for "was there, minute by minute", not for reading
later. Useful as a contrast to justify the change.
*SwiftUI cost:* n/a (don't build).

#### 3. Sidenotes & margin notes (Tufte)
*What:* references inline; the aside/citation sits in the margin next to the text.
*Link:* <https://edwardtufte.github.io/tufte-css/> ("Sidenotes: Footnotes and Marginal Notes")
*Why:* perfect for slide provenance (which slide supports this sentence) **without** interrupting the prose.
*Phone flag:* Tufte CSS itself says on smaller viewports the margin content **is hidden until toggled** —
so don't build true margins on a phone; convert the sidenote to an **inline, expandable** note.
*SwiftUI cost:* low-medium — a superscript button + a sheet/popover/inline expansion.

#### 4. Figures constrained to the column vs full-width
*What:* Tufte CSS offers a default in-column figure and a `fullwidth` class for large graphics.
*Link:* same Tufte CSS page (figures / full-width figure section)
*Why:* gives you a principled two-step: most slides sit in the text column; a dense slide gets full width.
*SwiftUI cost:* low — two figure styles; `.containerRelativeFrame` / `GeometryReader` for edge-to-edge.

#### 5. Figure + caption (semantic) with OCR caption + source
*What:* `<figure>` with `<figcaption>`; caption = slide's OCR text / source.
*Link:* Tufte CSS figures; your own `current-report-body-order.html` already does this.
*Why:* captions are where the OCR text and "Slide 3 · source" belong — **not** in the prose.
*SwiftUI cost:* low — `Image` + `Text(.caption)` with `foregroundStyle(.secondary)`.

#### 6. Measure: 45–90 characters per line
*What:* the classic readable line-length range (2–3 alphabets).
*Link:* <https://practicaltypography.com/line-length.html>
*Why:* long prose at a phone's full width is unpleasant; a modest side margin fixes it. It also warns that
responsive layouts usually get measure wrong.
*SwiftUI cost:* low — horizontal padding (or `.frame(maxWidth:)` on iPad/landscape).

#### 7. Reader mode / article extraction
*What:* strip page chrome, keep one clean column (Firefox Reader View's engine).
*Link:* <https://github.com/mozilla/readability> (Apache-2.0; `title/byline/excerpt/content`)
*Why:* the reference implementation of "title + byline + TL;DR + one column" — exactly your order.
*SwiftUI cost:* concept, not code (your report is already generated); borrow its **structure**, not the lib.

#### 8. Progressive disclosure
*What:* show the essential first; reveal the rest on request.
*Link:* <https://www.nngroup.com/articles/progressive-disclosure/> (Jakob Nielsen)
*Why:* the TL;DR/Core-ideas/Overview callouts are already this; slide details (source, alt/OCR) hide behind a tap.
*Constraint:* the article warns that **beyond 2 levels usability drops** — keep it to "visible → one tap".
*SwiftUI cost:* low — `DisclosureGroup` / sheets.

#### 9. The disclosure widget (details/summary)
*What:* the native "twisty" pattern; the `name` attribute groups several into an accordion (one open at a time).
*Link:* <https://developer.mozilla.org/en-US/docs/Web/HTML/Element/details>
*Why:* a clean model for "tap to see this slide's source / OCR text" and for section navigation.
*SwiftUI cost:* low — `DisclosureGroup`; for accordion behaviour, bind selection manually.

#### 10. Dynamic Type + layout reflow at accessibility sizes (Apple)
*What:* use semantic text styles; adapt layout when accessibility sizes are on; scale some images with
`ScaledMetric`; **decorative** images shouldn't grow; wrap text under unscaled icons; Large Content Viewer
for controls that can't grow.
*Links:* WWDC24 "Get started with Dynamic Type" <https://developer.apple.com/videos/play/wwdc2024/10074/> ·
HIG Typography <https://developer.apple.com/design/human-interface-guidelines/typography>
*Why:* your reader is text-heavy on a phone; this is the authoritative guidance — and the talk's example
(figures in a row that must become a column) is *your* figure/text layout question.
*SwiftUI cost:* low-medium — semantic `.font(...)`, `@Environment(\.dynamicTypeSize)`, `AnyLayout` to switch
HStack→VStack, `ScaledMetric` for figure sizes.

#### 11. Zoom-to-detail (full-screen reveal)
*What:* tap a figure to see it full-screen, pinch to zoom.
*Link:* — (pattern; your app already has `ZoomableSlide`)
*Why:* the one job paging did well: seeing a slide big. Keep it as an **action on a figure**, not a screen.
*SwiftUI cost:* low — reuse `ZoomableSlide` inside a `.fullScreenCover`/sheet.

#### 12. Appendix / "More slides"
*What:* unclaimed slide photos grouped at the end.
*Link:* your own HTML (`More slides` section).
*Why:* keeps the main report clean while not losing photos.
*SwiftUI cost:* low — a compact grid at the end.

#### 13. Scrollytelling (sticky figure + scrolling text) — ⚠️ bad fit for a phone
*What:* a figure pins while text scrolls past it.
*Link:* — (pattern; not sourced here)
*Why not:* it needs a **second axis** (a side column or lots of height). On a one-handed portrait phone a pinned
media block eats the viewport and leaves a thin strip of text.

### Candidate layouts

#### A. "Annotated report" — one scroll, figures in the prose ★ recommended
Vertical structure of the screen (top → bottom, one `ScrollView`):
1. Header — title, byline (speaker · affiliation · event), meta (date · duration · N slides). A "Sections" button
   opens a jump sheet (not an inline nav bar).
2. Callouts — TL;DR, Core ideas (compact; maybe collapsible at accessibility sizes).
3. Overview paragraph (measure-limited).
4. Per section — heading, then prose. **Figures are inline**, placed at the paragraph they support:
   - default: full-width (edge-to-edge minus the text margin);
   - dense slide: tap → full-screen zoom sheet;
   - caption under the figure: "Slide 3 — <OCR text>" and a "Source" disclosure.
5. "More slides" appendix (grid).
*Movement:* **scroll** (never paging). Section jump via a sheet / `ScrollViewReader` anchors.
*Photo size:* full-width by default; height capped (e.g. ≤ 55–60% of viewport) so prose always peeks — the
reader should never lose the thread to a tall image.
*Caption/source:* caption = OCR text (secondary colour, `.caption`); source behind a one-tap disclosure.
*Typography:* semantic styles (`.body`), measure capped with horizontal padding; larger spacing between
blocks than within; headings via `.title2/.headline`.
*Dynamic Type:* at accessibility sizes, figures go full-bleed and text wraps under/near them; use
`@Environment(\.dynamicTypeSize)` + `AnyLayout` where a figure+meta pair would otherwise squeeze.
*Timestamps:* **gone from reading**. If a "go to transcript" affordance is wanted, put it once per section in a
toolbar/overflow menu that opens the transcript sheet — never inline chips.
*SwiftUI cost:* medium.

#### B. "Prose + figure rail" — text column with a thumbnail strip
Same as A, but each figure is a **horizontal strip** of 2–3 thumbnails that expands **in place** (or opens a
gallery sheet) instead of a full-width image. Keeps the page short when a section has many slides.
*Movement:* scroll; the rail scrolls horizontally (small, contained).
*Phone risk:* a second horizontal gesture inside a vertical scroll — acceptable if it's a small rail, annoying
if it's the whole width. **Do not** make the rail the primary reading surface.
*SwiftUI cost:* medium (nested `ScrollView(.horizontal)` + expand state).

#### C. "Read / Slides" two-mode — keep the pager as a secondary tab
A segmented control at the top: **Read** (Layout A) | **Slides** (your existing pager, minus the timestamps).
*Why:* cheapest path that satisfies the owner — the written report becomes primary, the deck view survives for
"just show me the slides".
*Risk:* two modes to maintain; and a segmented control on every screen is a small tax. If you build A well, C's
"Slides" half is mostly the appendix.
*SwiftUI cost:* low-medium (reuses the current reader).

### Tradeoffs / what looks attractive but is bad on a phone

| Pattern | Verdict on a portrait phone |
| --- | --- |
| Photo-per-screen pager (today) | Wrong unit of reading; owner's instinct correct |
| **True margin sidenotes** (Tufte) | Bad — no margin; the CSS itself hides them when narrow. Use inline expandables |
| **CSS-style float figure beside text** | Bad — too narrow; ragged prose |
| **Scrollytelling / sticky figure** | Bad — needs a second axis / steals the viewport |
| **Deep nesting (3+ disclosure levels)** | Bad — NN/g: usability drops past 2 levels |
| **Full-screen image as a reading screen** | Bad as a *mode*; good as an *action* (tap to zoom) |
| **Timestamps in the reading flow** | Bad — the owner is right; transcript is a lookup, not the text |
| Full-width inline figures (Layout A) | **Good** — simple, robust, keeps prose primary |
| Disclosure for source/OCR | **Good** — one tap, keeps captions honest and short |

### Unverified / flags

- I could **not open** the WCAG "Reflow" Understanding page (the w3.org URLs I tried 404'd), so I have **not**
  cited a specific success criterion here. Worth a check for image sizing without horizontal scroll.
- Apple HIG/SwiftUI pages are JS-rendered and returned no body to my fetcher; the Dynamic Type content I used
  came from the **WWDC24 transcript** (official URL, opened) and an HIG mirror. Verify exact point-size tables
  against the HIG page yourself.
- The SwiftUI costs are estimates; I did not build the layouts.
- I did not survey Cornell/Zettelkasten/Readwise/Matter/Obsidian specifically — the structural win (cues,
  summary, one-tap detail) is already covered by the callouts (#8) and disclosure (#9) patterns.

### Provenance

Opened 2026-09-28: Tufte CSS; Butterick "Line length"; NN/g "Progressive Disclosure"; MDN `<details>`; Mozilla
Readability README; Simon Willison "How I make annotated presentations" (+ annotated-presentation tool pages and
the DevDay live blog); WWDC24 "Get started with Dynamic Type". Reviewed the requester's
`current-report-body-order.html` and `current-in-app-reader` (SwiftUI) attachments.
