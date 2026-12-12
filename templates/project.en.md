# Example contract · Search panel

Synthetic example. Replace the module, commands and boundaries before merging.

- Invariants: title, rows and count must match the latest request. Preserve drafts when switching lists.
- Reproduce slow A, fast B, then late A; also cover A → B → A with isolated data.
- This example uses unittest. Rerun the relevant test, then run `python tools/verify.py python`. For UI changes, check narrow and wide views and recovery from timeouts in isolation.
- No production accounts, publishing or deletion of user data. Automated checks do not prove UI behavior.
- On recurrence, with permission consult only the private index entry for “stale response”. Recheck version and assumptions.
