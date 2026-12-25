# Report classification dataset plan

## Pilot delivered

Each section of scenarios.txt has 18 original synthetic cases. The first nine supply training, the next three validation and the final six evaluation. Within each split the cases progress from easy through hard. corpus.py adds three boilerplate variants of each training case only. That produces 144 training rows from 36 underlying cases, 12 validation cases and 24 test cases. All three specialists see the same corpus with a separate yes/no target. OTHER covers benign, resolved and unrelated findings.

Difficulty is an editorial estimate. The pilot uses short reports, including several with conflicting clues. No independently sourced lab reports have been evaluated. The pilot test is now public and should become a regression suite.

## Next release target

Count unique reports before augmentation. Use four equally sized categories, one per specialist plus OTHER. Each cell below is the total across categories.

| Split | Easy | Medium | Hard | Total |
|---|---:|---:|---:|---:|
| Training | 480 | 960 | 480 | 1,920 |
| Validation | 60 | 120 | 60 | 240 |
| Locked evaluation | 60 | 120 | 60 | 240 |
| Total | 600 | 1,200 | 600 | 2,400 |

Each specialist gets 480 positive and 1,440 negative training reports. The others provide in-domain negatives. Balance loss or batches on training only. Do not count paraphrases toward these quotas.

- Easy, 25–60 words. One explicit confirmed finding, one component and a short consequence. Mix explicit names and plain-language diagnoses.
- Medium, 80–160 words. Give a component, observed behavior, review outcome and one plausible alternative ruled out by evidence. Omit category identifiers.
- Hard, 180–350 words. Use multiple components, conflicting preliminary notes, a corrective follow-up and at least two distractors. Identify one confirmed finding or explicitly mark insufficient evidence for review. Keep genuinely multi-label cases in a separate challenge set.

## Build and evaluate

1. Draft 120 unique training cases, ten per category and difficulty pair. Check reviewer agreement and label shortcuts before scaling. Include negations, resolved issues and benign lookalikes in every topic. Rotate document formats and writers across labels.
2. Record report ID, family, lab, source permission, author, difficulty, final label, supporting sentence and reviewer decision. Use licensed summaries or original synthetic text. Remove secrets and identifying data. Keep the label and supporting annotation out of model inputs.
3. Assign entire labs, templates and related incident families to one split before augmentation. Reject exact duplicates, review near matches across splits and have two reviewers independently label validation and evaluation cases. Adjudicate disagreements.
4. Reserve the 240 evaluation cases for independently authored lab reports from unseen labs. Keep them inaccessible during development. If unavailable, report the shortfall separately and keep any synthetic evaluation labeled as such.
5. Compare the keyword router, MiniLM policies, untuned model and adapters on the same cases with a common review rule. Choose thresholds on validation only. Run three training seeds. Publish per-class precision, recall, F1, review rate, false accepts on OTHER and accuracy by difficulty. Report uncertainty by resampling lab families. Require improvement over the strongest baseline on validation before opening a fresh holdout.
