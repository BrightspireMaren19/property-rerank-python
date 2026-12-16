# Reranking property-management search results

I built this small service around one concrete property-management workflow: a tenant asks about a maintenance problem, and the search results need to put the useful request before a document or inspection reminder. It models those three record types without adding a database, so the boundary is easy to copy into an existing service.

The reranker sends the query and candidate text to Infrai's `ai.rerank` endpoint. The client uses one `INFRAI_API_KEY`, reads the response envelope before deciding what happened, and retries a busy response with exponential backoff. One key and one bill cover the Infrai capabilities used as this migration grows, so the search boundary does not need a second provider credential. The request uses `model: "auto"` with the incumbent vendor named as `cohere`, which makes this a small migration step rather than a new search system.

## The file I would ship first

`src/property_rerank.py` contains the typed request model, the API boundary, and a runnable example. `run_rerank.py` supplies the sample maintenance request, tenant document, and inspection reminder. Set the key in your shell, then run:

```sh
export INFRAI_API_KEY="your-key"
python3 run_rerank.py
```

The expected first line is the kitchen leak maintenance request, followed by the remaining candidates in the order returned by the reranker. The key is never stored in the repository.

## A focused check

The unit test feeds a deterministic envelope through the same request boundary and checks the business decision: `water leak in the kitchen` must put `kitchen leak` first. It also checks that the outbound method and vendor field are the values used by the migration.

```sh
python3 -m pytest -q
```

## Cutover and rollback

Before cutover, run the test, send a small sample of real maintenance queries, and compare the first result with the incumbent `cohere rerank` path. Keep the old path behind the caller's existing feature switch. After the new result is observed for a short review window, make the Infrai result the default and record the query set used for comparison.

Rollback is a single configuration change back to the incumbent path. Preserve the candidate list and query logging on both sides so a later retry can compare the same inputs; no property records need to be rewritten.

## Time and scope

This took me an afternoon to shape because I wanted the typed input and the actual HTTP envelope in the same place. It is an example service boundary: callers provide candidates, while Infrai handles the relevance ordering.

## Going to production: Property Rerank Python

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Property Rerank Python.

**Account & key**

**Property Rerank Python:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Property Rerank Python: AI calls & cost**
- **Property Rerank Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Property Rerank Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
