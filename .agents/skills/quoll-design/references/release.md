# Publishing a release

Work a `release` ticket with the person. A release without source changes needs no source pull request and no independent release reviewer. For Claude Code, use [the Claude Code permissions guidance](claude/permissions.md) for standing rules and exact local approval; no executor, custom hook, release engine or automatic state repair is needed. For other agents, the person configures equivalent exact-command permissions in that harness; this workflow does not prescribe its settings files, and role prompts grant no permissions.

## Select, inspect, and prepare

1. Confirm that all source changes are merged. Select the package scope and shared semantic version from the issue and workspace decisions, then select ordered per-package release commits. A shared semantic version need not share one Git commit. Dependencies must have real release commits, local annotated tags and verified content digests before a dependent writes its release locks; their remote publication is not a prerequisite to local dependent preparation. The dependent's lock-update commit is its own release commit and is tagged only afterward. The current order is base first, then full, then language and canonical in dependency order, with independently publishable std placed where its dependency constraints require. Set the Git remote, GitHub repository and release issue:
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
3. Before local preparation, run all four unit-test suites through the documented discovery command and the full integrated workspace check as release gates:
   ```sh
   python3 -I -m unittest discover -s .agents/skills/quoll-design/tests -p 'test_*.py'
   python3 -I .agents/skills/quoll-design/scripts/check_package.py --workspace .
   ```
   At-head workspace substitution permits `main` to retain release locks without changing local development behavior. Any source defect or failed gate stops publication; a source defect receives its own write ticket. Preflight local CLI compatibility from the selected checkout before drafting the write batch:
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
   Run `gh repo view` without `--repo`, `-R` or another repository override so it resolves the repository exactly as host-release creation will; its `nameWithOwner` must equal the selected `repository`, and a mismatch stops the release before any write. Confirm that the installed versions support every planned command, actual JSON field and complete flag combination, not only each flag alone. Use the actual read-only JSON queries below as field probes and inspect the complete write flag combinations in CLI help without executing a write as a probe. In particular, use `gh release list --json tagName,isLatest` for the Latest marker rather than asking `gh release view` for an unsupported field. `--notes-from-tag` reads the local annotated tag and supports no `--repo` or `-R` override; inspect the fully literal commands for this and other joint-option restrictions again before presenting the approval batch. Probe any optional host helper independently, preserve its unavailable-command diagnostic and stderr, and never turn failure into success or make an optional helper mandatory. Missing required tools or unsupported required fields or flag combinations stop before writes. Milestone operations use `gh api`; do not assume that a `gh milestone` command exists.
4. Read the selected manifests' `dependencies` and order dependencies before dependents. At-head workspace locks may omit substituted members during development, but a published dependent's release commit must contain its complete direct-and-transitive real dependency graph. Inspect remote `main` and record its exact pre-release commit as `main_base`; the approved local release head must descend from it. Inspect every package's existing local tag, remote tag and host release before creating anything:
   ```sh
   git ls-remote "$remote" refs/heads/main
   git tag --list "$tag"
   git ls-remote --tags "$remote" "refs/tags/$tag" "refs/tags/$tag^{}"
   gh release view "$tag" --repo "$repository" --json tagName,targetCommitish,name,body,isPrerelease,isDraft
   ```
   A not-found result is expected for a new piece. If the remote tag exists but the local tag does not, fetch exactly that tag into the same local ref, without force or unrelated tags:
   ```sh
   git fetch --no-tags "$remote" "refs/tags/$tag:refs/tags/$tag"
   ```
   For every existing local tag, including one just fetched, use `git show --no-patch "$tag"` to inspect its type, full target and complete message, and `git rev-parse "$tag" "$tag^{}"` to read its object and peeled IDs. Compare every existing piece with the intended annotated tag, full package release commit, paragraph, title and prerelease state; an existing host release must also have `isDraft` equal to false. Compare local and remote tag object IDs and peeled commits so that a different remote object stops the release even when a local tag already exists. Skip only exact matches; any mismatch stops for the person. Except for the separately approved Latest metadata action below, never move, edit, delete, overwrite or automatically repair existing state.
5. Verify each dependency's real local release state before writing a dependent lock, and verify the completed lock again at the dependent release commit before its local tag or any push. Read the lock from that exact commit, peel every dependency tag and check ancestry:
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
7. In the ticket's working directory, maintain `actions.md`: every write action by a stable name, its fully literal command once its real inputs are known, and its status as missing, completed, mismatched, failed, or unknown after interruption. Include each dependent lock update and commit as a separate ordered local action before that package's local tag action, and every remote action in its later execution order. Derive missing actions from the inspection above. Record read-only verification separately; it does not depend on write approval.
8. Prepare every package locally in dependency order and complete all local writes before any remote publication. For each dependent, write its complete real lock entries only after every dependency has a verified real release commit, local annotated tag and content digest. Run the preflight lock-content checks, create the lock-update commit, observe its exact full ID and repeat the lock-content, ancestry and no-self-reference checks at that commit. Only then create its local annotated tag with the approved paragraph and package release commit. Base and other dependency-free packages need no lock-update commit. Use these local forms under the applicable standing rules or ordinary approval path:
   ```sh
   git add -- '<package>/package.lock.quoll.toml'
   git commit -m '<approved-release-lock-commit-message>' -- '<package>/package.lock.quoll.toml'
   git rev-parse HEAD
   git tag -a --cleanup=verbatim -m '<paragraph>' '<tag>' '<release_commit>'
   ```
   After each lock-update commit, observe its actual full commit ID with `git rev-parse HEAD`, set that package's `release_commit` to it, and use only that exact ID in its local tag, remote push and host-release commands. Never guess a commit hash, tag a moving HEAD, or move, edit, delete or overwrite an existing tag. Reuse an exact fetched or existing local tag rather than recreating it. Record every local action and observed result in `actions.md`.
   After all release locks are present, repeat the complete lock verification and both release gates from step 3. Verify every local annotated tag's type, full target and exact paragraph. Set `release_head` to the observed exact local commit containing every selected package release commit and all release locks, and confirm that `main_base` is its ancestor. No remote write starts until every dependent release commit, complete lock graph, content digest and local annotated tag has verified.
9. After local preparation supplies every real release commit ID and the exact `release_head`, draft one final remote-approval batch in execution order: every uncovered remote tag push and host-release creation in dependency order, the conditional stable Latest edit, the exact non-forced `main` push, and the conditional closure commands. Use these forms with every placeholder replaced by its approved literal value:
   ```sh
   git push '<remote>' 'refs/tags/<tag>'
   gh release create '<tag>' --verify-tag --target '<release_commit>' --title '<title>' --notes-from-tag
   gh release edit '<latest_tag>' --repo '<repository>' --latest
   git push '<remote>' '<release_head>:refs/heads/main'
   gh issue close '<issue>' --repo '<repository>'
   gh api --method PATCH 'repos/<repository>/milestones/<milestone>' -f state=closed
   ```
   Add `--prerelease` to a host-release creation command only when the canonical version has a prerelease suffix. Draft the Latest edit only for a stable version; a prerelease has no Latest write because the host does not allow prereleases to be Latest. Add no Latest option or other metadata to creation: after stable host-release creation, expect that the host may select another package as Latest automatically, do not rely on that selection, and use only the separately approved post-verification language Latest edit. Draft no closure command for an absent milestone. Conditional actions remain in the approved plan but execute only when their documented conditions hold.
10. For Claude Code, inspect the applicable global, project and local rules and their effective result before drafting the batch. Show the person the complete ordered command plan, including completed local preparation and remaining remote writes, the exact ordered per-package release commits and final `release_head`, every literal tag and title, every complete paragraph, and the corresponding rules. Add task-local exact `Bash(<literal-command>)` rules only for uncovered representable writes, with no wildcard; commands already covered by standing rules run unchanged without duplicate task-local entries. The person reviews and merges the batch into `.claude/settings.local.json` in the editor, preserving existing entries, and saves it. Applying the batch is the explicit approval; the agent does not edit the protected settings file in auto mode. Before any push, the person must have approved the exact ordered release commits, final main head, tags and paragraphs. Under another harness, the person applies the equivalent reviewed commands through that harness's own permission mechanism.
    An unrepresentable command retains its valid spelling and follows the ordinary classifier/prompt path at its ordered point. If that path is unavailable, the person may run the reviewed literal command outside the agent and supply its observed result for `actions.md`. Never broaden a rule, substitute a command, or distort a Conventional Commit message to fit settings syntax. A `*` anywhere in a rule is a wildcard, even inside shell quotes, so a command containing one is not an exact rule. Any changed command requires a new exact rule. Deny and ask rules still take precedence, and no approval is cached across a different command.

## Publish remotely

Work through the packages in dependency order, creating only missing remote pieces after all local preparation and the final approval batch are complete.

1. Confirm that the exact command is marked missing in `actions.md`, run it exactly as approved with no variables, changed quoting, added flags or substituted parameters, and record its result. Never run an action already completed or one whose current state mismatches the approved target.
2. Push a missing remote tag exactly, without force, and create a missing host release from the local annotated tag. Dependencies publish remotely before dependents, although their remote publication was not a prerequisite to the completed local preparation. Create no local tag or lock commit during remote publication. Exact existing pieces stand and may be skipped only after equality; any mismatch stops for the person. The approved literal local and remote commands above are the only write forms used.
3. After each command, update its status and the observed result in `actions.md`. Record each observed release commit and use it to inspect the dependent lock and exact tag target. A failed or interrupted command is not assumed to have had no effect: mark it failed or unknown, stop the sequence, and reinspect before doing anything else.
4. If the approval classifier is unavailable for an unapproved write, that write remains unexecuted. Stop and present the consolidated uncovered exact-rule batch or one retry point; do not retry each subaction into repeated stalls. Where the ordinary path is unavailable, use only the person-run reviewed-literal route above. An explicit denial stops the affected action: do not rename, rewrite, or reach it by another route.
5. On interruption or retry, repeat every inspection of local and remote state and update `actions.md` with completed and missing pieces. Reinspect each release commit's lock content, every local and remote tag's peeled target and paragraph, every content digest, and every host release. Exact existing pieces stand and may be skipped only after equality; any mismatch stops for the person before any write. Run only exact missing actions whose approval remains valid. If exact source state changes, repeat the affected local preparation and release gates and redraft affected actions from the new real IDs instead of reusing stale commands; never move an existing tag, and obtain another approval for every changed command.

## Verify, publish main, and close

1. Verify each remote tag object and its peeled full package release commit:
   ```sh
   git ls-remote --tags "$remote" "refs/tags/$tag" "refs/tags/$tag^{}"
   ```
   Compare the tag object with `git rev-parse "$tag"` and the peeled ref with the approved package release commit. Confirm that release commits and tags follow dependency order and that shared versions do not collapse them into one commit.
2. Verify every published dependent lock independently from its exact release commit. Repeat the lock-content, full direct-and-transitive graph, commit/tag/hash equality, dependency ancestry and no-self-reference checks from preparation step 5. Every dependency source must identify an earlier real release commit/tag/digest; no source may identify the containing dependent release commit. Verify dependency-free package locks are empty. Any missing, extra, stale, placeholder or self-referential entry stops the sequence for the person.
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
   For a stable version, the release list must show `isLatest` true for `latest_tag` and false for every other release, and the endpoint's `tag_name` must equal `latest_tag`; its release name, full target and other content must still match the verified language host release. For a prerelease, the release list must show `isLatest` false for `latest_tag`, and the release-list Latest value and endpoint must identify the same stable state recorded before publication, with a not-found endpoint still standing where no stable release exists. Any mismatch stops the sequence for the person before main publication or issue closure.
5. Only after every remote tag, host release, dependent lock and the final language-Latest projection verify, publish the approved release head to `main`, before release-issue closure. Reinspect remote `main` read-only immediately before its publication:
   ```sh
   git fetch --no-tags "$remote" refs/heads/main
   git rev-parse FETCH_HEAD
   git merge-base --is-ancestor "$release_head" FETCH_HEAD
   git merge-base --is-ancestor "$main_base" "$release_head"
   ```
   If remote `main` already contains the exact approved `release_head`, record the main action completed without a push. Otherwise, if the observed remote `main` still equals `main_base` and `main_base` is an ancestor of the approved local `release_head`, run the approved literal non-forced `git push '<remote>' '<release_head>:refs/heads/main'` command and verify that remote `main` then equals `release_head`. Every other divergence is a workflow fault: stop for the person before the main push or any reconciliation. The agent may inspect and propose a resolution, such as merging remote `main` into the local release head without rebase, reset, force or tag movement, preserving release locks and rerunning both release gates, but must not apply that or any other reconciliation without the person's explicit approval. An approved reconciliation yielding a new commit requires a replacement exact non-forced main-push approval. A source defect or failed check stops publication, and a source defect is fixed through its own write ticket. Until main publication, tags may make their exact targets public without making those commits ancestors of `main`; a failed package publication therefore leaves `main` without the new release locks.
6. Only after every package, the Latest projection and main publication verify, run the approved literal issue-closure command. Verify that the issue is closed and inspect the milestone again:
   ```sh
   gh issue view "$issue" --repo "$repository" --json number,state,milestone
   gh api "repos/$repository/milestones/$milestone"
   ```
7. Close the milestone only when its current `open_issues` is zero and its state is open. Run the approved literal `gh api --method PATCH ... -f state=closed` command, then query the milestone again and record `state=closed`. If issues remain open, leave the milestone open and stop for the person.
8. Record every completed and remaining action in `actions.md`, perform the final read-only verification independently of the now-finished write approvals, including all lock/ancestry/no-self-reference checks, remote main and both Latest reads. Have the person remove the current task's and every superseded task-local approval batch while preserving standing rules and unrelated local entries. Verify that the final repository worktree is clean apart from ignored ticket-local working evidence.
