# recipe-scraper

A polite, resumable recipe crawler in Python. It pulls schema.org JSON-LD `Recipe` data from recipe sites,
normalizes the ingredient lines into a canonical name plus a grocery category, and stores everything in Postgres.

It is a rewrite of the crawler in [Sjbrimley26/recipe-app](https://github.com/Sjbrimley26/recipe-app)
(Node, 2020). Why rewrite: Allrecipes returns 403 to the old axios User-Agent and 200 to a browser one, and its JSON-LD
`@type` is now `["Recipe","NewsArticle"]`, which the old exact-match check missed. This version handles list-typed and
`@graph` JSON-LD, sends an honest User-Agent, and keeps its crawl state so a run can resume.

## What it does

- **Extract**: JSON-LD `Recipe` objects (single, list, `@graph`, typed-list) via BeautifulSoup.
- **Fetch politely**: real User-Agent with a contact string, `robots.txt` honoured, a minimum interval between
  requests, bounded retries.
- **Crawl**: frontier with depth and page limits; an atomic state file makes a re-run resume where it stopped.
- **Normalize ingredients**: a rules parser handles "1 1/2 cups packed brown sugar, divided", a canonical-name table
  collapses variants, and only names the table does not know go to an optional local-model fallback.
- **Store**: one transaction per recipe plus its ingredients in Postgres; recipes upsert by URL, so repeats are safe.

## Run it

```
docker run -d --name recipes-pg -e POSTGRES_PASSWORD=dev -p 127.0.0.1:5432:5432 postgres:16-alpine
export DATABASE_URL=postgresql://postgres:dev@127.0.0.1:5432/postgres
uv venv .venv && uv pip install -p .venv/bin/python -e '.[dev]'
.venv/bin/recipe-scraper crawl --state crawl.json --max-pages 20 --max-depth 2 --interval 3 https://example.com/recipes
```

Re-running with the same `--state` resumes. The password above is a throwaway for a local container; change it for
anything you expose.

## Tests

```
.venv/bin/pytest
```

Parser and extractor tests run on a saved fixture and need no network. `tests/test_store.py` starts its own
throwaway Postgres container and skips when Docker is not available.

## Politeness

Check each site's terms before pointing this at it. The crawler obeys `robots.txt`, waits between requests
(`--interval`), identifies itself in the User-Agent, and is meant for small samples: keep `--max-pages` low. It does
not log in, bypass paywalls, or fetch anything robots disallows.

## Ingredient normalization

1. Parse the line with rules (quantity, unit, name, note).
2. Canonicalize the name with a lookup table stored in Postgres (replaces the old hardcoded replacement list).
3. Names not in the table may go to a local model: name to canonical name plus a category from a closed list.
   Output is schema-constrained, validated against the list, and cached so each distinct name is asked once.
   Invalid answers become `other` and are flagged for review.

Categories: produce, dairy, meat, seafood, baking, spice, pantry, frozen, beverage, other.

## Labels

Ingredient labels for the model comparison (`labels/ingredient_labels_draft.csv`, 320 names): a draft pass
(Claude), an independent second pass by a different model family (deepseek-v4.1-flash) from the name alone,
then human adjudication of the 9 rows where the two disagree (`labels/disagreements.csv`).

## Results

_Placeholder: model comparison on the labelled ingredient names (rules-only vs candidate local models) goes here once
`scripts/compare_models.py` has been run against the adjudicated label set in `labels/`._

## License

MIT, see [LICENSE](LICENSE).
