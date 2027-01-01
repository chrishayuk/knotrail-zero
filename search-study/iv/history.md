# Local recovery and history verification

Before the new study the research branch ended at 8aec3b1, twelve
commits beyond 0b47e0b. On 29 December 2026 the GitHub API returned
public visibility for the origin. A push to that repository would make
the work public. This study uses local recovery bundles only.

The initial self-contained bundle is under
`work/backups/autonomous-8aec3b1/zero.bundle`, outside version control.
It contains the entire branch, the pre-rewrite research tip a11d13d
and both championship tags. An independent bare clone from the bundle
passed a full Git object integrity check. The backup remains on the same
volume as the original. It protects against branch mistakes, with no
independent protection against loss of the device.

The reflog says “remove attribution lines” at 20:09:59 UTC. The
repository's COMMITS.md at d3e3ec0 documents the cleanup. An
[independent comparison](history.py) examined all branch ancestors,
including both sides of merges, with the following results.

| Tips compared | Commits | Changed IDs | Changed messages | Changed trees |
|---|---:|---:|---:|---:|
| a11d13d and a4fbc8d | 134 | 96 | 3 | 0 |
| d027f0b and 4cf28a7 on public-release | 124 | 86 | 4 | 0 |

The second row includes the first three edits. The direct message
changes removed co-author lines from 2a9ab95, f97054d, 9cfbc75 and
d027f0b. Their replacements are 80c9c7d, 3f5e547, 268ff71 and 4cf28a7.
The comparator ignores surrounding whitespace when checking remaining
message text. Commit headers apart from parent IDs were identical,
including authors, committers and dates. Each parent mapped to the
same place in the graph. The reflog does not establish who initiated
the change or why. The study did not undo it or modify any tags.

Preserve cited identifiers in the original evidence. The
[previous tree audit](../iii/protocol.md#repository-identity-check)
records the championship mappings. To replay the checks while local
reflog objects are available, run from the repository root.

```sh
backup=work/backups/autonomous-8aec3b1
(cd "$backup" && shasum -a 256 -c SHA256SUMS)
git bundle verify "$backup/zero.bundle"
git -C "$backup/restored.git" fsck --full
python3 search-study/iv/history.py "$backup/restored.git"
python3 search-study/iv/history.py . d027f0b 4cf28a7
```
