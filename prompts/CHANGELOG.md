# Prompt changelog

## v1 (baseline)
Plain field-by-field instructions, no examples.

## v2
Why: v1 on llama3.1:8b (greedy) gave 100% valid JSON but date accuracy 0.20 (always null even for "5.10") and weekday 0.60 (guessed weekdays such as "sun" for a Wednesday). difficulties had duplicates and wrong categories.

Changes:
- date: explicit conversion rule with examples ("5.10" = 2026-10-05) and month names. Fixes date always null.
- weekday: explicit map from Ukrainian forms, "copy only if written, never guess from the date". Fixes hallucinated weekdays.
- difficulties: definition of every category, "one item per distinct problem, no duplicates". Fixes duplicated and mislabeled categories.
- engagement: rule for low, medium, high instead of leaving it to the model.
- two worked examples (one with date, one without) to anchor the JSON shape.

Result (100 texts, golden 30, greedy):
- llama3.1:8b: avg accuracy 0.51 to 0.77. date 0.17 to 0.97, weekday 0.43 to 0.90, engagement 0.53 to 0.70. activities (0.78 to 0.73) and successes (0.67 to 0.63) dropped slightly.
- gpt-4o-mini: avg accuracy 0.89 to 0.88, no real change (within noise), but cost per 1000 docs went from $0.18 to $0.23 because the prompt is longer.
- Known gaps left for a v3: the model still invents weekday/date for undated notes, lists negated actions ("не зробив") as activities, and the difficulty categories overlap.
