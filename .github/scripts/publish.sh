#!/usr/bin/env bash
# Push the commits this job just made to the branch it runs on, whatever else was pushed meanwhile.
#
# `git pull --rebase || true; git push` loses the commit when another run changed the same generated file: the rebase stops
# half way, the push fails ("not currently on a branch") and every later git step in the job fails with it (gameday-refresh
# 12/16, 12/20 and 12/21 2026, including a paid props snapshot). Here a conflict is settled file by file:
#   *.jsonl, *_log.csv logs that only grow: keep the lines of both sides
#   anything else     a file this run generated whole: keep this run's copy
# A rejected push (someone pushed first) is retried. Exit 1 = not pushed; the commit is still in the run and the repository
# is left clean on its branch, so later steps can commit again.
#
#   git commit -m "..." && bash .github/scripts/publish.sh
set -uo pipefail
# the branch the job runs on: main, or a claude/** branch whose test run must never land on main
branch=$(git symbolic-ref --short -q HEAD) || { echo "publish: not on a branch"; exit 1; }
export GIT_EDITOR=true

settle() {                       # resolve the stopped rebase; false = give up
  while [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; do
    while IFS= read -r -d '' f; do
      if [[ "$f" == *.jsonl || "$f" == *_log.csv ]] && git cat-file -e ":2:$f" 2>/dev/null && git cat-file -e ":3:$f" 2>/dev/null; then
        t=$(mktemp -d)
        git show ":2:$f" > "$t/theirs"; git show ":3:$f" > "$t/ours"
        git show ":1:$f" > "$t/base" 2>/dev/null || : > "$t/base"
        git merge-file -p --union "$t/theirs" "$t/base" "$t/ours" > "$f"
        rm -r "$t"; echo "  both sides kept: $f"
        git add -- "$f"
      elif git cat-file -e ":3:$f" 2>/dev/null; then        # stage 3 = the commit being replayed = this run
        git checkout --theirs -- "$f" && git add -- "$f"; echo "  this run's copy kept: $f"
      else                                                  # this run deleted it
        git rm -q --cached -- "$f"; rm -f -- "$f"; echo "  deletion kept: $f"
      fi
    done < <(git diff --name-only -z --diff-filter=U)
    if git diff --cached --quiet; then git rebase --skip >/dev/null 2>&1 || true      # nothing left of this commit
    else git rebase --continue >/dev/null 2>&1 || true; fi
    [ -n "$(git diff --name-only --diff-filter=U)" ] && continue
    if [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; then return 1; fi
  done
}

for i in 1 2 3 4 5 6; do
  if git fetch -q origin "$branch"; then
    git rebase --autostash FETCH_HEAD >/dev/null 2>&1 || settle || true
    if [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; then
      git rebase --abort >/dev/null 2>&1 || true
    elif git push -q origin "HEAD:$branch"; then
      echo "published $(git rev-parse --short HEAD) to $branch (try $i)"
      exit 0
    fi
  fi
  sleep $((i * ${PUBLISH_WAIT:-4}))
done
echo "publish failed after $i tries"
exit 1
