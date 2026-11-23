# Log

- 2026-11-23 Second label pass: deepseek-v4.1-flash labelled all 320 names independently; 9 disagreements in labels/disagreements.csv await Spencer.
- 2026-11-23 Publish prep: full-history leak scan clean (only hits: public contact domain in the User-Agent, throwaway dev/test container passwords); README rewritten for public readers; MIT LICENSE added. Push waits on Spencer.
- 2026-11-19 Added crawl loop, rules parser + canonical table, Postgres store (one-transaction save, model cache) and the `recipe-scraper crawl` CLI.
- 2026-11-18 Scaffold created: JSON-LD extractor, polite fetcher, 4 tests on a saved fixture. Found Allrecipes 403s the old
  User-Agent and ships a list-typed Recipe. Card recipe-scraper-python-port filed.
