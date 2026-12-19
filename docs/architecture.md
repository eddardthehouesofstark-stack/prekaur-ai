# Architecture

The Next.js App Router renders the landing page and workspace. Browser requests go to FastAPI through the configured API URL. The API calls hosted text and image models and stores results using SQLite locally or PostgreSQL when DATABASE_URL is set.

A post is eligible for the feed only after its stored decision is safe. A report hides the post in the local feed. Video analysis samples frames once per second, runs OCR and aggregates the highest observed category scores. Video jobs run in the application process and expose their status through the result endpoint.

The hosted adapter returns review on inference failure. New decisions use the provider's categorical assessment. Category confidence is null when the provider does not supply a score. Historical numeric scores remain supported. The dashboard summarizes submission decisions using heuristic severity weights and repeated-category penalties. Unscored categories use their severity weight directly. The score does not measure actual viewing exposure. The seven-day chart groups submissions by UTC date.

A reset clears feed event signals and records a reset and notification. Eligible posts are retained. Reported posts stay hidden.

## Models

The defaults, output format, limitations and configuration are described in
[hosted moderation](hosted-moderation.md). No accuracy claim is made for teenagers
or any particular population. Evaluate with representative, appropriately licensed
data before deployment.
