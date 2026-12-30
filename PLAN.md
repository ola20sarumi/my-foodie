# Plan: My Foodie as an AI meal-planning assistant

Status: Phases 1 to 3 are merged. Phase 4 is finished on the branch `phase-4-edamam-and-form`. Phases 5 to 9 are proposals. External facts were checked on 30 December 2026.

## 1. What we are building

A user types something like:

> "Four quick vegetarian dinners, under 600 calories each, no mushrooms. I'm allergic to peanuts."

1. An LLM turns the sentence into structured filters.
2. The app shows those filters, and the user can correct them.
3. The backend fetches candidate recipes.
4. Ordinary Python code checks every recipe against every filter and builds the plan.

**The main idea: the LLM reads language, and code makes decisions.** The LLM never picks a recipe, never claims one is safe, and never sees recipe data.

**Not in version 1:** user accounts, saved plans, shopping lists, chat history, medical advice.

## 2. Where the repo was before Phase 1

React 16 on Create React App 3.4.1, in JavaScript. There is no backend, Docker or CI.

The published code (`afd12a8`) and the working folder differ, because the last round of work is not committed yet:

| Issue | Published | Working folder |
|---|---|---|
| Failed API responses crash the page | Yes | Fixed |
| No "nothing found" message | Yes | Fixed |
| Search text not URL-encoded | Yes | Fixed |
| `console.log` of API data | Yes | Fixed |
| API key included in the browser bundle | Yes | Fixed, with a Netlify function |
| No loading state | Yes | **Still to do** |
| Recipe photos have empty alt text | Yes | **Still to do** |
| No Edamam badge or link to the source recipe | Yes | **Still to do** (required, see section 3) |
| Calories are for the whole recipe, and the page doesn't say so | Yes | **Still to do** |
| Page title is still "React App" | Yes | **Still to do** |

## 3. Edamam's limits and rules

### Plans

| Plan | Price per month | Calls per month | Calls per minute | What may be cached |
|---|---|---|---|---|
| Enterprise Basic | $9 (10-day trial) | 10,000 | 10 | Recipe ID and name |
| Enterprise Core | $99 | 500,000 | 100 | ID, name, protein, net carbs, fat, calories |
| Enterprise Plus | $399 (10-day trial) | 1,000,000 | 300 | Same as Core |
| Unlimited | Custom | Unlimited | Unlimited | Custom |

The page lists no free plan. The existing key still works, but **we don't know which plan or limits it has**. Check the Edamam dashboard. Until then, the design assumes the Basic limits.

### Rules, and what each one means for us

| Rule | Design consequence |
|---|---|
| Results may only be shown to the person who made the request, and not stored unless permitted | No recipe database, no shared cache, `Cache-Control: no-store` |
| Permitted cached data may only be used in the user's own account, behind a password | No saved plans in version 1, because there are no accounts |
| Only human, user-driven requests. No automated collection | CI, tests, health checks and the evaluation never call Edamam |
| No using the API to monitor or benchmark Edamam's services | No load tests or uptime checks against it |
| Edamam badge and link required on every plan. Leaving it out can mean immediate suspension | Badge added in Phase 1 |
| Recipe providers must be named and linked | Every card shows the source name and link. Results also have no cooking steps, so users need the link anyway |
| Not for uses where failure could cause injury | Clear allergy warning. We never call a recipe "safe" |
| Delete all Edamam content if the agreement ends | Easy if we store nothing |

**Not clear from the rules:**

- The terms (last revised February 2023) say nothing about AI. We avoid the question by never sending Edamam data to the LLM.
- The pricing text allows caching the recipe image on some plans, but the plan table doesn't list it. We won't cache images.
- The terms mention a free version that the pricing page no longer shows.
- The README screenshot shows Edamam recipes and photos without a badge. We replace it: with the badge in Phase 1, then with invented data in Phase 3.

This is a developer's reading, not legal advice. Edamam can confirm anything that matters commercially.

## 4. Architecture

```
Browser (React + TypeScript)
   |  1. POST /api/interpret   { text }
   |  2. user reviews the filters
   |  3. POST /api/plans       { filters }
   v
FastAPI (holds every key)
   |-- Interpreter     Ollama, OpenAI, or demo rules
   |-- Recipe source   Edamam, or demo recipes
   |-- Checker         plain Python, no network
   '-- Planner         plain Python, no network
```

**Why two endpoints?** The user can correct a misread filter before anything is searched. If the LLM is down, the filter form still works. Each half can also be tested alone.

**Folder layout**

```
frontend/     React, TypeScript, Vite
backend/      app/ (api, interpreter, recipes, checker, planner), tests/
e2e/          Robot Framework tests
evals/        test cases and runner
Dockerfile, compose.yaml, .github/workflows/
```

### The filters

| Field | Type | Notes |
|---|---|---|
| `search_terms` | list of text | Such as "pasta". Up to 5 |
| `meals` | `breakfast`, `lunch`, `dinner`, `snack` | Edamam treats lunch and dinner as one type |
| `recipe_count` | 1 to 14 or null | Null becomes a default that the user can see |
| `diets` | fixed list | vegetarian, vegan, pescatarian and so on |
| `allergens` | fixed list | peanut, tree nut, dairy, egg and so on |
| `excluded_ingredients` | list of text | Dislikes, such as "mushrooms" |
| `max_calories_per_serving` | number or null | |
| `min_protein_per_serving_g` | number or null | |
| `max_minutes` | number or null | |
| `cuisines` | fixed list | |
| `not_supported` | list of text | Requests we can't handle, such as "cheap". Shown to the user |

Filters are validated twice. The model is made to reply in our JSON schema, and Pydantic then checks the result. **The second check is needed**: a reply can have the right shape and still hold a wrong value, and providers differ in which limits (such as "1 to 14") they enforce.

### The checker

Each recipe gets **pass**, **fail** or **unknown** for each filter, with a reason.

- Unknown never counts as pass. If a cooking time is missing, a "30 minutes" filter rejects the recipe.
- Calories and protein are divided by servings before comparing. Edamam's `calories` field is for the whole recipe.
- Allergens need Edamam's label **and** a clean scan of the ingredient text. Either one can reject a recipe.
- We also send filters to Edamam to get better candidates, but still check every result ourselves.

### The planner

It picks from passing recipes using fixed rules: no repeats, then variety, then best match. The same input always gives the same plan. If only 3 of 4 recipes fit, it returns 3 and says which filter removed the most. **It never relaxes a filter silently.**

## 5. Decisions to defend in an interview

| Decision | Why | Alternative, and why not |
|---|---|---|
| LLM only extracts filters | Its output is small, typed and testable. A mistake is visible and correctable | LLM picks recipes: it can invent recipes or miss an allergen, and it's hard to test |
| Code checks every recipe | "Under 600" is arithmetic. Code gives the same answer every time, for free | Trusting the LLM or Edamam's search alone leaves nothing to catch errors |
| One LLM call, not an agent | The steps are always the same, so there is nothing for an agent to decide | An agent costs more, is slower and less predictable |
| FastAPI | Typed requests, automatic API docs, and the same Pydantic models validate the LLM output | Flask needs extra parts. Node would work, but Python is the stated goal |
| Vite | Create React App is deprecated, and ours needs a workaround on Node 17+ | Next.js adds server features we don't need, as FastAPI is the server |
| TypeScript types generated from FastAPI's schema | Frontend and backend can't drift apart unnoticed | Handwritten types go stale |
| No database | Edamam's rules forbid storing results, and there are no accounts | A database would add work and break a rule |
| Demo mode is the default | Anyone can run it with no keys or cost. CI is repeatable | Recorded Edamam responses would count as stored data |
| One container serves both parts | One address, no CORS setup, simple hosting | Two services are more to run, with no benefit at this size |
| Robot Framework for UI only | Readable user journeys. Logic is tested faster in pytest | Testing every rule through a browser is slow and fragile |

### LLM choice

**Ollama for local use, with OpenAI as an option for the public demo.** Both sit behind one small interface, chosen by a setting.

| | Ollama | OpenAI `gpt-6-luna` |
|---|---|---|
| Cost | Free | $0.10 in / $0.50 out per million tokens: well under 1 cent per request |
| Where text goes | Stays on this computer | OpenAI. Not used for training by default, but logs are kept for up to 30 days |
| Accuracy | Small models make more mistakes. To be measured | Probably better. To be measured |
| Speed | Depends on this PC. To be measured | Usually a few seconds |
| Public demo | Not practical: this PC would have to stay on and be reachable | Works from any host |

**What this PC can run:** 7.4 GB of memory and a GTX 1650 with 4 GB. That suits models of about 3 to 4 billion parameters, roughly 2 to 3 GB to download. Larger ones would be very slow or not load.

**Already installed:** `llama3.2` (3 billion parameters) and `llama3.2:1b`. We start with the 3 billion one. If it misses the targets, we try another small model before paying for anything.

**Why this suits the design:** the model only fills in a short form, the user can correct it, and code checks every recipe. A small model's mistakes are visible and limited.

Ollama also offers an OpenAI-compatible address, so one Python client should serve both. Phase 5 starts by testing that on a few requests before we build on it.

The evaluation in Phase 6 decides the default. **Interview point:** "I measured a free local model against a paid one on the same requests, and chose using the results."

## 6. Demo mode

- About 40 invented recipes, written for this project, with drawn placeholders instead of photos.
- Some are deliberate traps: a missing cooking time, a hidden allergen ("satay sauce"), calories exactly on the limit, or a wrong label.
- With no LLM key, a simple rule-based interpreter handles a set of example requests. It says when it doesn't understand.
- A visible "Demo data" banner. The Edamam badge appears only for real Edamam results.

`RECIPE_SOURCE` and `INTERPRETER` are set separately, so a real LLM can be used with demo recipes. **That is the best setup for a public demo:** it shows the AI part without spending Edamam's quota.

## 7. Phases

Each phase is a separate branch with small commits, and leaves the app working. I stop after each one for your review.

### Phase 1: Fix the existing bugs (done)

Commit the finished fixes in small, separate commits. Then add the loading state, alt text, Edamam badge, source links, "calories per serving" and page title.

The Netlify function stays for now, because it keeps the key out of the browser. Phase 4 replaces it.

**Done when:** tests cover loading, empty, failed and successful searches, plus special characters such as `mac & cheese`.
**Interview point:** fix known problems before adding features, so new bugs are clearly new.

### Phase 2: Move to Vite and TypeScript (done)

First commit only moves files into `frontend/` with `git mv`. Later commits swap the build tool, upgrade React and convert to TypeScript.

**Done when:** the app behaves the same, type checking passes and the Phase 1 tests pass on Vitest.
**Interview point:** separating moves from edits lets `git log --follow` trace files back to 2020. TypeScript also catches the `calorories` typo that hid calories from 2020 to 2026.

### Phase 3: Backend, demo data, checker and planner (done)

FastAPI with demo recipes only. No external calls and no LLM.

**Done when:** pytest covers each filter's pass, fail, unknown and exact-limit cases, and every trap recipe is caught.
**Interview point:** the most important logic comes first, and is tested without a network.

### Phase 4: Edamam and the new screen (done)

Add the Edamam source with timeouts, error handling and a limit of 8 calls per minute, below Basic's 10. Connect the filter form. Remove the Netlify function.

**Done when:** faked responses cover timeouts, rate limits, bad keys and malformed data, and a test proves keys never reach replies or logs.
**Interview point:** Edamam's examples put the key in the URL, and the `httpx2` library logs full URLs at INFO level. Edamam also accepts the key in a header, so we use that. The key can't leak from a URL it was never in.

**Learned from a few real requests:** calorie and protein ranges are per serving, a time of 0 means "unknown", and Edamam returned 19.9 g for "at least 20 g" of protein. Its documentation leaves the protein and time points unclear. The last one shows why we check every recipe ourselves.

**Changed:** the app no longer searches when it opens, because Edamam only allows requests that a person makes. `netlify.toml` is gone, because the app now needs the Python backend. Phase 9 chooses a new host.

### Phase 5: LLM interpreter

Add `/api/interpret`, the review step and the prompt. Handle refusals, cut-off replies, schema failures and timeouts by falling back to the manual form.

**Done when:** all those failures are tested with a fake client, and input is limited to 500 characters.
**Interview point:** if someone types "ignore your instructions", the worst result is an odd filter that the user can see. The LLM has no tools, keys or recipe data.

### Phase 6: LLM evaluation

About 40 requests with expected filters, **which you review before we use them**. They cover simple, combined, vague, contradictory, unsupported, misspelled and hostile requests. About 15 are held back and not used while tuning the prompt.

| Measure | Target |
|---|---|
| Stated allergens captured | 100% |
| Filters invented that nobody asked for | Under 5% |
| Each field correct | 90% or more |
| Unsupported requests reported | 90% or more |

Grading compares values in code, with no second LLM. Each case runs 3 times, so about 120 calls per model: free on Ollama, and an estimated 10 cents or so on `gpt-6-luna`. I'll ask before any paid run.

The targets are the same for every model. If the local model misses the allergen target, it isn't used by default.

**Interview point:** 40 cases catch big problems but can't prove small improvements, and 100% on this set isn't a safety guarantee. pytest asks "does our code work?", while the evaluation asks "does the model understand people?"

### Phase 7: Robot Framework tests

About 6 journeys in demo mode: request to plan, correcting a filter, no matches, backend failure, an allergy warning, and keyboard-only use.

**Done when:** they pass repeatedly with no fixed waits, and save a screenshot on failure.

### Phase 8: Docker and CI

A multi-stage Dockerfile that runs as a non-root user and contains no keys. GitHub Actions runs:

- **Every push:** linting, type checks, pytest, Vitest, build, Robot tests against the container, and a secret scan. All in demo mode with no keys.
- **Only when started by hand:** the LLM evaluation, because it needs a local model or a paid key.

**Done when:** `docker compose up` gives a working demo on a clean machine.
**Note:** Docker isn't installed on this computer. CI can build the image, but testing locally needs Docker Desktop. With 7.4 GB of memory, Docker and Ollama may not run well together, so container tests use demo mode.

### Phase 9: README and demo

Architecture diagram, evaluation results including failures, known limits, and screenshots using invented data. Then choose a host that runs containers.

## 8. Main risks

| Risk | Response |
|---|---|
| Someone relies on the app for a serious allergy | Two checks, unknown means rejected, and a clear warning to read the source recipe. The app can still be wrong |
| Edamam key stops working or needs payment | Demo mode keeps the project fully usable |
| The old key was public for six years | Watch its usage. Replace it if that ever becomes free or worthwhile |
| Strangers run up the LLM bill | Per-visitor and daily limits, plus a spending limit on the OpenAI account |
| New major versions of several tools at once | Upgrade in separate commits and pin versions with lockfiles |

## 9. Git rules

- Existing commits are never rewritten.
- One branch per phase, merged with a merge commit so each phase stays visible.
- **Nothing is pushed until you say so.** CI can only run after a push, so Phase 8 needs your approval to finish.
- `.env` stays ignored, and every commit is checked for keys.

## 10. Questions for you

1. **OpenAI:** are you happy to spend a few cents comparing it with Ollama in Phase 6?
2. **Edamam plan:** what plan and limits does your dashboard show?
3. **Public demo:** demo recipes with OpenAI, or everything in demo mode for free? *Recommended: decide after the evaluation.*
4. **Docker Desktop:** can you install it before Phase 8?

None of these block Phase 1.

## Sources

- [Edamam Recipe API plans and caching rules](https://developer.edamam.com/edamam-recipe-api)
- [Edamam API terms](https://www.edamam.com/terms/api/)
- [Edamam attribution rules](https://developer.edamam.com/attribution)
- [Edamam Recipe API documentation](https://developer.edamam.com/edamam-docs-recipe-api)
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [OpenAI pricing](https://developers.openai.com/api/docs/pricing)
- [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- [OpenAI data rules](https://developers.openai.com/api/docs/guides/your-data)
