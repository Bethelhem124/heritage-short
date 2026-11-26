# Experiments (target about 10)
Format: hypothesis -> change (one thing, same seed) -> result -> decision. Fill from runs.jsonl.

| # | Hypothesis | Change (one variable) | Result (evidence: run line / shot id) | Decision |
|---|---|---|---|---|
| 1 | Adding a fixed character description to every prompt reduces identity drift | with vs without description, seed 42 | | |
| 2 | A style block keeps the look consistent across shots | with vs without style block | | |
| 3 | Narration style instruction ("calm, warm, slow") improves delivery | with vs without style line | | |
| 4 | Gentle single movement beats complex motion in Wan clips | simple vs complex motion prompt | | |
| 5 | 480p drafts save quota without changing which shots I pick | 480p vs 720p on 3 shots | | |
| 6 | Three ACE-Step candidates: which sits best under narration | caption variants | | |
| 7 | Naming an exact adult age and build in the prompt will make the graduate look like a grown man, not the boy | Edited the zerihun_adult description and the s07 and s08 image prompts (same seed setting, one change) | The graduate now looks like an adult, as I wanted. The face is still not an exact match to the boy, because the image model takes no reference photo | Keep the new prompts. Use shared clues (book, warm light, thoughtful expression) to carry identity across ages  | | |
| 8 | Strong adult words like "mature" and "stubble" will make him too old | Used those words in the first adult prompt | The picture looked too old (middle-aged) | Replaced them with "young man of about 22, smooth face, no beard" | | |
| 9 | | | | |
| 10 | | | | |

## Suggested practice that beat my instinct / one that did not (for the report)
- Beat my instinct: 
- Did not: 
