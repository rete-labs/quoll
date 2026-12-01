# Publishing a release

Work a `release` ticket with the person. A release without source changes needs no source pull request and no independent release reviewer. For Claude Code, use [the Claude Code permissions guidance](claude/permissions.md) for the exact local approval batch; no executor or custom hook is needed. For other agents, the person configures equivalent exact-command permissions in that harness; this workflow does not prescribe its settings files, and role prompts grant no permissions.

## Select, inspect, and approve

1. Confirm that all source changes are merged. Select the package scope and shared semantic version from the issue and workspace decisions, then select ordered per-package release commits. A shared semantic version need not share one Git commit. Dependencies must have real release commits, annotated tags and verified content digests before a dependent writes its release locks; the dependent's lock-update commit is its own release commit and is tagged only afterward. The current order is base first, then full, then language and canonical in dependency order, with independently publishable std placed where its dependency constraints require. Set the Git remote, GitHub repository and release issue:
   ```sh
   remote=origin
   repository=rete-labs/quoll
   issue='<release-issue-number>'
   ```
2. For each selected package, set its repository-relative package path, canonical semantic version and exact package release commit, then derive its literal tag and package-version title:
   ```sh
   package=language
   version=v0.4.0
   release_commit='<exact-package-release-or-lock-update-commit>'
   tag="$package/$version"
   title="${package##*/} $version"
   paragraph='<one plain-text paragraph of semantic package changes>'
   ```
   Never reuse one `release_commit` for every package. For a dependent, this value is the real commit containing its complete release locks, observed after that lock-update commit is created. Write its `paragraph` as exactly one plain-text paragraph of semantic package changes: no title duplication, commit list, Markdown structure, links, cross-references or coordination metadata. Do not create a notes file or release TOML. After package selection, set `latest_tag="language/$version"` from the shared version; every stable coordinated release marks this language tag's host release Latest after all packages verify, while a prerelease has no Latest write and preserves the existing stable Latest state.
3. Preflight local CLI compatibility from the selected checkout before drafting the write batch:
   ```sh
   git --version
   gh --version
   gh repo view --json nameWithOwner
   gh release create --help
   gh release edit --help
   gh release list --help
   gh issue close --help
   gh api --help
   ```
   Run `gh repo view` without `--repo`, `-R` or another repository override so it resolves the repository exactly as host-release creation will; its `nameWithOwner` must equal the selected `repository`, and a mismatch stops the release before any write. Confirm that the installed versions support every planned command and every complete flag combination, not only each flag alone. In particular, `--notes-from-tag` reads the local annotated tag and supports no `--repo` or `-R` override; inspect the fully literal commands for this and other joint-option restrictions again before presenting the approval batch. Milestone operations use `gh api`; do not assume that a `gh milestone` command exists.
4. Read the selected manifests' `dependencies` and order dependencies before dependents. At-head workspace locks may omit substituted members during development, but a published dependent's release commit must contain its complete direct-and-transitive real dependency graph. Inspect every package's existing local tag, remote tag and host release before creating anything:
   ```sh
   git tag --list "$tag"
   git ls-remote --tags "$remote" "refs/tags/$tag" "refs/tags/$tag^{}"
   gh release view "$tag" --repo "$repository" --json tagName,targetCommitish,name,body,isPrerelease,isDraft
   ```
   A not-found result is expected for a new piece. If the remote tag exists but the local tag does not, fetch exactly that tag into the same local ref, without force or unrelated tags:
   ```sh
   git fetch --no-tags "$remote" "refs/tags/$tag:refs/tags/$tag"
   ```
   For every existing local tag, including one just fetched, use `git show --no-patch "$tag"` to inspect its type, full target and complete message, and `git rev-parse "$tag" "$tag^{}"` to read its object and peeled IDs. Compare every existing piece with the intended annotated tag, full package release commit, paragraph, title and prerelease state; an existing host release must also have `isDraft` equal to false. Compare local and remote tag object IDs and peeled commits so that a different remote object stops the release even when a local tag already exists. Skip only exact matches; any mismatch stops for the person. Except for the separately approved Latest metadata action below, never move, edit, delete, overwrite or automatically repair existing state.
5. Verify each dependency's real released state before writing a dependent lock, and verify the completed lock again at the dependent release commit before its tag or push. Read the lock from that exact commit, peel every dependency tag and check ancestry:
   ```sh
   git show "$release_commit:$package/package.lock.quoll.toml"
   git rev-parse "$dependency_tag^{}"
   git merge-base --is-ancestor "$dependency_release_commit" "$release_commit"
   ```
   If the dependent lock-update commit does not exist yet, perform the lock-content checks on its proposed content before committing and repeat them with `git show` immediately after committing; a not-yet-created commit is not a reason to omit either check. Every lock entry must carry the canonical package identity and version, exact content hash and source locator, full commit and release tag. Each source commit must equal the corresponding dependency tag's peeled real release commit, that commit must be an ancestor of the dependent release commit, and the content hash must equal an independent recomputation from the dependency package tree at that release commit. No source may name the dependent release commit containing that lock, and no empty placeholder, fabricated commit, missing tag or selector-only state is valid. Base and other dependency-free packages retain an empty dependency list. Any mismatch stops before the dependent tag or push.
   Inspect the current Latest projection and the host's canonical Latest endpoint:
   ```sh
   gh release list --repo "$repository" --limit 100 --json tagName,isLatest
   gh api "repos/$repository/releases/latest"
   ```
   A not-found Latest endpoint is expected where no stable release exists. For a stable version, record the Latest action as completed only when the exact new language host release already stands and `latest_tag` is Latest; another Latest tag leaves the action missing, while any conflicting state involving a missing or mismatched language release stops for the person. For a prerelease, draft no Latest edit and retain the inspected stable release-list and endpoint state for the preservation check after publication.
6. Inspect the release issue and its milestone. Read the milestone number from the issue and query its current state and open-issue count:
   ```sh
   gh issue view "$issue" --repo "$repository" --json number,state,title,milestone
   gh api "repos/$repository/milestones/$milestone"
   ```
   The milestone is closed only after the release issue and every other issue in it are closed. An absent milestone needs no closure action.
7. In the ticket's working directory, write `actions.md`: every write action by a stable name, its fully literal command, and its status as missing, completed, mismatched, failed, or unknown after interruption. Include each dependent lock update and commit as a separate ordered action before that package's tag action. Derive missing actions from the inspection above. Record read-only verification separately; it does not depend on write approval.
8. Draft the package write commands in dependency order, followed by the Latest and closure commands, using the forms below with every placeholder replaced by its approved literal value. The lock-update and commit form applies only to a dependent after every dependency's real release commit, annotated tag and content digest have been verified:
   ```sh
   git add -- '<package>/package.lock.quoll.toml'
   git commit -m '<approved-release-lock-commit-message>' -- '<package>/package.lock.quoll.toml'
   git rev-parse HEAD
   git tag -a --cleanup=verbatim -m '<paragraph>' '<tag>' '<release_commit>'
   git push '<remote>' 'refs/tags/<tag>'
   gh release create '<tag>' --verify-tag --target '<release_commit>' --title '<title>' --notes-from-tag
   gh release edit '<latest_tag>' --repo '<repository>' --latest
   gh issue close '<issue>' --repo '<repository>'
   gh api --method PATCH 'repos/<repository>/milestones/<milestone>' -f state=closed
   ```
   After each lock-update commit, observe its actual full commit ID with `git rev-parse HEAD`, set that package's `release_commit` to it, and use only that exact ID in its tag, push and host-release commands. Do not guess a commit hash or tag the preceding at-head commit. If observing the commit changes a downstream literal command, draft its new exact rule and obtain approval before running it. Add `--prerelease` to a host-release creation command only when the canonical version has a prerelease suffix. Draft the Latest edit only for a stable version; a prerelease has no Latest write because the host does not allow prereleases to be Latest. Add no Latest option or other metadata to creation: the separately approved stable-release Latest edit is the only Latest write and runs only after every package verifies. Do not execute the Latest or closure commands at this stage; their conditions are checked below.
9. For Claude Code, draft one exact local allow rule for each literal write command as `Bash(<literal-command>)`, with no wildcard. Show the person the exact ordered per-package release commits, including dependent lock-update commits, every literal tag and title, every complete paragraph, the ordered write commands, and the corresponding rule batch. The person reviews and merges the batch into `.claude/settings.local.json` in the editor, preserving existing entries, and saves it. Applying the batch is the explicit approval; the agent does not edit the protected settings file in auto mode. Before any push, the person must have approved the exact ordered release commits, tags and paragraphs. Under another harness, the person applies the equivalent reviewed commands through that harness's own permission mechanism.
10. Execute each command exactly as approved: no variables, changed quoting, added flags, or substituted parameters. A `*` anywhere in a rule is a wildcard, even inside shell quotes, so a command containing one must be rewritten without it or left to the ordinary approval path. Any changed command requires a new exact rule. Deny and ask rules still take precedence, and no approval is cached across a different command.

## Publish and record

Work through the packages in dependency order, creating only missing pieces.

1. Confirm that the exact command is marked missing in `actions.md`, run it, and record its result. Never run an action already completed or one whose current state mismatches the approved target.
2. For a dependent, write its complete real lock entries only after every dependency has a verified release commit, annotated tag and content digest. Run the preflight lock-content checks, create the approved lock-update commit, observe its exact full ID and repeat the lock-content, ancestry and no-self-reference checks at that commit. Only then create its local annotated tag with the approved paragraph and package release commit. Base and other dependency-free packages need no lock-update commit. Create a local annotated tag only when no exact remote tag already stands; reuse an exact fetched tag rather than recreating it. Push a missing remote tag exactly, without force, and create a missing host release from the tag. Dependencies publish before dependents. The approved literal commands above are the only write forms used.
3. After each command, update its status and the observed result in `actions.md`. Record each observed release commit and use it to inspect the dependent lock and exact tag target. A failed or interrupted command is not assumed to have had no effect: mark it failed or unknown, stop the sequence, and reinspect before doing anything else.
4. If the classifier is unavailable for an unapproved write, that write remains unexecuted. Stop and present the consolidated exact-rule batch or one retry point; do not retry each subaction into repeated stalls. An explicit denial stops the affected action: do not rename, rewrite, or reach it by another route.
5. On retry, repeat every inspection and update `actions.md` with completed and missing pieces. Reinspect each release commit's lock content and every tag's peeled target, paragraph and content digest. Exact existing pieces stand and may be skipped only after equality; any mismatch stops for the person before any write. Run only missing commands whose unchanged exact rules remain in local settings. If the intended action changed, draft its new rule and obtain another batch approval. Remove the task's exact rules from local settings when the release is complete; the person applies that cleanup.

## Verify and close

1. Verify each remote tag object and its peeled full package release commit:
   ```sh
   git ls-remote --tags "$remote" "refs/tags/$tag" "refs/tags/$tag^{}"
   ```
   Compare the tag object with `git rev-parse "$tag"` and the peeled ref with the approved package release commit. Confirm that release commits and tags follow dependency order and that shared versions do not collapse them into one commit.
2. Verify every published dependent lock independently from its exact release commit. Repeat the lock-content, full direct-and-transitive graph, commit/tag/hash equality, dependency ancestry and no-self-reference checks from step 5. Every dependency source must identify an earlier real release commit/tag/digest; no source may identify the containing dependent release commit. Verify dependency-free package locks are empty. Any missing, extra, stale, placeholder or self-referential entry stops the sequence for the person.
3. Verify each host release:
   ```sh
   gh release view "$tag" --repo "$repository" --json tagName,targetCommitish,name,body,isPrerelease,isDraft
   ```
   Check the literal tag, full package release target, title and body against the approved values; `isPrerelease` must reflect only the version's prerelease suffix, and `isDraft` must be false.
4. Only after every package verifies, reinspect the current Latest state. For a stable version, if the exact new language host release is not Latest, run the approved literal `gh release edit ... --latest` command; if it is already Latest, record the action as completed and run no edit. This action changes Latest metadata alone, never the approved tag, target, title, paragraph or prerelease state. For a prerelease, run no Latest edit. Verify both the visible marker and the canonical endpoint independently:
   ```sh
   gh release list --repo "$repository" --limit 100 --json tagName,isLatest
   gh api "repos/$repository/releases/latest"
   ```
   For a stable version, the release list must show `isLatest` true for `latest_tag` and false for every other release, and the endpoint's `tag_name` must equal `latest_tag`; its release name, full target and other content must still match the verified language host release. For a prerelease, the release list must show `isLatest` false for `latest_tag`, and the release-list Latest value and endpoint must identify the same stable state recorded before publication, with a not-found endpoint still standing where no stable release exists. Any mismatch stops the sequence for the person before issue closure.
5. Only after every package and the Latest projection verify, run the approved literal issue-closure command. Verify that the issue is closed and inspect the milestone again:
   ```sh
   gh issue view "$issue" --repo "$repository" --json number,state,milestone
   gh api "repos/$repository/milestones/$milestone"
   ```
6. Close the milestone only when its current `open_issues` is zero and its state is open. Run the approved literal `gh api --method PATCH ... -f state=closed` command, then query the milestone again and record `state=closed`. If issues remain open, leave the milestone open and stop for the person.
7. Record every completed and remaining action in `actions.md`, perform the final read-only verification independently of the now-finished write approvals, including all lock/ancestry/no-self-reference checks and both Latest reads, and ask the person to remove the task's exact local rules.
