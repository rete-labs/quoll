+++
kind = "consumer"
prelude = []
implements = ["default", "profile_base.integration.references", "profile_base.integration.structure", "profile_base.integration.packages", "profile_full.intent", "profile_full.design", "profile_full.publication", "profile_full.naming", "profile_full.composition"]
[exposes]
default = "default"
layout = "layout.default"
grammar = "grammar.default"
"grammar.alignment" = "grammar.alignment"
+++
The Quoll implementation: where each thing of a [package] or [workspace] is written and at which [place], the [canonical sight] and [reference] rules, publication and [canonical resolution], the checks joining [layout.source file]s and [grammar.construct]s to consumer meaning, every [problem] at its [place], and the public semantic [pair]s implementing [profile_base.integration.references], [profile_base.integration.structure], [profile_base.integration.packages], [profile_full.intent], [profile_full.design], [profile_full.publication], [profile_full.naming] and [profile_full.composition].

## Structure

```
  place    where something stands in a [layout.package] or [layout.workspace]: a file, by its
           [layout.path] and name and, where written within the file, its opening line; or, where it
           stands in no file, a directory by its [layout.path]
  canonical sight        the implementation of design sight: a [module] sees its own [body] and
                         [decision]s, which no other [module] sees; the [interface]s it provides,
                         private ones included; those its parts, siblings and ancestors' siblings
                         provide, private ones aside, a part's staying hidden outside its parent;
                         every private [interface] an ancestor provides, reaching every [module]
                         below that ancestor; and each [interface] it implements
  canonical profile      the extracted, shared-version implementation supplied by this
                         [package], its [canonical sight], [reference], [layout.source file] and
                         [grammar.construct] mappings together implementing the provider contracts
                         declared in its [grammar.front]; co-located Quoll statements use it
                         without a target-specific dialect, and no native profile inherits its
                         concrete rules

  package id      the ecosystem-owned Package URL supplying
                  [profile_base.integration.packages.identity]: an unversioned `pkg:quoll` Package
                  URL with a mandatory trust domain, a user-defined hierarchical namespace and a
                  final segment supplying the [profile_base.foundation.package]'s name, stable
                  across hosting, mirror and repository moves
  canonical version      the ecosystem-owned identifier supplying
                         [profile_base.integration.packages.version]: the semantic tag of
                         a [profile_full.publication.release evidence] alone determines its
                         [canonical version]; a development request for a branch or commit derives a
                         pseudo-version from the nearest valid ancestor [grammar.release tag], using
                         no-base `v0.0.0-<timestamp>-<revision>`, prerelease-base
                         `vX.Y.Z-pre.0.<timestamp>-<revision>` or stable-base
                         `vX.Y.(Z+1)-0.<timestamp>-<revision>` form as that ancestor requires; the
                         base tag, UTC `yyyymmddhhmmss` timestamp and revision of 12 lowercase
                         hexadecimal characters are validated against Git history,
                         semantic-version precedence orders the snapshot against its base and other
                         snapshots, and its selected commit and [layout.content hash] fix exact
                         content; a copied tree takes a selected [canonical version] from its
                         recorded [grammar.release tag] or development selection where one exists
  package source  where a [profile_full.publication.source locator] is written: a
                  [grammar.source locator] in a source table of the [grammar.lock], its [place]
                  where written, together with that table's full commit; it names a Git repository,
                  the [layout.package] path within it and a requested version or committish, that
                  path forming part of the source location and tag prefix for a
                  [profile_full.publication.release evidence], so moving it changes location rather
                  than [package id]
  distribution    the [profile_full.publication.distribution evidence]: source is fetched directly
                  as written from Git through a [package source], with no publication transformation
                  or mandatory registry; the selected full commit and [package hash] verify the
                  delivered [layout.package] independently of a mutable tag or host, and every
                  mirror or cache must deliver that same digest
  release  the [profile_full.publication.release evidence]: its selected tag is the canonical
           spelling of its semantic [release] [canonical version], stable or prerelease, at the
           repository root alone and below it prefixed by the [package source]'s
           [profile_base.foundation.package] path and `/`; a root tag coordinates no below-root
           [profile_base.foundation.package]; coordinated [release]s may declare member
           [canonical version]s before their tags exist, explicit
           [profile_full.publication.workspace evidence] substitution checking them at head; members
           may share one semantic [canonical version] without sharing one Git commit, and each
           dependency is finalized and tagged before its dependents; after every dependency has a
           real [release] commit, tag and content digest, the dependent's [release] commit writes
           its full [layout.lock] entry and is then tagged, with no [layout.lock] source naming the
           commit containing that [layout.lock] and no placeholder admitted; already published
           [profile_base.foundation.package]s remain valid after interruption and the remainder is
           retryable
  canonical resolution   the exact selection supplying
                         [profile_base.integration.packages.state]: all [grammar.selector]s within
                         one major are intersected, partial [grammar.selector]s match stable
                         [release]s alone, every prerelease or development [canonical version] is
                         exact, the newest satisfying stable [release] is preferred with
                         backtracking on conflicts, disjoint requirements fail and incompatible
                         majors may coexist; it records the selected versioned [package id], each
                         [package source], the matched literal tag of a [release], full Git commit
                         and [package hash], a development selection instead carrying its requested
                         branch or commit and pseudo-version with no tag; that versioned identity,
                         source, commit and hash together form the exact
                         [profile_base.foundation.reference] designating the selection, while the
                         selected [layout.package]'s [layout.source file]s are its exact
                         [profile_base.foundation.artifact]s; a changed tag or delivered content
                         fails verification rather than replacing the selection; the unversioned
                         Package URL leaf is the default local name, with explicit file-local
                         spellings distinguishing collisions or simultaneously visible
                         [canonical version]s
  canonical public unit  the exact reading evidence of a [profile_full.publication.exposure]: the
                         identified [layout.source file] writing the exposed
                         [profile_full.design.interface], with exact content and a locator traceable
                         to the selected [canonical resolution], its own [grammar.front] and
                         representation declarations preserved

  package  where a [profile_base.foundation.package] is written: a [layout.package], its [place] its
           [layout.manifest]; its [package id] the [grammar.manifest]'s `id`, however its top
           directory is named, and its name that [profile_base.integration.packages.identity]'s
           final segment; its [profile_full.publication.edition identity] the language
           [profile_base.foundation.package] at the [canonical version] named by the
           [grammar.manifest]'s `edition`, identified by its [package id] and exact
           [canonical resolution]; its [profile_base.foundation.dependency] declarations the
           [grammar.manifest]'s `dependencies`, each a [profile_base.integration.packages.selector];
           and its selected [canonical version] and exact source the [release] or
           [canonical resolution] selecting it
  workspace       where a [profile_full.publication.workspace evidence] is written: a
                  [layout.workspace], its [place] its [layout.workspace manifest]; its own
                  [profile_full.publication.edition identity] the language [package] at the
                  [canonical version] the [grammar.workspace manifest] names, identified by its
                  [package id] and exact [canonical resolution] and fixing only the [workspace]'s
                  own files; its member [package]s those declared at the workspace-relative
                  [layout.path]s in `packages`, each identified by the [package id] in its own
                  [grammar.manifest] and naming its own mandatory edition and inheriting none; and
                  its [profile_full.intent.decision collection] the owner-scoped collection of
                  [profile_full.intent.decision entry]s in its optional
                  [layout.workspace decisions], none where absent, the [workspace] being no
                  [profile_base.foundation.unit], bearing no identity and giving no member [module]
                  sight
  module   where a [profile_base.integration.structure.module mapping] is written: the root has the
           empty logical path at the [layout.package]'s top, with its identity, name, purpose and
           boundary supplied by the [layout.manifest], its name the [package]'s and its [place] the
           [layout.manifest]; it needs no [layout.header], [layout.private header], [layout.body] or
           [layout.decisions]; each other [module] has exactly one logical-path key in the
           [grammar.modules]' `modules` table and stands at the exact physical directory that key's
           value selects, one step below its logical parent, its name the logical path's last step
           and its [place] where that mapping is written; physical ancestors and directory nesting
           supply no semantic [module], parent, identity or public path; a non-root [module]'s
           purpose and secret, where a real artifact states them, are its [layout.body]'s
           [grammar.lead] or, with no [layout.body], the [grammar.lead] of its default
           [layout.header] or, with no such [layout.header], the named [layout.header] or
           [layout.private header] whose [grammar.front] bears `"module lead" = true`, with no
           artifact synthesized to supply them
  interface       where a [profile_full.design.interface] is written: a [layout.header] or
                  [layout.private header], its [place], in the providing [module]'s mapped
                  directory; its name the file's [layout.stem], private where the [layout.header] is
                  private, its kind the [grammar.front]'s `consumer` or `provider` string, its
                  implementation declared by an `implements` entry resolving to that declaring
                  [interface] where present, and its offer the [grammar.lead]; the other
                  [interface]s it implements and includes those named by the [grammar.front]'s
                  `implements` and `includes`; and its [item]s those of its [grammar.view]s together
                  with each included [interface]'s, all direct, inclusion creating no nested
                  [interface] path or [profile_full.publication.exposure]; a root providing no
                  [interface] has no implementation obligation
  default interface      where a [profile_full.design.default interface evidence] is written: the
                         [layout.header] in its [module]'s mapped directory whose [layout.stem] is
                         that [module]'s logical name, the root's named as the [package]
  item     where a [profile_base.foundation.item] is written through
           [profile_base.integration.structure.item mapping]: a [grammar.item] of a [grammar.view]
           in a [layout.source file] writing a [profile_full.design.interface] or
           [profile_full.design.body], its [place] where written and its name and statement the
           grammar [grammar.item]'s; its rich [profile_full.design.view occurrence] the grammar
           [grammar.view]'s, its [profile_full.design.label occurrence]s the grammar
           [grammar.label]s ending it, and, where the [grammar.view] is `Structure`, `Flow` or
           `Rules`, its [profile_full.design.item qualifier] [profile_full.design.defining] under
           `defines:`, [profile_full.design.requiring] under `requires:`, [profile_full.design.open]
           under `open:`, or [profile_full.design.implementing] where it is closed and unmarked; an
           [profile_full.design.opaque view] supplies no standard
           [profile_full.design.item qualifier]
  body     where a [profile_full.design.body] is written: the [layout.body] in its [module]'s mapped
           directory, its [place], its [item]s those of its [grammar.view]s; the [interface]s its
           [module] implements through this [body] being exactly those named by its
           [grammar.front]'s `implements`, the reserved `default` included where that relation
           exists; neither the [layout.body]'s existence nor a [default interface]'s filename
           supplies that relation, and where the mapped directory holds no [layout.body] file there
           is no body-supplied implementation
  pair     where a [profile_full.design.pair evidence] is written: a [grammar.item] of a
           [layout.body] or public [layout.header] under an `implements` [grammar.opener], its
           [place] where written, carrying out the same-named [item] of the [interface] named by
           that [grammar.opener]'s [relation name]
  decision        where a [profile_full.intent.decision entry] is written: a [grammar.entry] of the
                  [layout.decisions] in its [module]'s directory, its [place] where written, ID and
                  statement the [grammar.entry]'s and its choice the text after its ID; each
                  [profile_full.intent.field occurrence] the lines under that field's word; where
                  active, optional `*Stated by*` comes first and its [grammar.reference]s name
                  enacting [item]s, [interface]s or other [profile_base.foundation.unit]s, absence
                  leaving enactment to the current unit's structure, native code included; its
                  [profile_full.design.label occurrence]s the [grammar.label]s ending it
  workspace decision     where one of a [workspace]'s [profile_full.intent.decision entry]s is
                         written: a [grammar.entry] of the [layout.workspace decisions], its
                         [place] where written and its ID, statement, fields and [grammar.label]s
                         read as [decision] has them; an active one carries rationale directly
                         with no `*Stated by*`, the [workspace]'s own structure enacting it; it
                         may name member [package]s and targets of their root-reachable
                         [canonical exposure]s directly or through an [alias], and no member
                         [module] sees it
  canonical exposure     where a [profile_full.publication.exposure] is written: one mapping of a
                         [grammar.front]'s `exposes` table in a [layout.header] or
                         [layout.private header], its [place] where written; the [module] whose
                         directory holds that file declares it, its key a name or path there and
                         its value designating exactly one whole target [interface], never a
                         [module] or individual [item], an explicit, derived or included spelling
                         supplying notation alone; it identifies that same [interface] and every
                         [item] publicly readable through it without creating a file, unit or
                         [item]; only a chain reaching the [package] root is root-reachable and
                         external, every other being intermediate, and inclusion alone declares no
                         [canonical exposure]; a root providing no [interface] has no public
                         [canonical exposure]

  relation name   a name in an `implements` or `includes` list of a [grammar.front], or the
                  [grammar.reference] of an `implements` [grammar.opener]: no [reference], but
                  naming the [interface] the same spelling would designate in the file's context,
                  its [place] where written
  alias    a file-local name declared by one value of a [grammar.front]'s `aliases` or derived from
           one mapping of its `use`: an aliases Package URL value names a
           [profile_base.foundation.dependency], and a qualified value names a [module], [interface]
           or [item] already visible in the declaring file, a same-package internal one included or,
           in [layout.workspace decisions], a member [package] or target of its root-reachable
           [canonical exposure]s; a use key is a complete abstract prefix and each array string an
           explicit relative continuation, the final segment becoming the local name with no [alias]
           for the prefix; array order has no meaning and duplicate continuations or competing
           derived names fail; every [alias] changes spelling alone, never identity,
           [canonical sight] or public availability, declares no [canonical exposure], and is
           visible only in its declaring [layout.header], [layout.private header], [layout.body],
           [layout.decisions] or [layout.workspace decisions]; an unversioned Package URL follows
           updates and a versioned or partial-selector value distinguishes simultaneous
           [canonical version]s; its [place] where written
  edition alias   one terminal binding in the [profile_full.naming.prelude names] supplied under the
                  [profile_full.publication.edition identity] a [package] or [workspace] names,
                  carrying an opaque [profile_base.integration.references.target identity]; omitted
                  `prelude` selects every supplied binding, `prelude = []` none, and a nonempty list
                  exactly those named, unknown or duplicate names rejected; selection belongs to one
                  [layout.header], [layout.private header], [layout.body], [layout.decisions] or
                  [layout.workspace decisions] alone and is never inherited, in [package] and
                  [workspace] [layout.source file]s alike; an included spelling is reserved and
                  cannot be shadowed, an excluded one keeps ordinary local meaning, no continuation
                  follows the selected target, and the named edition's authority adds no ordinary
                  [profile_base.foundation.dependency], [canonical sight], [canonical exposure],
                  ordinary reliance or public-closure edge

  reference       where a [profile_base.foundation.reference] yielding a
                  [profile_base.integration.references.occurrence] is written: a [grammar.reference]
                  or [grammar.native reference] within an [item], a [decision], a [module]'s purpose
                  or an [interface]'s offer, its [place] where written; a [grammar.native reference]
                  creates no attachment of either kind; an ordinary bracketed [grammar.reference]'s
                  names are the bracketed name parted at each `.`; a bare same-mnemonic [decision]
                  ID instead supplies [profile_full.intent.entry reference], designating
                  [profile_full.intent.entry identity] under its
                  [profile_full.intent.decision collection]'s local visibility; an included
                  [edition alias] first segment supplies its selected target and takes precedence
                  over ordinary local lookup, an excluded one supplying no binding; a local
                  [profile_full.design.structural locator] and a package-qualified public path are
                  distinct complete designations, neither expanded into the other by removing a
                  [package] prefix, each identifying exactly one target for every reader; shortest
                  unambiguous local, default and dependency forms remain, ambiguity fails rather
                  than module-first or facade precedence selecting, and [canonical sight] authorizes
                  rather than selects; its reading context is the [module] it is said of, whose
                  [body] or [decision] holds it, or which provides its [interface], or the
                  [workspace] whose [workspace decision] holds it: ordinary unqualified [item]
                  lookup in an [interface] ranges over that [interface]'s direct [item]s alone,
                  included [item]s among them, an [item] of another [interface] requiring a path
                  through that [interface]; a [body]'s own [item]s remain bare throughout it, both
                  halves where [profile_full.design.pair evidence] joins them as one
                  [profile_base.foundation.pair]; within the [item] carrying that evidence, the
                  [interface] named by its explicit `implements` relation also supplies its direct
                  [item]s bare, while outside such an [item] every [interface] [item] needs
                  qualification; a public consumer [interface]'s paired [item] retains that owning
                  [interface]'s scope, its `implements` relation adding none of the implemented
                  provider [interface]'s [item]s bare; a [module]'s [decision] may name [item]s of
                  its [default interface] and [body] bare, both halves where
                  [profile_full.design.pair evidence] joins them as one
                  [profile_base.foundation.pair] for a [body] [item], while an [item] of every named
                  [interface] requires qualification; an unqualified name otherwise names an
                  [interface] the [module] provides, its [default interface] as `default` alone
                  rather than its borne name, another [decision] in the same
                  [profile_full.intent.decision collection] by bare ID through
                  [profile_full.intent.entry reference], or else a [module], root-provided
                  [interface] or [profile_base.foundation.dependency] by local name; after a
                  [module], a name designates an [interface] it provides, its default as `default`,
                  or an [item] of that default directly, with no continuation after [module] plus
                  `default`; `default.item`, module/exposure-collapsed `module.item` and existing
                  public collapsed forms remain explicit paths, no `module.default.item` path is
                  introduced, and direct-versus-collapsed or other ambiguity fails rather than
                  precedence selecting; where `default.item` and a module-named collapsed
                  `module.item` lawfully resolve to the same [default interface] [item], Quoll
                  source prefers the latter, both retaining identical
                  [profile_base.integration.references.target identity]; `default.item` remains
                  valid where no module-named path is available, this authoring preference being
                  neither resolver precedence nor a validity prohibition; review reports the
                  nonpreferred `default.item` as a non-error finding, visible in review output
                  without failing an ordinary non-review check; no finding applies where the
                  module-named path is unavailable, ambiguous, out of [canonical sight] or resolves
                  to another target, or where the [reference] already uses the named or a valid bare
                  form; after an [interface], a name designates one of its [item]s or the
                  implementation half of [profile_full.design.pair evidence]; an explicit or derived
                  [alias] first segment supplies its target, with no later segment after a
                  dependency, member [package], [module], [interface] or [item] [alias] except
                  root-reachable [canonical exposure]s after a [package], a [module]'s provided
                  [interface]s and exposed targets after a [module], one item after an [interface]
                  and none after an [item]; every target and continuation is already visible in the
                  declaring file, and an [alias] value or use prefix resolves by these same rules,
                  another [alias], [edition alias] or unambiguous name supplying its first segment;
                  in [layout.workspace decisions], with no bare [item] namespace, a leading
                  unversioned member [package id], full stops included, or unambiguous member leaf
                  names that member, later segments following only root-reachable
                  [canonical exposure]s; elsewhere a public path begins with the current [package]'s
                  name or an unambiguous dependency's default leaf, following only root-reachable
                  [canonical exposure]s and continuing through the exposed [interface] to its
                  [item]s, an exposed [default interface]'s [item]s available under every legal
                  path; no public path traverses private [profile_base.foundation.unit] structure
                  identified by a [profile_full.design.structural locator]

  release tag     where a [release]'s selected tag is written: the [grammar.release tag] in a source
                  table of the [grammar.lock], its [place] where written
  package hash    where a selected-tree content digest is written: the `hash` of a dependency table
                  of the [grammar.lock], its [place] where written, computed as the
                  [layout.content hash] of exactly the selected [layout.package] tree
  lock     where evidence supporting [profile_base.integration.packages.state] is written: the
           [layout.lock] beside its root [layout.manifest], its entries the [grammar.lock]'s direct
           and transitive dependencies and sources; committed for the root's own checks, it holds
           the complete selected graph and takes precedence over fresh selection until explicit
           update, except that during [workspace] development it holds no entry for a dependency
           substituted at head from a [workspace] member; every external non-workspace dependency
           remains fully locked with real commit and content evidence; ordinary standalone checking
           fails rather than changing the [lock] when [grammar.manifest]s require another graph,
           while [workspace] checking supplies the declared at-head substitution context; an
           explicit stable update re-resolves stable [grammar.selector]s and changes only the
           [lock], never advancing exact development [profile_base.integration.packages.state]; an
           explicit development-branch update resolves that branch anew and changes its
           pseudo-version and [lock]; a commit-pinned development selection changes only through an
           explicit different [grammar.selector], and editing a direct [grammar.selector]
           re-resolves the [lock]; a dependent's [release] commit fills its full graph only after
           each dependency has a real committed, tagged and digest-verified [release]
           [profile_base.integration.packages.state], and that dependent is then tagged; when the
           [package] becomes a dependency its [grammar.manifest] joins the consumer's graph, its own
           [lock] supplying [package source] hints alone while the consumer's [lock] governs
           [canonical version], full commit and [package hash]

  problem  what is wrong in a [layout.package] or [layout.workspace], whoever finds it: a
           `requires:` rule of the [module]s providing a [layout.source file], [grammar.construct]
           or [item], or of these [item]s, broken, at the [place] of each thing breaking it; what
           was written remains read as written under [grammar.slips] and
           [grammar.alignment.alignment slips], while breach of review practice is a reviewer or
           checker concern rather than this kind of problem

  implements [profile_base.integration.references]:
    occurrence        a discovered [reference], preserving its [grammar.reference] or
                      [grammar.native reference] concrete form, designation, [place] and containing
                      unit as evidence needed to revisit it
    target identity   the [profile_base.foundation.identity] attributed by
                      [profile_full.design.structural locator], public [canonical exposure] path,
                      fixed [edition alias] or [profile_base.foundation.pair] identity, with a bare
                      decision-ID designation carrying its collection-scoped
                      [profile_full.intent.entry identity]; a [profile_base.foundation.pair]'s
                      identity joins its two [item]s' identities, or is the [item]'s own where its
                      declaration and implementation coincide, and a marked native target's identity
                      is supplied by the selected native provider
    uncertain target  an [profile_base.integration.finding.uncertain] at the affected [occurrence]
                      and [place], naming the candidates left by [reference] and the unresolved
                      designation, visibility, [alias], edition or native target evidence; no
                      candidate reports that those rules establish no target within the requested
                      [profile_base.integration.references.target scope]

  implements [profile_base.integration.structure]:
    statement attachment     the association of each Quoll statement with its semantic unit
                             through the explicit [package], [workspace], [module], [interface],
                             [body], [item] and [decision] joins rather than coincident text or
                             storage
    module mapping  [module] identification and [statement attachment] from the [grammar.manifest],
                    logical-path mapping, mapped directories, [grammar.lead]s and
                    [layout.source file]s, with [interface] and [body] identifying nested units from
                    their actual files, [grammar.front]s and [grammar.view]s
    item mapping    [item] identification and statement selection from grammar [item]s and their
                    [grammar.view]s: a [layout.header]'s or [layout.private header]'s statements
                    supply [profile_base.foundation.item declaration]s, a [layout.body]'s own
                    [grammar.front]
                    and statements supply implementation choices and
                    [profile_base.foundation.item implementation]s, and a public [pair]'s statements
                    supply both where those parts coincide; [interface] kind, relations and included
                    [item]s and [body] relations remain attached through [statement attachment],
                    Quoll named statements supply [item] granularity, [decision]
                    [grammar.entry]es do not become design [item]s and no unstated local or
                    intermediate [grammar.construct] is invented
    implementation relation  each explicit [pair] under an `implements` [grammar.opener] relates the
                             carrying [item]'s
                             [profile_base.foundation.item implementation] to the same-named
                             provider [item]'s [profile_base.foundation.item declaration]; the
                             [pair]'s statements carry out that relation and are reached from the
                             implemented [item] through it, without judging legality, selection or
                             dispatch
    uncertain mapping        an [profile_base.integration.finding.uncertain] at the requested
                             [reference] or affected statement, naming an unestablished [module] or
                             [item] designation, nested unit, [statement attachment], declaration or
                             implementation selection, or [implementation relation], the candidates
                             and what remains open; no candidate reports that the supplied artifacts
                             establish that nothing answers the request

  implements [profile_base.integration.packages]:
    identity  the [package id] read from the selected [package]'s [grammar.manifest], stable
              independently of every [package source]
    version   the [canonical version] supplied by the selected [release] or [canonical resolution]
    state     the selected [layout.package]'s exact [layout.source file]s under
              [canonical resolution], each fixed by the full commit and [package hash], with the
              root's [lock] supporting rather than replacing that exact state
    selector  a [package id] with an exact stable, prerelease or development [canonical version], or
              a partial stable-release version `v<major>` or `v<major>.<minor>`; an exact [selector]
              admits exactly its [canonical version], including a prerelease or development
              pseudo-version, a partial one matches stable
              [profile_full.publication.release evidence]s alone, and a compatibility series is one
              major version while the requirement selects no
              [profile_base.integration.packages.state] by itself
    profile version    the [package id] and [canonical version] of the [canonical profile] supplying
                       the result, covering the identities and versions of whatever external
                       operational access and tools it takes to run
    uncertain package  an [profile_base.integration.finding.uncertain] at the affected
                       [grammar.manifest], [grammar.lock], [release] or source declaration, naming
                       an unestablished [identity], [version], [state] or [profile version]; a
                       [selector] selecting no [package] or yielding no established exact
                       [profile_base.foundation.reference], with every candidate [package]; or an
                       unestablished [profile_base.foundation.dependency] or its designating
                       [profile_base.foundation.reference], with what remains open; no candidate
                       reports that this profile's means establish that nothing answers the request

  implements [profile_full.intent]:
    decision entry    a [decision] or [workspace decision] discovered as a [grammar.entry],
                      preserving its concrete form, [place] and the evidence needed to revisit it,
                      one grain at either owner scope
    decision collection   the owner-scoped collection of a [module]'s or [workspace]'s
                          [decision entry]s, explicitly containing those of its optional
                          [layout.decisions] or [layout.workspace decisions], independently of the
                          artifact and storage location carrying them; it bears no
                          [profile_base.foundation.identity] and is no
                          [profile_base.foundation.unit]
    owner attachment  the explicit relation of a [decision collection] to exactly one owning
                      [module] whose mapped directory holds its [layout.decisions] or [workspace]
                      whose top holds its [layout.workspace decisions], independently of that
                      storage supplying semantic identity
    entry identity    the stable ID read from a [decision entry]'s [grammar.entry], scoped by its
                      [decision collection] and retaining its spelling across changes to the
                      carrying artifact and its location
    entry reference   a bare same-mnemonic [decision] ID discovered as a [grammar.reference] within
                      a [decision collection]: a [profile_base.foundation.reference] designating an
                      [entry identity] under that collection's local visibility alone, preserving
                      its concrete form and [place] through
                      [profile_base.integration.references.occurrence] and supplying
                      [profile_base.integration.references.target identity] or
                      [profile_base.integration.references.uncertain target]
    entry form        the active statement and fields or pointer-only form of a [decision entry],
                      read exactly as its [grammar.entry] declares them, the pointer-only form
                      designating its sole successor through an [entry reference]
    field occurrence  a declared field of a [decision entry], preserving its
                      [profile_full.intent.field role], contents, order and [place], with contained
                      [profile_base.integration.references.occurrence] and [entry reference]
                      evidence where applicable: `*Stated by*` the enacting [item]s or
                      [profile_base.foundation.unit]s, `*Because*` reasons, `*Accepting*` accepted
                      costs, `*Revisit*` revisit conditions, `*Rejected*` rejected alternatives,
                      `*Superseded by*` successor designation, `*Formerly*` an identity formerly
                      borne and `*Taken by*` writer role
    successor evidence    the [entry reference] and `*Superseded by*` spelling by which a
                          pointer-only [entry form] designates its sole successor, with the resolved
                          successor [entry identity] or [profile_base.integration.finding.uncertain]
    former identity   an [entry identity] formerly borne by the same [decision entry], read from its
                      `*Formerly*` declaration with the whole- or in-part relation preserved; it is
                      no successor pointer and designates no other current [decision entry]
    writer role evidence  the writer role declared by a [decision entry]'s `*Taken by*` field,
                          preserving its concrete statement and [place] without treating it as a
                          ratified verdict

  implements [profile_full.design]:
    interface kind evidence     the `kind` declaration in an [interface]'s [grammar.front],
                                attaching its declared [profile_full.design.consumer] or
                                [profile_full.design.provider] kind to the identified [interface]
                                and preserving its concrete form, [place] and [statement attachment]
    inclusion evidence  an `includes` declaration in an [interface]'s [grammar.front], preserving
                        its [relation name], [place], attached unit and the
                        [profile_base.integration.references.target identity] of the [interface] it
                        names, or [profile_base.integration.references.uncertain target]
    implementation evidence     an `implements` entry in an [interface]'s or [body]'s
                                [grammar.front], declaring [profile_full.design.interface
                                implementation] supplied by the declaring [interface] itself,
                                another [interface] or the owning [body], preserving its spelling,
                                [place], declared owner and [statement attachment], with the
                                implemented [interface]'s
                                [profile_base.integration.references.target identity] or
                                [profile_base.integration.references.uncertain target]
    default interface evidence  the relation of a [default interface] to its [module] from the
                                [layout.header]'s name and mapped directory, preserving both
                                identities under [module mapping], its concrete form and [place]
    structural locator  a [grammar.structural locator] discovered in a [layout.source file],
                        preserving its concrete form, [place] and [statement attachment] and
                        supplying the selected [profile_base.foundation.unit]'s or
                        [profile_base.foundation.item]'s [profile_base.foundation.identity] with
                        whole, contract or implementation selection: a dotted path selects its
                        [module] or named [interface] whole, `@interface` selects the [module]'s
                        [default interface] under contract selection, `@body` selects its intrinsic
                        [body] under implementation selection, and an [item] continuation retains
                        the selected [item] identity and enclosing selection; no explicit selection
                        means the whole target, and missing, ambiguous or unsupported target or
                        selection yields [profile_base.integration.finding.uncertain]
    pair evidence       an [item] [pair] declaration discovered as a [grammar.item] under an
                        `implements` [grammar.opener], preserving its concrete form, [place] and
                        attachment under [profile_base.integration.structure.item mapping], its
                        [interface] and both [item] identities where established and, where both
                        halves are established, the [profile_base.foundation.identity] of the
                        [profile_base.foundation.pair] they form, joining the two [item] identities
                        or using the [item]'s own where its declaration and implementation coincide;
                        a missing or ambiguous half remains explicit, never inferred from shared
                        spelling or location
    view occurrence     a [grammar.view] discovered through its [grammar.section] in a
                        [layout.source file], preserving its spelling, [place], attached unit and
                        statements, its semantic kind [profile_full.design.structure view],
                        [profile_full.design.flow view] or [profile_full.design.rules view] from its
                        Structure, Flow or Rules heading, or [profile_full.design.opaque view] for
                        an unrecognized kind whose statements remain preserved without standard
                        rich interpretation
    view membership     the association of an [item] identity supplied by
                        [profile_base.integration.structure.item mapping] with its [view occurrence]
                        through the same [grammar.view block], preserving declaration order and
                        concrete attachment
    item qualifier      the [profile_full.design.item qualifier] of a declared [item] in a standard
                        [view occurrence], as [profile_full.design.defining] under `defines:`,
                        [profile_full.design.requiring] under `requires:`,
                        [profile_full.design.open] under `open:` or
                        [profile_full.design.implementing] where closed and unmarked, preserving its
                        statement, [place] and attachment; an opaque [view occurrence]'s [item]s
                        carry no standard qualifier
    label occurrence    a [grammar.label] discovered at the end of an [item] or [grammar.entry],
                        preserving its exact spelling, [place] and attached [item] or
                        [profile_full.intent.entry identity]

  implements [profile_full.publication]:
    source locator       [package source], preserving its concrete form, [place], requested version
                         or committish, full commit and [release tag] where declared as the
                         [profile_base.foundation.reference] designating where one selection is
                         found and at which revision, distinctly from its [package id] and any
                         [profile_base.integration.packages.selector]
    exposure  [canonical exposure], identifying a whole [interface] and carrying its identity,
              exact content and [place] through its [canonical public unit] under the target
              [package]'s [canonical resolution]; an intermediate exposure becomes external only
              through a chain reaching that [package]'s root
    dependency authorization  read the depending [package] and its declared
                              [profile_base.foundation.dependency]s through
                              [profile_base.integration.packages.map package] on its exact
                              [canonical resolution] [profile_base.foundation.reference]; for each
                              dependency designated by a
                              [profile_base.integration.packages.selector], call
                              [profile_base.integration.packages.select package] and then
                              [profile_base.integration.packages.map package] on the exact
                              [profile_base.foundation.reference] returned, and for an already exact
                              designation call
                              [profile_base.integration.packages.map package] directly; the target
                              [package id] and exact [canonical resolution] returned supply the
                              target evidence authorizing [reference]s to its root-reachable
                              [canonical exposure]s, neither public visibility nor selected content
                              alone granting it
    release evidence     a [release] declaration for a [package id], preserving its
                         [canonical version], exact [canonical resolution], [grammar.release tag],
                         concrete form, [place] and source attachments
    distribution evidence     [distribution], preserving its delivery declarations,
                              exact [package hash], [package source] and locations without replacing
                              [canonical resolution] or requiring another ecosystem's lock
    edition identity     the language [package] at the [canonical version] declared by a
                         [grammar.manifest] or [grammar.workspace manifest], joined to that
                         [package]'s [package id] and exact [canonical resolution], whose exact
                         [layout.source file]s suffice to recover the authoritative terminal
                         bindings of its own artifacts; no package or workspace declaration inherits
                         another's edition
    workspace evidence   a [workspace] declaration in a [grammar.workspace manifest], preserving its
                         concrete form, [place] and attached declarations without making it a
                         [package] or giving it an identity
    membership evidence  the association of a [workspace] with each member declared at its
                         [layout.path] in the [grammar.workspace manifest]'s `packages`,
                         preserving the member [package]'s independent declaration, the
                         [package id] in its own [grammar.manifest], declared location and the exact
                         association; no member is inferred from storage alone

  implements [profile_full.naming]:
    use declaration   the whole of one explicit `use` mapping in a [grammar.front], preserving its
                      qualified prefix, ordered source continuation text, concrete form, [place]
                      and declaring unit, whether empty, unsupported, ambiguous or yielding derived
                      [alias]s; the whole mapping is not reconstructed from those derived [alias]s
    alias resolution  the complete source declaration of one explicit or derived [alias]: its local
                      spelling and qualified value for an explicit declaration, or its whole
                      [use declaration] and particular continuation for a derived one, preserving
                      concrete form, [place] and declaring unit together with the established
                      [profile_base.integration.references.target identity] under [reference] or an
                      explicit [profile_base.integration.finding.uncertain], retaining duplicates,
                      collisions, cycles, ambiguity and unresolved targets without choosing one
    prelude names     the complete `prelude` declaration of one [layout.source file] under the
                      [profile_full.publication.edition identity] named by its [package] or
                      [workspace], preserving the omitted, empty or explicit-subset selection's
                      concrete form and [place] and every selected [edition alias]'s terminal
                      spelling with its opaque
                      [profile_base.integration.references.target identity], including an empty
                      selection and no inheritance from any other artifact

  implements [profile_full.composition]:
    realization declaration      a [grammar.realization declaration] discovered in a [package]'s
                                 [grammar.manifest], preserving its package-local
                                 [profile_full.composition.realization alias], optional
                                 [profile_full.composition.native] root
                                 [profile_base.foundation.reference], nonempty cooperating
                                 [profile_full.composition.realization member]s, concrete form,
                                 [place] and [statement attachment] to the declaring [package]
    realization member evidence  a [grammar.realization member] assigned to one
                                 [realization declaration], preserving its unversioned native
                                 [profile_base.integration.packages.identity], opaque profile
                                 designation, package-relative native path, concrete form, [place]
                                 and [statement attachment]
    profile declaration  the [canonical profile] declaration supplied for a [package], preserving
                         its supplied identity, [profile_full.publication.edition identity],
                         concrete form, [place] and attached unit without inferring a native profile
    realization attachment       a [grammar.realization attachment] discovered on an [item],
                                 preserving its attached [item] identity, opaque
                                 [grammar.native locator] as concrete input evidence, optional
                                 [profile_full.composition.realization alias], concrete form and
                                 [place], and always returning the selected
                                 [profile_full.composition.native] target and whole, contract or
                                 implementation role through
                                 [profile_full.design.structural locator] evidence; an enclosing
                                 [layout.header] or [layout.private header] defaults to contract
                                 selection and an enclosing [layout.body] to implementation
                                 selection, while an explicit [grammar.projection] refines that
                                 selection without changing the result; the selected native provider
                                 separately supplies [statement attachment] evidence, with an
                                 [uncertain mapping] where designation,
                                 [profile_full.composition.realization], target, selection or
                                 attachment is unresolved, incomplete or ambiguous
    target mapping       a [grammar.target mapping] discovered in the [layout.target map] of the
                         mapped [module]'s exact directory, preserving its stable
                         [profile_base.foundation.module]-local [profile_base.foundation.identity],
                         nonempty [profile_full.composition.semantic] source roots designated by
                         fully qualified [grammar.structural locator]s, nonempty
                         [profile_base.foundation.module]-relative [grammar.native locator] targets
                         as concrete input evidence, optional
                         [profile_full.composition.realization alias] or native
                         [profile_full.composition.realization member] binding only where location
                         cannot infer one, concrete form, [place] and [statement attachment]; every
                         source root and [profile_full.composition.native] target carries
                         [profile_full.design.structural locator] evidence with its selected unit or
                         [profile_base.foundation.item] identity and whole, contract or
                         implementation role, the selected native provider supplying
                         [profile_full.composition.native] [target identity], and missing, ambiguous
                         or unsupported target or role evidence yielding
                         [profile_base.integration.finding.uncertain]
    native reference     a [grammar.native reference] discovered as
                         [profile_full.composition.native reference], preserving its opaque
                         [profile_base.foundation.module]-relative [grammar.native locator],
                         optional [profile_full.composition.realization alias], concrete form and
                         [place], and supplying base [occurrence] and [target identity] evidence
                         through the selected native provider or
                         [profile_base.integration.finding.uncertain] where its designation,
                         [profile_full.composition.realization] or target is unresolved, incomplete
                         or ambiguous
```

## Flow

```
  implements [profile_base.integration.references]:
    resolve  discover every [reference] in the requested
             [profile_base.integration.references.source scope], including ambiguous and unresolved
             ones, and read it under [reference] within the requested
             [profile_base.integration.references.target scope], returning each [occurrence] with
             exactly one [target identity] or its [uncertain target]; marked native targets use
             [native reference]'s selected-native-provider evidence or explicit uncertainty, and
             unmarked prose invents no [occurrence]
    check    discover every [reference] in the requested
             [profile_base.integration.references.source scope] and return each [occurrence] for
             which [reference] establishes no [target identity] within the requested
             [profile_base.integration.references.target scope]
    find     within the requested [profile_base.integration.references.source scope] and
             [profile_base.integration.references.target scope], return every [occurrence] whose
             [target identity] is the requested [profile_base.foundation.identity], with every
             [uncertain target] whose candidates include a target bearing that identity

  implements [profile_base.integration.structure]:
    map module  read the [module] the requested [reference] designates within the caller-supplied
                artifacts and return its [module mapping], or an [uncertain mapping]
    map item    read the [item] the requested [reference] designates within the caller-supplied
                artifacts and return its [item mapping], preserving declaration and implementation
                statements and their coincidence, or an [uncertain mapping]
    find implementations  read the [item] the requested [reference] designates within the
                          caller-supplied artifacts and return every explicit [implementation
                          relation] it takes part in, or an [uncertain mapping]

  implements [profile_base.integration.packages]:
    select package  apply [canonical resolution] to the requested [selector] and return the exact
                    [profile_base.foundation.reference] recorded by the selected
                    [canonical resolution], with the [profile version] that produced it, or an
                    [uncertain package]
    map package     read the [package] the requested exact [profile_base.foundation.reference]
                    designates through its [release] or [canonical resolution], returning its
                    [identity], [version], [state] and the [profile_base.foundation.dependency]s
                    declared by its selected [grammar.manifest], each with its designating
                    [profile_base.foundation.reference], with the [profile version] that produced
                    it, or an [uncertain package]; mapping one package reads no dependency's [state]
```

## Rules

```
  join alone      these [item]s state no meaning their consumer owners do not, no file layout does
                  not and no notation grammar does not: each says where a thing is
                  written, how the existing representation joins satisfy the [canonical profile],
                  or what is wrong where the parts meet
  canonical join  the [canonical profile] supplies its concrete visibility, notation, storage and
                  representation joins through [canonical sight], [reference],
                  [layout.source file], [grammar.construct] and these [item]s together, formally
                  implementing the eight provider contracts named in the [grammar.front] through
                  public [pair]s that are semantic mappings rather than software-production
                  [body]es; every mapping establishes its declared result exactly or returns the
                  provider's explicit uncertainty, unsettled concrete forms remain with their
                  owners rather than being inferred, no adapter is required, and no native profile
                  acquires intent, rich or [profile_full.design.view occurrence] obligations from
                  this implementation

  requires:
    one secret   every [module] is drawn around one secret kept behind the [interface]s it
                 provides or implements, so changes for another reason and another secret have
                 another home; neither a file boundary nor a [package]'s hosting location supplies
                 that design boundary
    body sight   a [interface]'s [reference]s land on no [body], [item] of one,
                 [decision], [module] implementing it or [module] using it; a [body] and [module]
                 [decision]s remain within their owning [module]'s [canonical sight], and no public
                 reader needs them
    same-name pair      every [pair] explicitly joins same-named [item]s under an `implements`
                        [relation name] whose [interface] its holder implements; neither shared
                        spelling nor storage alone creates the relation; every [item] carrying
                        [profile_full.design.implementing] has a [pair] in each implementing
                        [profile_base.foundation.package] that supplies it, except where its
                        [interface] implements itself or it is included from a self-implementing
                        [interface]; an [item] carrying [profile_full.design.defining],
                        [profile_full.design.requiring] or [profile_full.design.open], or standing
                        in an [profile_full.design.opaque view], carries no required [pair]; and no
                        [body] [item] outside a [pair] bears the name of an [item] of an [interface]
                        its [module] implements
    canonical resolved  every [reference] resolves by its one stated rule for internal and external
                        readers, [canonical sight] authorizing rather than selecting and bare [item]
                        scopes restricting designation alone, never the target of a qualified path;
                        every ordinary public-contract or supplied-declaration [reference] resolves
                        from its public collection without private author context or a
                        same-unit-private or declaration-only exception; an included [edition alias]
                        resolves under the named edition with no closure edge, including in a
                        [workspace decision]; colliding or ambiguous names require an explicit
                        [alias]
    canonical names     no two private [interface]s provided by ancestors of one [module] share a
                        name under [canonical sight]; a named [interface] and sibling [module] share
                        no name, no two [module]s of one tree share a name, and no [item] name is
                        both in a [module]'s [default interface] and another [interface] it provides
    identifiers  the [package]'s name and every [module]'s and [interface]'s name is a lowercase
                 ASCII identifier: a lowercase letter followed by lowercase letters, digits and `_`;
                 no [item]'s name holds `.`, and no native profile inherits these spelling rules
    canonical packages  no [package] directory stands within another's, and a
                        [workspace]'s member [package]s remain separate under [layout.workspace]; no
                        native [profile_base.foundation.package] inherits this storage
                        boundary

    listed       every logical-path key of the [grammar.modules] writes one non-root [module], every
                 non-root [module] is mapped exactly once, and no key is listed for the root;
                 physical ancestors create no semantic ancestors
    placed       every [layout.source file] of a [layout.package] stands in the exact physical
                 directory a [module]'s mapping selects, or at the root [module]'s [package] top,
                 and the [layout.workspace manifest] and any [layout.workspace decisions] stand at
                 their [workspace]'s top
    top stem     at the [layout.package]'s top, a [layout.body]'s and [layout.decisions]'
                 [layout.stem] is the [package]'s name
    root lead    the [layout.body] at the [layout.package]'s top holds no [grammar.lead]
    one module lead     at most one named [layout.header] or [layout.private header] of a [module]
                        holds `"module lead" = true`; one that supplies the [module]'s purpose and
                        secret bears that declaration where the [module] has neither a
                        [layout.body] nor a default [layout.header], and no artifact is required
                        merely to supply a [grammar.lead]
    relations    every [relation name] names an [interface], an `implements` [pair] relation naming
                 one its [module] or consumer [interface] implements; a [body]'s `implements`
                 names consumer [interface]s its owning [module] provides, `default` included, and
                 may name provider [interface]s otherwise lawful under that [module]'s existing
                 design sight; a consumer [interface]'s `implements` names provider [interface]s,
                 except that an entry resolving to the declaring [interface] declares self
                 implementation, and a provider [interface] declares no `implements`; `includes`
                 observes same-kind inclusion; [profile_full.design.inclusion evidence],
                 [profile_full.design.implementation evidence] and
                 [profile_full.design.pair evidence] preserve each declaration as applicable, with
                 [interface] and [profile_base.integration.structure.item mapping] identifying its
                 participants

    public surface      every declared [canonical exposure] path identifies exactly one whole
                        [interface], though one may have several paths; every legal continuation to
                        an [item], including a [default interface]'s [item] under every legal path,
                        identifies exactly one item without facade or module-first precedence; only
                        root-reachable [canonical exposure]s form the [package]'s external surface,
                        no [layout.header] or inclusion adding one implicitly; public-reading
                        closure follows [canonical exposure]s and every ordinary [reference] in
                        exposed contracts or supplied declaration units recursively, directly
                        included [item]s and public [pair]s among them, through
                        [profile_base.integration.references.occurrence] and
                        [profile_base.integration.references.target identity] evidence supplied by
                        [profile_base.integration.references.resolve] and joined to
                        [profile_full.publication.exposure],
                        [profile_full.publication.dependency authorization] and
                        [profile_full.publication.surface exactness], with no further include or
                        [profile_full.naming.use declaration] and no closure edge from an
                        implementing [relation name]; each ordinary target is an [item] of a
                        same-package root-reachable [interface] or a declared dependency's
                        [public surface], an included [edition alias] instead resolving under its
                        named edition without a closure edge; no private, unexposed,
                        same-unit-private or declaration-only exception admits another target, and
                        an [alias] changes spelling alone; public reading supplies each
                        [canonical public unit] as its identified [layout.source file], exact
                        content, locator and own [grammar.front], together with the [package]'s
                        named edition and public dependency declarations, so every [reference]
                        resolves from that collection and edition alone
    default leaves      every dependency's unversioned [package id] leaf is available as a default
                        local name throughout the depending [layout.package] without declaration
    alias scope  an explicit or derived [alias] applies only to its own [layout.header],
                 [layout.private header], [layout.body], [layout.decisions] or
                 [layout.workspace decisions], never to a sibling file or by [module], [package] or
                 [workspace] inheritance; every target is already visible there and the [alias] adds
                 no sight or availability; an unversioned [alias] is ambiguous where several
                 selected [canonical version]s of its [package] are visible and requires a
                 selector-qualified [alias]
    alias unique        an explicit or derived [alias] collides with no included [edition alias],
                        other visible dependency or workspace-member name, other [alias] or local
                        name in its file's [reference] namespace; declaring an included spelling
                        fails whether its target is same or different, while a package-owned
                        defining name may coexist without shadowing; where visible dependencies
                        share a leaf, the ambiguous default resolves nowhere and each used
                        dependency needs a distinct [alias]
    alias acyclic       resolving an [alias]'s qualified target or use prefix through other
                        [alias]es never returns to one already being followed, independently of
                        declaration order; such a cycle is a [problem] at each [alias] in it

  implements [profile_base.integration.references]:
    established references  every [profile_base.foundation.reference] in the requested
                            [profile_base.integration.references.source scope] yields an
                            [occurrence] with exactly one [target identity] established by
                            [reference] within the requested
                            [profile_base.integration.references.target scope], or an [uncertain
                            target]; ambiguity, incomplete evidence and unsupported delegation never
                            invent a target or silently omit an [occurrence]

  implements [profile_base.integration.structure]:
    structural mappings  the [module mapping] or [item mapping] of a requested [module] or [item]
                         accounts for every statement supplying its declared structure through
                         [statement attachment], including nested units, declaration and
                         implementation statements and their coincidence, and every explicit
                         [implementation relation] the requested [item] takes part in is returned,
                         or an [uncertain mapping]; semantic identity comes from the explicit Quoll
                         declaration and no artifact is confused with its unit
    scoped reads  [map module], [map item] and [find implementations] read only the
                  [profile_base.foundation.artifact]s their caller supplies with the requested
                  [profile_base.foundation.reference]

  implements [profile_full.intent]:
    collection coverage  in the [profile_base.foundation.artifact]s the caller supplies, the
                         recorded [grammar.entry]s of each owning [module] or [workspace] yield a
                         [decision collection] and [owner attachment], each collection containing
                         its owner's [decision entry]s from its optional [layout.decisions] or
                         [layout.workspace decisions]; [workspace] ownership gives no member
                         [module] sight
    entry coverage       every [grammar.entry] in a caller-supplied [layout.decisions] or
                         [layout.workspace decisions] yields a [decision entry] and every declared
                         field in one a [field occurrence], active or pointer-only; an ordinary
                         bracketed [grammar.reference] in one remains base
                         [profile_base.integration.references.occurrence] evidence, with no generic
                         full-intent reference wrapper
    decision history     every [decision entry] yields its collection-scoped [entry identity] and
                         [entry form]; every pointer-only [entry form] yields [successor evidence],
                         every `*Formerly*` declaration [former identity] and every `*Taken by*`
                         declaration [writer role evidence], without judging the [decision]'s
                         meaning
    entry reference discovery  every candidate bare same-mnemonic [decision] ID designation within
                               a [decision collection] in the
                               [profile_base.foundation.artifact]s the caller supplies yields an
                               [entry reference] with collection-local visibility and base
                               [profile_base.integration.references.occurrence] and
                               [profile_base.integration.references.target identity] evidence where
                               established
    entry completeness   missing, duplicate, ambiguous or unsupported [decision collection],
                         [owner attachment], [decision entry], [entry identity], [entry form],
                         [field occurrence], [successor evidence], [former identity] or
                         [writer role evidence], or an unestablished [entry reference] designation,
                         visibility or target, yields one
                         [profile_base.integration.finding.uncertain] naming the affected
                         [decision entry] or [decision collection] and what remains open

  implements [profile_full.design]:
    interface kind coverage  every declaration of an [interface]'s kind in the
                             [profile_base.foundation.artifact]s the caller supplies yields
                             [interface kind evidence] or
                             [profile_base.integration.finding.uncertain]; an identified [interface]
                             with no kind declaration, duplicate kind declarations, and unknown or
                             ambiguous classification yield
                             [profile_base.integration.finding.uncertain] naming the affected
                             [interface] or declaration and its open kind evidence
    relation completeness    in the [profile_base.foundation.artifact]s the caller supplies, every
                             `includes` declaration yields [inclusion evidence] alone; every
                             declaration of an [interface]'s
                             [profile_full.design.interface implementation] supplied by the
                             [interface] itself, another [interface] or a [body] yields
                             [implementation evidence] alone; every [default interface] relation
                             yields [default interface evidence] and every [item] [pair] declaration
                             yields [pair evidence], with no intentional dual yield
    view coverage  every declared [grammar.view] in the [profile_base.foundation.artifact]s the
                   caller supplies yields a [view occurrence] and every declared [item] attachment
                   yields [view membership], an unrecognized kind remaining
                   [profile_full.design.opaque view]
    rich markers   in the [profile_base.foundation.artifact]s the caller supplies, every declared
                   [item] in a [view occurrence] whose kind is
                   [profile_full.design.structure view], [profile_full.design.flow view] or
                   [profile_full.design.rules view] yields an [item qualifier] and every
                   [grammar.label] yields a [label occurrence], with exact spelling and attachment
                   preserved; an opaque [view occurrence] yields no standard qualifier and no
                   qualifier uncertainty
    design completeness      every [grammar.structural locator] designation in the
                             [profile_base.foundation.artifact]s the caller supplies yields
                             [structural locator] evidence; an inclusion or implementation
                             declaration whose named unit has no
                             [profile_base.integration.references.target identity] established,
                             [implementation evidence] or [default interface evidence] whose owner,
                             identity or attachment no means establishes, a [pair] declaration with
                             a missing or ambiguous half, a declared [grammar.view] whose kind is
                             missing or ambiguous rather than established as
                             [profile_full.design.opaque view], a declared [grammar.view] or [item]
                             attachment whose corresponding evidence no means establishes, a
                             declared [item] in a standard [view occurrence] whose [item qualifier]
                             no means establishes, a [grammar.structural locator] designation whose
                             selected unit or [profile_base.foundation.item] identity or whole,
                             contract or implementation selection is missing, ambiguous or
                             unsupported, or a [grammar.label] whose [label occurrence] no means
                             establishes yields [profile_base.integration.finding.uncertain] naming
                             the affected designation or declaration and open evidence

  implements [profile_full.publication]:
    publication declaration coverage  in the [profile_base.foundation.artifact]s the caller
                                      supplies, every [grammar.source locator] declaration yields a
                                      [source locator], every [release] declaration yields
                                      [release evidence], and every source or content-digest
                                      declaration supplying [distribution] yields
                                      [distribution evidence]; any source, [release] or
                                      [distribution] declaration whose required evidence is not
                                      established yields
                                      [profile_base.integration.finding.uncertain] naming the
                                      affected declaration and open evidence
    surface exactness       in the [profile_base.foundation.artifact]s the caller supplies, every
                            `exposes` mapping of a [grammar.front] yields an [exposure]; every
                            supplied [exposure] identifies its target [interface] and has
                            [profile_base.foundation.identity], exact content and [place] through
                            its [canonical public unit]; only root-reachable [canonical exposure]s
                            form that surface, while missing, ambiguous, partial or unsupported
                            reading yields [profile_base.integration.finding.uncertain] naming the
                            affected scope and no claim of a complete external surface
    authorized crossing     every package-crossing [reference] has [dependency authorization]
                            through a declared [profile_base.foundation.dependency] and lands only
                            on what a root-reachable target [canonical exposure] makes available; a
                            crossing [reference] whose target or dependency no means establishes
                            yields [profile_base.integration.finding.uncertain] naming the
                            [reference]
    edition exactness       every edition declaration in a [grammar.manifest] or
                            [grammar.workspace manifest] in the
                            [profile_base.foundation.artifact]s the caller supplies yields an
                            [edition identity]; every [edition identity] joins its named language
                            [package] to [package id] and [canonical resolution] exact enough to
                            recover the authoritative terminal bindings of that edition's own
                            [layout.source file]s, with no edition inherited between independent
                            package or workspace declarations; an edition whose
                            [profile_base.integration.packages.identity] or
                            [profile_base.integration.packages.state] no means establishes yields an
                            [profile_base.integration.packages.uncertain package]
    workspace completeness  every [grammar.workspace manifest] in the
                            [profile_base.foundation.artifact]s the caller supplies yields
                            [workspace evidence], and every entry in its declared `packages` yields
                            [membership evidence] with the member's independent [grammar.manifest]
                            and [package id]; no member is invented from storage alone and no member
                            inherits the [workspace]'s edition; a workspace, membership or edition
                            declaration that no means establishes yields
                            [profile_base.integration.finding.uncertain] naming the affected
                            declaration and unsupported representation scope

  implements [profile_full.naming]:
    alias coverage  every explicit [alias] yields complete [alias resolution] evidence,
                    retaining duplicates and collisions
    use expansion   every explicit `use` mapping yields a whole [use declaration], and each of
                    its declared continuations yields complete [alias resolution] evidence from
                    its final segment, with no [alias] for the prefix, wildcard inference or
                    additional implicit continuation and an empty derived result where no
                    continuations exist; every unsupported or ambiguous outcome yields
                    [profile_base.integration.finding.uncertain]
    prelude completeness  every [layout.source file] yields [prelude names] under its own
                          [package]'s or [workspace]'s
                          [profile_full.publication.edition identity], without inheritance between
                          artifacts; omitted `prelude` selects every supplied [edition alias],
                          `prelude = []` selects none and a nonempty list exactly those named; an
                          unknown or duplicate selection, or a selection whose target is missing,
                          ambiguous or unresolved, yields
                          [profile_base.integration.finding.uncertain] naming the affected selection
                          and its candidates, preserving the selection without choosing a target

  implements [profile_full.composition]:
    composition completeness  in the [profile_base.foundation.artifact]s the caller supplies, every
                              [grammar.realization declaration] yields a [realization declaration]
                              and every [grammar.realization member] assignment yields
                              [realization member evidence]; every declaration of the
                              [canonical profile] yields a [profile declaration] with
                              [statement attachment] to its attached unit; every
                              [grammar.realization attachment] yields a [realization attachment]
                              with [statement attachment] and
                              [profile_full.design.structural locator] evidence for its selected
                              [profile_full.composition.native] target and role; every current
                              [grammar.target mapping] yields a [target mapping] with
                              [statement attachment] and [profile_full.design.structural locator]
                              evidence for every source root and [profile_full.composition.native]
                              target; and every [grammar.native reference] designation yields a
                              [native reference] with base [occurrence] and [target identity]
                              evidence for the selected [profile_full.composition.realization];
                              unresolved, incomplete or ambiguous designation,
                              [profile_full.composition.realization], root,
                              [profile_full.composition.realization member], target,
                              [target mapping] or relation evidence, or missing, ambiguous or
                              unsupported [profile_full.design.structural locator] target or role
                              evidence, yields [profile_base.integration.finding.uncertain] naming
                              the affected declaration,
                              [profile_full.composition.realization member] assignment,
                              [target mapping], relation or designation and what remains open, with
                              no empty result silently clean
    realization sides  [realization declaration] uses [statement attachment] to its [package],
                       [realization attachment] uses the attached [item] identity of its marked
                       [grammar.item], and [target mapping] uses [structural locator] evidence for
                       each [grammar.structural locator] root, supplying
                       [profile_full.composition.semantic] [profile_full.composition.realization]
                       input from actual Quoll statements; only [grammar.native locator]s supply
                       [profile_full.composition.realization] targets, while Quoll
                       [implementation evidence] and [pair evidence] supply
                       [profile_full.design.interface implementation] or another
                       [profile_full.composition.semantic] relation rather than
                       [profile_full.composition.realization]
```
