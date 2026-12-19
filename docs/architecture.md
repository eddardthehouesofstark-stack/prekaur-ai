# Architecture

The Next.js App Router renders the landing page and workspace. Browser requests go to FastAPI through the configured API URL. The API runs text and image classifiers lazily and stores results using SQLite locally or PostgreSQL when DATABASE_URL is set.

A post is eligible for the feed only after its stored decision is safe. A report hides the post in the local feed. Video analysis samples frames once per second, runs OCR and aggregates the highest observed category scores. Video jobs run in the application process and expose their status through the result endpoint.

The model adapters return review on inference failure. A decision is based on the largest category score and configurable review and block thresholds. These scores are not calibrated probabilities. The dashboard summarizes submission decisions, including held and blocked submissions. The score starts at 100 and subtracts the mean flagged risk across submissions. Each submission contributes its highest category confidence multiplied by a category severity weight. Threats and severe toxicity use 1.0, identity hate and NSFW use 0.9, toxicity uses 0.7, insults use 0.6 and obscenity uses 0.5. Categories below the review threshold contribute zero. A review without a category contributes 0.5. Each repeated occurrence of a flagged category adds 0.1 to the total penalty before averaging. The result is clamped to zero and rounded. An empty dataset has no score. These weights are heuristic and unevaluated. The score does not measure actual viewing exposure. The seven-day chart groups submissions by UTC date.

A reset clears feed event signals and records a reset and notification. Eligible posts are retained. Reported posts stay hidden.

## Models

- [Falconsai NSFW image detection](https://huggingface.co/Falconsai/nsfw_image_detection) uses normal and nsfw labels and lists Apache 2.0.
- [Unitary toxic BERT](https://huggingface.co/unitary/toxic-bert) uses toxic, severe_toxic, obscene, threat, insult and identity_hate labels and lists Apache 2.0.

The text model can flag quotation, educational discussion or identity references incorrectly. The image model does not establish whether an image contains violence or other nonsexual harms. No accuracy claim is made for teenagers or for any particular population. The default model revisions are pinned. Evaluate with representative, appropriately licensed data before deployment.
