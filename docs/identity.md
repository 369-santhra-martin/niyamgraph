# Attribution audit for PR 1

The published branch commits 0aa22da, 534c798, 2a31b9c, 26d782a, 2a2782d and dac213c list Dinu Johnson in both fields. The shared baseline bfb22b3 uses the repository owner's account name and a different address. Leave shared history untouched.

This checkout uses repository-local user.name Santhra Martin and user.email 370574090+369-santhra-martin@users.noreply.github.com. Both git var GIT_AUTHOR_IDENT and git var GIT_COMMITTER_IDENT confirmed those values. Repeat that local configuration on fresh clones.

Confirm ownership of all six changes with the contributors before reassignment. Prefer a scoped .mailmap for display-only attribution after confirmation. This preserves object IDs and lets Git clients using mailmap display the verified identity. GitHub commit attribution may still show the original author. If rewritten commit metadata is necessary, obtain explicit approval for the exact range and publication method first, record the remote tip, preserve a backup ref, replay only the approved changes on a separate branch, compare trees and verify signatures and authorship before review. Coordinate with collaborators and prefer a new review branch. No rewrite, mailmap, force push or merge has been performed.
