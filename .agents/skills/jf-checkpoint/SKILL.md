---
name: jf-checkpoint
description: Prepare a reviewed JobFinder Git checkpoint without altering the live Git index.
---

# JobFinder checkpoint

Read docs/AI_HANDOVER_GUIDE.md and review the changed paths against docs/CHECKPOINT_FILES.txt. Check ignored and tracked private paths, staged changes, diffs and untracked contents locally. Use ./scripts/check-project.sh --checkpoint for a literal path dry run. Report exclusions. Do not automatically stage, commit, stash, reset, push or discard work.
