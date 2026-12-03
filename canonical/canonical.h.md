+++
kind = "consumer"
implementation = "self"
prelude = []
implements = ["profile_base.integration.references", "profile_base.integration.structure", "profile_base.integration.packages", "profile_full.intent", "profile_full.design", "profile_full.references", "profile_full.publication", "profile_full.composition"]
[exposes]
default = "default"
layout = "layout.default"
grammar = "grammar.default"
"grammar.alignment" = "grammar.alignment"
+++
The canonical Quoll realization: where each thing of a canonical [package] or [workspace] is written and at which [place], the [canonical sight] and [reference] rules, canonical publication and [canonical resolution], the checks joining [layout.source file]s and [grammar.construct]s to consumer meaning, every [problem] at its [place], and the public semantic [pair]s implementing [profile_base.integration.references], [profile_base.integration.structure], [profile_base.integration.packages], [profile_full.intent], [profile_full.design], [profile_full.references], [profile_full.publication] and [profile_full.composition].

## Structure

```
  place      where something stands in a [layout.package] or [layout.workspace]: a file, by its
             [layout.path] and name and, where written within the file, its opening line; or, where
             it stands in no file, a directory by its [layout.path]
  structural path  the canonical internal designation of a [module], [interface] or [item] by its
                   place in the [profile_base.foundation.unit] structure identified by
                   [profile_base.integration.structure.unit identity] and
                   [profile_base.integration.structure.attachment], private by default and
                   independent of every public or local spelling of the same
                   [profile_base.foundation.target]
  canonical sight  the nested [profile_base.integration.structure.design sight] of canonical Quoll:
                   a [module] sees its own [body] and [decision]s, which no other [module] sees; the
                   [interface]s it provides, private ones included; those its parts, siblings and
                   ancestors' siblings provide, private ones aside, a part's staying hidden outside
                   its parent; every private [interface] an ancestor provides, reaching every
                   [module] below that ancestor; and each [interface] it implements
  canonical profile      the extracted, shared-version canonical realization supplied by this
                         [package], its [canonical sight], [reference], [layout.source file] and
                         [grammar.construct] mappings together implementing the provider contracts
                         declared in its [grammar.front]; co-located canonical statements use it
                         without a target-specific dialect, and no native profile inherits its
                         concrete rules

  package id       the canonical realization of
                   [profile_base.integration.packages.package identity]: an unversioned `pkg:quoll`
                   Package URL with a mandatory trust domain, a user-defined hierarchical namespace
                   and a final segment supplying the [profile_base.foundation.package]'s name,
                   stable across hosting, mirror and repository moves
  canonical version      the canonical realization of [profile_base.integration.packages.version]:
                         the canonical semantic tag of a [profile_full.publication.release evidence]
                         alone determines its release [canonical version]; a development request for
                         a branch or commit derives a pseudo-version from the nearest valid ancestor
                         [grammar.release tag], using no-base `v0.0.0-<timestamp>-<revision>`,
                         prerelease-base `vX.Y.Z-pre.0.<timestamp>-<revision>` or stable-base
                         `vX.Y.(Z+1)-0.<timestamp>-<revision>` form as that ancestor requires; the
                         base tag, UTC `yyyymmddhhmmss` timestamp and revision of 12 lowercase
                         hexadecimal characters are validated against Git history, semantic-version
                         precedence orders the snapshot against its base and other snapshots, and
                         its selected commit and [layout.content hash] fix exact content; a copied
                         tree takes a selected [canonical version] from its recorded
                         [grammar.release tag] or development selection where one exists
  selector   the canonical realization of [profile_full.publication.selector evidence]: a
             [package id] with an exact stable, prerelease or development [canonical version], or a
             partial stable-release version `v<major>` or `v<major>.<minor>`; an exact selector
             admits exactly its [canonical version], including a prerelease or development
             pseudo-version, a partial one matches stable
             [profile_full.publication.release evidence]s alone, and a compatibility series is one
             major version while the requirement selects no state by itself
  source locator   where a canonical [profile_full.publication.source evidence] is written: a
                   [grammar.source locator] in a source table of the [grammar.lock], its [place]
                   where written; it names a Git repository, the [layout.package] path within it and
                   a requested version or committish, that path forming part of the source location
                   and tag prefix for a [profile_full.publication.release evidence], so moving it
                   changes location rather than [package id]
  distribution     canonical [profile_full.publication.distribution evidence]: source is fetched
                   directly as written from Git through a [source locator], with no publication
                   transformation or mandatory registry; the selected full commit and [package hash]
                   verify the delivered [layout.package] independently of a mutable tag or host, and
                   every mirror or cache must deliver that same digest
  release    canonical [profile_full.publication.release evidence]: its selected tag is the
             canonical spelling of its semantic release [canonical version], stable or prerelease,
             at the repository root alone and below it prefixed by the [source locator]'s
             [profile_base.foundation.package] path and `/`; a root tag coordinates no below-root
             [profile_base.foundation.package]; coordinated releases may declare member
             [canonical version]s before their tags exist, explicit
             [profile_full.publication.workspace evidence] substitution checking them at head;
             members may share one semantic [canonical version] without sharing one Git commit, and
             each dependency is finalized and tagged before its dependents; after every dependency
             has a real release commit, tag and content digest, the dependent's release commit
             writes its full [layout.lock] entry and is then tagged, with no [layout.lock] source
             naming the commit containing that [layout.lock] and no placeholder admitted; already
             published [profile_base.foundation.package]s remain valid after interruption and the
             remainder is retryable
  canonical resolution   canonical [profile_base.integration.packages.selected state]: all
                         [selector]s within one major are intersected, partial
                         [profile_full.publication.selector evidence]s match stable [release]s
                         alone, every prerelease or development [canonical version] is exact, the
                         newest satisfying stable [release] is preferred with backtracking on
                         conflicts, disjoint requirements fail and incompatible majors may coexist;
                         it records the selected versioned [package id], each [source locator], the
                         matched literal tag of a [release], full Git commit and [package hash], a
                         development selection instead carrying its requested branch or commit and
                         pseudo-version with no tag; a changed tag or delivered content fails
                         verification rather than replacing the selection; the unversioned Package
                         URL leaf is the default local name, with explicit file-local spellings
                         distinguishing collisions or simultaneously visible [canonical version]s
  canonical public unit  a canonical [profile_base.integration.packages.public unit]: the identified
                         [layout.source file] writing the exposed [profile_base.foundation.unit],
                         with exact content and a locator traceable to the selected
                         [canonical resolution], its own [grammar.front] and representation
                         declarations preserved

  package    where a canonical [profile_base.foundation.package] is written: a [layout.package], its
             [place] its [layout.manifest]; its [package id] the [grammar.manifest]'s `id`, however
             its top directory is named, and its name that identity's final segment; its
             [profile_full.references.edition identity] the [canonical version] named by the
             [grammar.manifest]'s `edition`; its
             [profile_base.integration.packages.dependency mapping]s the [grammar.manifest]'s
             `dependencies`; and its selected [canonical version] and exact source the [release] or
             [canonical resolution] selecting it
  workspace  where a canonical [profile_full.publication.workspace evidence] is written: a
             [layout.workspace], its [place] its [layout.workspace manifest]; its own
             [profile_full.references.edition identity] the [canonical version] the
             [grammar.workspace manifest] names, fixing only the workspace's own files; its member
             [package]s those at the workspace-relative [layout.path]s in `packages`, each naming
             its own mandatory edition and inheriting none; and its
             [profile_full.intent.entry occurrence]s those of its [layout.workspace decisions] where
             present, none where absent
  assembly   where a [profile_full.composition.assembly declaration] is written under the
             [canonical profile]: the [layout.assembly] at its authoritative source [package]'s top,
             its [place] where written and its text the [grammar.assembly]; its concrete
             [layout.assembly form] remains open at the first derived-target implementation

  module     where a [profile_base.integration.structure.module mapping] is written: the root at the
             [layout.package]'s top, named as the [package], its purpose and secret the
             [grammar.manifest]'s `description` and its [place] the [layout.manifest]; each other at
             the directory whose package-relative [layout.path] the [grammar.modules]' `modules`
             names, one step below its parent [module]'s directory, its name the [layout.path]'s
             last step; its purpose and secret its [layout.body]'s [grammar.lead] or, with no
             [layout.body], the [grammar.lead] of its default [layout.header] or, with no such
             [layout.header], the named [layout.header] or [layout.private header] whose
             [grammar.front] bears `"module lead" = true`; its [place] where its [layout.path] is
             written
  interface  where a [profile_base.integration.structure.interface mapping] is written: a
             [layout.header] or [layout.private header], its [place], in the providing [module]'s
             directory; its name the file's [layout.stem], private where the header is private, its
             kind the [grammar.front]'s `consumer` or `provider` string, its implementation the
             [grammar.front]'s explicit `self` declaration where present, and its offer the
             [grammar.lead]; the [interface]s it implements and includes those named by the
             [grammar.front]'s `implements` and `includes`; and its [item]s those of its
             [grammar.view]s together with each included interface's, all direct, inclusion creating
             no nested interface path or [profile_base.integration.packages.exposure]
  default interface      where a [profile_full.design.default relation] is written: the
                         [layout.header] in its [module]'s directory whose [layout.stem] is that
                         [module]'s name, the root's named as the [package]
  item       where a [profile_base.integration.structure.item mapping] is written: a [grammar.item]
             of a [grammar.view] in a [layout.source file] writing a
             [profile_base.integration.structure.interface mapping] or
             [profile_base.integration.structure.body mapping], its [place] where written and its
             name and statement the grammar [grammar.item]'s; its rich
             [profile_full.design.view occurrence] the grammar [grammar.view]'s, its
             [profile_full.design.label occurrence]s the grammar [grammar.label]s ending it, and, of
             the [grammar.opener]s over its group, `ensures:` or `requires:` its
             [profile_full.design.direction evidence] where a rule and `open:` making it an
             [profile_full.design.open evidence]
  body       where a [profile_base.integration.structure.body mapping] is written: the [layout.body]
             in its [module]'s directory, its [place], its [item]s those of its [grammar.view]s; the
             [interface]s its [module] implements through this [body] being exactly those named by
             its [grammar.front]'s `implements`, the reserved `default` included where that relation
             exists; neither the [layout.body]'s existence nor a [default interface]'s filename
             supplies that relation, and where the directory holds no [layout.body] file there is no
             body-supplied implementation
  pair       where a [profile_full.design.pair evidence] is written: a [grammar.item] of a
             [layout.body] or public [layout.header] under an `impl` [grammar.opener], its [place]
             where written, carrying out the same-named [item] of the [interface] named by that
             [grammar.opener]'s [relation name]
  decision   where a [profile_full.intent.entry occurrence] is written: a [grammar.entry] of the
             [layout.decisions] in its [module]'s directory, its [place] where written, ID and
             statement the [grammar.entry]'s and its choice the text after its ID; each
             [profile_full.intent.field occurrence] the lines under that field's word; where active,
             optional `*Stated by*` comes first and its [grammar.reference]s name enacting [item]s,
             [interface]s or other [profile_base.foundation.unit]s, absence leaving enactment to the
             current unit's structure, native code included; its
             [profile_full.design.label occurrence]s the [grammar.label]s ending it
  workspace decision     where one of a [workspace]'s [profile_full.intent.entry occurrence]s is
                         written: a [grammar.entry] of the [layout.workspace decisions], its [place]
                         where written and its ID, statement, fields and [grammar.label]s read as
                         [decision] has them; an active one carries rationale directly with no
                         `*Stated by*`, the [workspace]'s own structure enacting it; it may name
                         member [package]s and targets of their root-reachable [canonical exposure]s
                         directly or through an [alias], and no member [module] sees it
  canonical exposure     where a [profile_base.integration.packages.exposure] is written: one
                         mapping of a [grammar.front]'s `exposes` table in a [layout.header] or
                         [layout.private header], its [place] where written; the [module] whose
                         directory holds that file declares it, its key a name or path there and its
                         value designating exactly one whole target [interface], never a [module] or
                         individual [item], an explicit, derived or included spelling supplying
                         notation alone; it identifies that same [interface] and every [item]
                         publicly readable through it without creating a file, unit or [item]; only
                         a chain reaching the [package] root is root-reachable and external, every
                         other being intermediate, and inclusion alone declares no
                         [canonical exposure]

  relation name    a name in an `implements` or `includes` list of a [grammar.front], or the
                   [grammar.reference] of an `impl` [grammar.opener]: no [reference], but naming the
                   [interface] the same spelling would designate in the file's context, its [place]
                   where written
  alias      a file-local name declared by one value of a [grammar.front]'s `aliases` or derived
             from one mapping of its `use`: an aliases Package URL value names a
             [profile_base.integration.packages.dependency mapping], and a qualified value names a
             [module], [interface] or [item] already visible in the declaring file, a same-package
             internal one included or, in [layout.workspace decisions], a member [package] or target
             of its root-reachable [canonical exposure]s; a use key is a complete abstract prefix
             and each array string an explicit relative continuation, the final segment becoming the
             local name with no alias for the prefix; array order has no meaning and duplicate
             continuations or competing derived names fail; every alias changes spelling alone,
             never identity, [canonical sight] or public availability, declares no
             [canonical exposure], and is visible only in its declaring [layout.header],
             [layout.private header], [layout.body], [layout.decisions] or
             [layout.workspace decisions]; an unversioned Package URL follows updates and a
             versioned or partial-selector value distinguishes simultaneous [canonical version]s;
             its [place] where written
  edition alias    one terminal binding in the [profile_full.references.selected bindings] supplied
                   under the [profile_full.references.edition identity] a [package] or [workspace]
                   names, carrying an opaque [profile_base.integration.references.target identity];
                   omitted `prelude` selects every supplied binding, `prelude = []` none, and a
                   nonempty list exactly those named, unknown or duplicate names rejected; selection
                   belongs to one [layout.header], [layout.private header], [layout.body],
                   [layout.decisions] or [layout.workspace decisions] alone and is never inherited,
                   in package and workspace [layout.source file]s alike; an included spelling is
                   reserved and cannot be shadowed, an excluded one keeps ordinary local meaning, no
                   continuation follows the selected target, and the named edition's authority adds
                   no ordinary [profile_base.foundation.dependency], [canonical sight],
                   [canonical exposure], [profile_base.integration.structure.uses] or public-closure
                   edge

  reference  where a canonical [profile_base.foundation.reference] yielding a
             [profile_base.integration.references.occurrence] is written: a [grammar.reference]
             within an [item], a [decision], a [module]'s purpose or an [interface]'s offer, its
             [place] where written; its names are the bracketed name parted at each `.` or the ID a
             bare one writes; an included [edition alias] first segment supplies its selected target
             and takes precedence over ordinary local lookup, an excluded one supplying no binding;
             a local [structural path] and a package-qualified public path are distinct complete
             designations, neither expanded into the other by removing a [package] prefix, each
             identifying exactly one target for every reader; shortest unambiguous local, default
             and dependency forms remain, ambiguity fails rather than module-first or facade
             precedence selecting, and [canonical sight] authorizes rather than selects; its reading
             context is the [module] it is said of, whose [body] or [decision] holds it, or which
             provides its [interface], or the [workspace] whose [workspace decision] holds it:
             ordinary unqualified [item] lookup in an [interface] ranges over that [interface]'s
             direct [item]s alone, included [item]s among them, an [item] of another [interface]
             requiring a path through that [interface]; a [body]'s own [item]s remain bare
             throughout it, both halves where [profile_full.design.pair evidence] carries one
             [profile_full.design.pair target identity]; within the [item] carrying that evidence,
             the [interface] named by its explicit `impl` relation also supplies its direct [item]s
             bare, while outside such an [item] every [interface] [item] needs qualification; a
             public consumer [interface]'s paired [item] retains that owning [interface]'s scope,
             its `impl` relation adding none of the implemented provider [interface]'s [item]s bare;
             a [module]'s [decision] may name [item]s of its [default interface] and [body] bare,
             both halves where [profile_full.design.pair evidence] carries one
             [profile_full.design.pair target identity] for a [body] [item], while an [item] of
             every named [interface] requires qualification; an unqualified name otherwise
             names an [interface] the [module] provides, its [default interface] as `default` alone
             rather than its borne name, another of the [module]'s [decision]s by ID, or else a
             [module], root-provided [interface] or
             [profile_base.integration.packages.dependency mapping] by local name; after a [module],
             a name designates an [interface] it provides, its default as `default`, or an [item] of
             that default directly, with no continuation after [module] plus `default`;
             `default.item`, module/exposure-collapsed `module.item` and existing public collapsed
             forms remain explicit paths, no `module.default.item` path is introduced, and
             direct-versus-collapsed or other ambiguity fails rather than precedence selecting;
             where `default.item` and a module-named collapsed `module.item` lawfully resolve to the
             same [default interface] [item], canonical source prefers the latter, both retaining
             identical [profile_base.integration.references.target identity]; `default.item` remains
             valid where no module-named path is available, this authoring preference being neither
             resolver precedence nor a validity prohibition; review reports the nonpreferred
             `default.item` as a non-error finding, visible in review output without failing an
             ordinary non-review check; no finding applies where the module-named path is
             unavailable, ambiguous, out of [canonical sight] or resolves to another target, or
             where the [reference] already uses the named or a valid bare form;
             after an [interface], a name designates one of its [item]s or the realization half of
             [profile_full.design.pair evidence]; an explicit or derived [alias] first segment
             supplies its target, with no later segment after a dependency, member [package],
             [module], [interface] or [item] [alias] except root-reachable [canonical exposure]s
             after a [package], a [module]'s provided [interface]s and exposed targets after a
             [module], one item after an [interface] and none after an [item]; every target and
             continuation is already visible in the declaring file, and an [alias] value or use
             prefix resolves by these same rules, another [alias], [edition alias] or unambiguous
             name supplying its first segment; in [layout.workspace decisions], with no bare [item]
             namespace, a leading unversioned member [package id], full stops included, or
             unambiguous member leaf names that member, later segments following only root-reachable
             [canonical exposure]s; elsewhere a public path begins with the current [package]'s name
             or an unambiguous dependency's default leaf, following only root-reachable
             [canonical exposure]s and continuing through the exposed [interface] to its [item]s, an
             exposed [default interface]'s [item]s available under every legal path; no public path
             traverses private [profile_base.foundation.unit] structure identified by
             [profile_base.integration.structure.unit identity]

  release tag      where a canonical [release]'s selected tag is written: the [grammar.release tag]
                   in a source table of the [grammar.lock], its [place] where written
  package hash     where a canonical selected-tree content digest is written: the `hash` of a
                   dependency table of the [grammar.lock], its [place] where written, computed as
                   the [layout.content hash] of exactly the selected [layout.package] tree
  lock       where a canonical [profile_base.integration.packages.lock evidence] is written: the
             [layout.lock] beside its root [layout.manifest], its entries the [grammar.lock]'s
             direct and transitive dependencies and sources; committed for the root's own checks, it
             holds the complete selected graph and takes precedence over fresh selection until
             explicit update, except that during workspace development it holds no entry for a
             dependency substituted at head from a workspace member; every external non-workspace
             dependency remains fully locked with real commit and content evidence; ordinary
             standalone checking fails rather than changing the lock when [grammar.manifest]s
             require another graph, while workspace checking supplies the declared at-head
             substitution context; an explicit stable update re-resolves stable [selector]s and
             changes only the lock, never advancing exact development state; an explicit
             development-branch update resolves that branch anew and changes its pseudo-version and
             lock; a commit-pinned development selection changes only through an explicit different
             [selector], and editing a direct [selector] re-resolves the lock; a dependent's release
             commit fills its full graph only after each dependency has a real committed, tagged and
             digest-verified release state, and that dependent is then tagged; when the [package]
             becomes a dependency its [grammar.manifest] joins the consumer's graph, its own lock
             supplying [source locator] hints alone while the consumer's lock governs
             [canonical version], full commit and [package hash]

  problem    what is wrong in a canonical [layout.package] or [layout.workspace], whoever finds it:
             a `requires:` rule of the [module]s providing a [layout.source file],
             [grammar.construct] or [item], or of these items, broken, at the [place] of each thing
             breaking it; what was written remains read as written under [grammar.slips] and
             [grammar.alignment.alignment slips], while breach of review practice is a reviewer or
             checker concern rather than this kind of problem
  open:
    native reference join  the concrete [occurrence discovery] and delegation join by which a marked
                           native [reference] in a canonical supplement reaches the selected native
                           provider, and native-to-canonical [occurrence]s join this realization,
                           remains open under [grammar.native reference];
                           [profile_base.integration.references.occurrence] and
                           [profile_base.integration.references.resolution] preserve the evidence
                           once a marker is supplied; no marker spelling or schema is stated

  impl [profile_base.integration.references]:
    occurrence  a discovered [reference], preserving its [grammar.reference] or marked native
                concrete form, designation, [place] and containing unit as evidence needed to
                revisit it
    reference sight    the authorization for a canonical [occurrence] to designate across canonical
                       file domains or a marked native boundary, derived from [canonical sight] and
                       the composed representation's declarations rather than [package] visibility
                       alone
    target identity    the [profile_base.foundation.identity] attributed by [structural path],
                       public [canonical exposure] path, fixed [edition alias] or [pair] identity; a
                       marked native target's identity is supplied by the selected native provider
    resolution  the target determination of an [occurrence] by [reference], including fixed edition
                bindings, [alias]es and public paths, with marked native target resolution delegated
                through [profile_base.integration.references.resolution], preserving
                [profile_base.integration.references.reference sight],
                [profile_base.integration.references.target identity] and
                [profile_base.integration.packages.dependency authorization] evidence
    fidelity    the declared quality of canonical [occurrence], sight, identity and [resolution]
                mappings: settled mappings mechanical, every inference, partial result and
                unsupported open join explicit
    uncertain finding  an explicit [problem] or recorded uncertainty at the affected [occurrence]
                       and [place], naming the ambiguous, incomplete, unsupported or suspected gap
                       and its open scope

  impl [profile_base.integration.structure]:
    unit identity      the stable [profile_base.foundation.identity] supplied for each [package],
                       [workspace], [module], [interface], [body] or other semantic unit, distinct
                       from the identity or location of its [layout.source file]
    attachment  the association of each canonical statement with its semantic unit through the
                explicit [package], [workspace], [module], [interface], [body], [item] and
                [decision] joins rather than coincident text or storage
    module mapping     [module] identification and statement [attachment] from the
                       [grammar.manifest], module list, directory, [grammar.lead]s and
                       [layout.source file]s
    interface mapping  [interface] identification and promise [attachment] from each public or
                       [layout.private header], including its kind, relations and included [item]s
    body mapping       [body] identification and implementation-choice [attachment] from each
                       [layout.body] file and its own front and [grammar.view]s
    item mapping       [item] identification from grammar [item]s and their [grammar.view]s:
                       canonical named statements supply [item] granularity, [decision]
                       [grammar.entry]es do not become design [item]s and no unstated local or
                       intermediate [grammar.construct] is invented
    design sight       the [canonical sight] of the owning [module] supplied for each declared
                       [module], [interface], [body] or [item] context, with [interface] and [body]
                       rules narrowing what its statements may rely on without making an artifact
                       the context
    uses        the visible units whose statements a context actually relies on through its
                [reference]s, other than those it provides, under
                [profile_base.integration.structure.uses]
    interface uses     the subset of [uses] landing on [interface]s
    interface kind     exactly the `consumer` or `provider` judgement written in an [interface]'s
                       [grammar.front]

  impl [profile_base.integration.packages]:
    package identity  [package id], stable independently of every [source locator]
    version   [canonical version], the canonical published-state identifier
    dependency mapping        each [profile_base.integration.packages.dependency mapping] declared
                              by a [package]'s [grammar.manifest], with its canonical [selector] and
                              target [package id]
    selected state    the exact [canonical resolution] of a [package] or dependency: selected
                      [canonical version] where present, full Git commit, source revision and
                      [package hash], never a [selector] alone
    lock evidence     the root's committed full-graph [lock], supporting rather than replacing its
                      recorded [selected state]
    exposure  [canonical exposure], identifying a whole [interface] without copying it
    public unit       [canonical public unit], carrying identity, exact content and locator under
                      the [selected state]
    dependency authorization  a declared [dependency mapping] authorizing [reference]s to another
                              [package]'s [canonical exposure]s and [canonical public unit]s;
                              neither public visibility nor selected content alone grants it

  impl [profile_full.intent]:
    decision collection   the stable identity-bearing collection attached to a [module], whose
                          occurrences occupy its optional [layout.decisions] and whose identity and
                          history survive changes to that file and its path
    owner attachment  the explicit ownership of one [decision collection] by exactly the [module]
                      whose directory holds its [layout.decisions], independently of storage
                      location supplying semantic identity
    decision occurrence   a [decision] discovered as a [grammar.entry], preserving its concrete
                          fields, [place], collection and owning [module] context
    reference occurrence  a [profile_base.integration.references.occurrence] standing in a
                          [decision occurrence] or [entry occurrence], including a bare
                          same-mnemonic [decision] ID and carrying the same collection, owner or
                          other attached-unit context
    entry occurrence  a [decision] or [workspace decision] discovered as a [grammar.entry],
                      preserving its concrete form, [place], collection or attached [workspace]
                      context
    entry identity    the stable ID read from an [entry occurrence]'s [grammar.entry], retaining its
                      spelling and collection or attached-unit context across artifact changes
    entry form        the active statement and fields or sole successor pointer of an
                      [entry occurrence], read exactly as its [grammar.entry] declares them
    field occurrence  a field of an [entry occurrence], preserving its field word, order, complete
                      text and contained [grammar.reference]s
    successor evidence    the successor ID and `*Superseded by*` spelling of a pointer-only
                          [entry form], with no judgement of its correctness
    former identity   the former ID and whole- or in-part relation in an [entry occurrence]'s
                      `*Formerly*` field, preserved as written
    writer role evidence  the text of an [entry occurrence]'s `*Taken by*` field, preserved without
                          treating it as a ratified verdict

  impl [profile_full.design]:
    relation evidence   an `implements` or `includes` declaration in a [grammar.front], preserving
                        its [relation name], [place], attached unit and supplied target, including
                        an invalid declaration
    implementation declaration  an explicit `implementation = "self"` or owning-body `implements`
                                declaration in a [grammar.front], preserving its spelling, [place]
                                and declared [interface] or [body] owner
    default relation    the relation of a [default interface] to its [module] from the
                        [layout.header]'s name and directory, preserving both identities and its
                        [place]
    pair evidence       a [pair] discovered under an `impl` [grammar.opener], preserving its
                        interface identity, both item identities, concrete form, [place] and
                        [attachment], including an incomplete or invalid declaration
    pair target identity        the [profile_base.foundation.identity] attributed to a [pair]'s
                                logical promise-and-realization target, distinct from either half's
                                identity
    view occurrence     a [grammar.view] discovered in a [layout.source file], preserving its
                        spelling, [place] and attached unit, including an unknown view kind
    view membership     the association of an [item] identity with its [view occurrence], preserving
                        declaration order and concrete attachment
    direction evidence  the `ensures:` or `requires:` spelling and attachment of a declared rule or
                        group in a [view occurrence], preserved without interpreting its force
    open evidence       the `open:` spelling, statement, [place] and attachment of a declared [item]
                        in a [view occurrence], without answering the question
    label occurrence    a [grammar.label] discovered at the end of an [item] or [grammar.entry],
                        preserving its exact spelling, [place] and attached item or
                        [profile_full.intent.entry identity]

  impl [profile_full.references]:
    alias declaration  an explicit file-local [alias] in a [grammar.front], preserving its local
                       spelling, qualified value, [place] and declaring unit without changing target
                       identity or visibility
    use declaration    an explicit `use` mapping in a [grammar.front], preserving its qualified
                       prefix, source continuation text, [place] and declaring unit
    alias resolution   the association of an explicit or derived [alias] with its already visible
                       target under [reference], retaining collision, cycle, ambiguity and
                       unresolved evidence
    edition identity   the exact [profile_full.references.edition identity] named by a
                       [grammar.manifest] or [grammar.workspace manifest], joined to the selected
                       [package]'s [canonical resolution] rather than a location or [selector] alone
    prelude selection  the omitted, empty or explicit-subset `prelude` declaration of one
                       [layout.source file], preserving its spelling, [place] and selected terminal
                       names without inheritance
    edition binding    one authoritative terminal spelling and opaque
                       [profile_base.integration.references.target identity] supplied for an
                       [edition identity], with no target meaning assigned by canonical
    selected bindings  the [edition binding]s selected for one [layout.source file] by its
                       [prelude selection], preserving terminal spelling and opaque
                       [profile_base.integration.references.target identity] for mechanical
                       [reference] [resolution]

  impl [profile_full.publication]:
    release evidence   a [release] declaration for a [package id], preserving its
                       [canonical version], exact [canonical resolution], [grammar.release tag],
                       [place] and source attachments
    selector evidence  a [selector] declaration in a [grammar.manifest], preserving its target
                       [package id], spelling, [place] and requested state without treating it as an
                       exact [selected state]
    source evidence    a [source locator] and its revision evidence in a [grammar.lock], kept
                       distinct from [package id] and preserving exact content or revision
                       identifiers
    distribution evidence    canonical [distribution], preserving exact [package hash],
                             [source locator] and delivery declarations without replacing
                             [canonical resolution] or requiring another ecosystem's lock
    workspace evidence       a [workspace] declaration in a [grammar.workspace manifest], preserving
                             its identity, concrete form, [place] and attached declarations without
                             making it a [package]
    membership evidence      the association of a [workspace] with each member [package] at its
                             declared [layout.path], preserving independent member declarations and
                             exact member associations
    workspace edition  the [profile_full.references.edition identity] applying to a [workspace]'s
                       own artifacts, independently of every member's edition
    workspace entries  the optional [workspace decision]s attached directly to a [workspace],
                       preserving each [profile_full.intent.entry identity], its fields,
                       [reference]s and [place] without attaching them to a member [module]'s
                       [canonical sight]
    coordinated publication  the shared-version and coordinated-release relations declared by a
                             [workspace] and its [release]s, preserving dependency publication order
                             without treating the [workspace] as a [package]

  impl [profile_full.composition]:
    profile declaration   the [canonical profile] declaration supplied for a [package], preserving
                          its supplied identity, [profile_full.references.edition identity],
                          concrete form, [place] and attached unit without inferring a native
                          profile
    capability selection  the selected [canonical profile] and the eight capabilities declared by
                          its root [grammar.front] for an actual canonical artifact operation; a
                          contract [reference] alone declares no selection
    mapping fidelity      the declared mechanical, inferred, reviewed, partial or unsupported
                          quality of each [canonical profile], realization or overlay mapping,
                          identifying every affected scope and gap
    assembly declaration  an [assembly] discovered at an authoritative source [package]'s top,
                          preserving its supplied identity, exact source state, [place] and attached
                          unit without assigning generation authority or concrete syntax
    target declaration    a derived-target declaration supplied through an [assembly], preserving
                          its identity, exact state, [place] and [attachment] without assigning
                          source authority or target semantics
    realization record    a supplied record joining an [assembly declaration], [target declaration]
                          or other source declaration to realized units, with [layout.target map]
                          remaining the open canonical carrier and exact states and mappings
                          preserved where supplied
    trace occurrence      a supplied trace attachment to a [realization record], preserving its
                          role, [place] and [profile_base.integration.references.occurrence]
                          evidence, with [grammar.native link] remaining the open canonical carrier
    overlay marker        a [layout.native overlay] discovered at a quollified native [package]'s
                          top, preserving its concrete spelling, [place] and attached unit without
                          imposing canonical metadata
    overlay declaration   the declarations carried by an [overlay marker], preserving supplied
                          [profile declaration], [profile_full.references.edition identity] and
                          co-located-unit attachments, with [grammar.native overlay] remaining open
```

## Rules

```
  ensures:
    join alone      these [item]s state no meaning their consumer owners do not, no file layout does
                    not and no notation grammar does not: each says where a canonical thing is
                    written, how the existing representation joins satisfy the [canonical profile],
                    or what is wrong where the parts meet
    canonical join  the [canonical profile] supplies its concrete visibility, notation, storage and
                    representation joins through [canonical sight], [reference],
                    [layout.source file], [grammar.construct] and these [item]s together, formally
                    implementing the eight provider contracts named in the [grammar.front] through
                    public [pair]s that are semantic mappings rather than software-production
                    [body]es; every settled canonical mapping declares mechanical
                    [profile_full.composition.mapping fidelity], open joins remain explicit and
                    unsupported rather than inferred, no adapter is required, and no native profile
                    acquires intent, rich or [profile_full.design.view occurrence] obligations from
                    this realization

  requires:
    one secret   every canonical [module] is drawn around one secret kept behind the [interface]s it
                 provides or implements, so changes for another reason and another secret have
                 another home; neither a file boundary nor a [package]'s hosting location supplies
                 that design boundary
    body sight   a canonical [interface]'s [reference]s land on no [body], [item] of one,
                 [decision], [module] implementing it or [module] using it; a [body] and [module]
                 [decision]s remain within their owning [module]'s [canonical sight], and no public
                 reader needs them
    same-name pair      every canonical [pair] explicitly joins same-named [item]s under an `impl`
                        [relation name] whose [interface] its holder implements; neither shared
                        spelling nor storage alone creates the relation, any promise may remain
                        unpaired, and no [body] [item] outside a [pair] bears the name of an [item]
                        of an [interface] its [module] implements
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
    canonical packages  no canonical [package] directory stands within another's, and a
                        [workspace]'s member [package]s remain separate under [layout.workspace]; no
                        native [profile_base.foundation.package] inherits this canonical storage
                        boundary

    listed       every [layout.path] of the [grammar.modules] writes one [module], every non-root
                 [module] is listed exactly once, and no [layout.path] is listed for the root
    placed       every [layout.source file] of a [layout.package] stands in a [module]'s directory,
                 and the [layout.workspace manifest] and any [layout.workspace decisions] stand at
                 their [workspace]'s top
    top stem     at the [layout.package]'s top, a [layout.body]'s and [layout.decisions]'
                 [layout.stem] is the [package]'s name
    root lead    the [layout.body] at the [layout.package]'s top holds no [grammar.lead]
    one module lead     at most one named [layout.header] or [layout.private header] of a [module]
                        holds `"module lead" = true`; where it has neither a [layout.body] nor a
                        default [layout.header], exactly one named header bears that declaration and
                        supplies its purpose and secret
    relations    every [relation name] names an [interface], an `impl` relation naming one its
                 [module] or consumer [interface] implements; a [body]'s `implements` names consumer
                 [interface]s its owning [module] provides, `default` included, and may name
                 provider [interface]s otherwise lawful under that [module]'s existing
                 [profile_base.integration.structure.design sight]; a public consumer [interface]'s
                 `implements` names provider [interface]s; `includes` observes same-kind inclusion;
                 [profile_full.design.relation evidence] and
                 [profile_base.integration.structure.interface kind] preserve each declaration, with
                 [profile_base.integration.structure.interface mapping] and
                 [profile_base.integration.structure.item mapping] identifying its participants

    public surface      every declared [canonical exposure] path identifies exactly one whole
                        [interface], though one may have several paths; every legal continuation to
                        an [item], including a [default interface]'s [item] under every legal path,
                        identifies exactly one item without facade or module-first precedence; only
                        root-reachable [canonical exposure]s form the [package]'s external surface,
                        no header or inclusion adding one implicitly; canonical public-reading
                        closure follows [canonical exposure]s and every ordinary [reference] in
                        exposed contracts or supplied declaration units recursively, directly
                        included [item]s and public [pair]s among them, through
                        [profile_base.integration.references.occurrence] and
                        [profile_base.integration.references.resolution] evidence joined to
                        [profile_base.integration.packages.exposure],
                        [profile_base.integration.packages.public unit],
                        [profile_base.integration.packages.dependency authorization] and
                        [profile_base.integration.packages.surface evidence], with no further
                        include or [profile_full.references.use declaration] and no closure edge
                        from an implementing [relation name]; each ordinary target is an [item] of a
                        same-package root-reachable [interface] or a declared dependency's
                        [public surface], an included [edition alias] instead resolving under its
                        named edition without a closure edge; no private, unexposed,
                        same-unit-private or declaration-only exception admits another target, and
                        an [alias] changes spelling alone; canonical public reading supplies each
                        [canonical public unit] as its identified [layout.source file], exact
                        content, locator and own [grammar.front], together with the [package]'s
                        named edition and public dependency declarations, so every [reference]
                        resolves from that collection and edition alone
    default leaves      every dependency's unversioned [package id] leaf is available as a default
                        local name throughout the depending [layout.package] without declaration
    alias scope  an explicit or derived [alias] applies only to its own [layout.header],
                 [layout.private header], [layout.body], [layout.decisions] or
                 [layout.workspace decisions], never to a sibling file or by [module], package or
                 workspace inheritance; every target is already visible there and the [alias] adds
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

  impl [profile_base.integration.references]:
  requires:
    occurrence discovery  every [reference] in canonical scope yields an [occurrence], including
                          ambiguous and unresolved ones; marked native [occurrence]s follow the open
                          native join, and unmarked prose invents no [occurrence]
    sight bounded     every cross-domain [occurrence] is authorized by [reference sight], no
                      unresolved or unauthorized crossing being presented as resolved
    resolved targets  every [occurrence] receives [profile_base.integration.references.resolution]
                      to its [target identity] wherever determined, under [canonical resolved];
                      ambiguity, incomplete evidence and unsupported delegation yield an
                      [uncertain finding], never an invented target or silent omission
    declared fidelity     every [occurrence], sight, identity and [resolution] mapping declares
                          [fidelity]; partial or unsupported quality yields an [uncertain finding]
                          and excuses no required obligation
    change evidence   [occurrence] discovery, [target identity] and
                      [profile_base.integration.references.resolution] locate every statement whose
                      target designation or meaning change needs review, every gap becoming an
                      [uncertain finding]; semantic rewriting judgement stays with consumer
                      semantics and review rather than this provider

  impl [profile_base.integration.structure]:
  requires:
    structural mappings  every canonical unit has [unit identity], every statement has [attachment],
                         and [module mapping], [interface mapping], [body mapping] and
                         [item mapping] together account for its structure; every included [item]
                         receives identity and statement mappings at [item mapping]'s declared
                         granularity, no artifact being confused with its unit
    visible structure    every declared semantic context has [design sight] covering its visible
                         units and [item]s, [uses] records actual reliance within it, and
                         [interface uses] remains the [interface] subset; neither visibility nor
                         reliance makes a [module] an [interface]
    exhaustive kinds     every mapped [interface] has exactly one [interface kind], consumer or
                         provider, read from its own declaration rather than inferred from syntax or
                         realization relations

  impl [profile_base.integration.packages]:
  requires:
    ecosystem authority  [package identity], [canonical version], [dependency mapping] and
                         [selected state] retain canonical [grammar.manifest], Git and resolver
                         authority; these algorithms impose no metadata mirror, universal resolver
                         or canonical rule on a native ecosystem
    exact selection      every selected [package] and dependency has [selected state] exact enough
                         to reconstruct the reviewed graph through [canonical resolution], with full
                         commit and content digest verification and no exactness waived for another
                         ecosystem's lockless form
    lock neutrality      [lock evidence] supports [selected state] under canonical rules without
                         making that format a requirement of another ecosystem or replacing its
                         resolver
    surface evidence     every [canonical exposure] and [canonical public unit] needed to read the
                         selected [public surface] is supplied exactly under [public surface], each
                         [canonical public unit] traceable by identity, exact content and locator to
                         its [selected state]
    authorized crossing  every package-crossing [reference] has [dependency authorization] through a
                         declared dependency and lands only on exposed [canonical public unit]s,
                         public visibility alone granting no authorization

  impl [profile_full.intent]:
  requires:
    collection identity  every [decision collection] retains its [profile_base.foundation.identity]
                         across changes to the artifacts carrying its occurrences, neither artifact
                         nor storage location supplying that identity
    explicit owners      every [decision collection] has [owner attachment] to exactly one owning
                         [module], independently of where its occurrences are carried
    intent occurrence discovery  every [decision] in canonical scope yields a [decision occurrence]
                                 and every [reference] in one a [reference occurrence], discovered
                                 and resolved with collection and owner context under
                                 [profile_base.integration.references.occurrence discovery],
                                 [profile_base.integration.references.resolution],
                                 [profile_base.integration.references.fidelity] and
                                 [profile_base.integration.references.uncertain finding]; this
                                 evidence judges no decision meaning, semantic correctness or
                                 required rewrite
    entry coverage       every [grammar.entry] in canonical scope yields an [entry occurrence],
                         every field a [field occurrence] and every [grammar.reference] in one a
                         [reference occurrence], with artifact, [place] and attached-unit context
                         preserved whether module-owned or workspace-attached, active or
                         pointer-only
    entry identity evidence      every [entry occurrence] receives [entry identity] and
                                 [entry form], including stable ID, active or pointer-only form and
                                 any [successor evidence] or [former identity], without judging
                                 those declarations or the decision's meaning
    field evidence       every [field occurrence] preserves its field word, order, complete text and
                         [reference occurrence]s under its [entry occurrence], with no field
                         normalized or omitted because its declaration is invalid
    entry uncertainty    missing, duplicate, ambiguous or unsupported [entry occurrence],
                         [entry identity], [entry form], [field occurrence], successor, former or
                         [writer role evidence] yields a
                         [profile_base.integration.references.uncertain finding] naming the affected
                         entry and open context

  impl [profile_full.design]:
  requires:
    relation completeness    every implements, includes, self, body, default and impl declaration in
                             canonical scope yields [relation evidence], an
                             [implementation declaration], a [default relation] or [pair evidence]
                             as applicable, including invalid, ambiguous and unresolved declarations
    implementation evidence  every [implementation declaration] and [default relation] preserves
                             explicit self, owning-body and default ownership evidence and exact
                             [attachment], with no legality judgement supplied here
    pair identity     every [pair evidence] joins its interface identity and both item identities
                      and receives [pair target identity] where determined; missing or ambiguous
                      halves yield a [profile_base.integration.references.uncertain finding], never
                      a [pair] inferred from shared spelling or location
    view coverage     every declared [grammar.view] yields a [view occurrence] and every declared
                      item attachment yields [view membership], including an unknown view kind,
                      which remains opaque
    rich markers      every direction, open and label marker yields [direction evidence],
                      [open evidence] or [label occurrence] with exact spelling and attachment
                      preserved
    rich uncertainty  missing, ambiguous or unsupported view, membership, direction, open or label
                      evidence yields a [profile_base.integration.references.uncertain finding]; no
                      rich promise is derived from base structure alone and no gap is silently
                      omitted

  impl [profile_full.references]:
  requires:
    alias coverage     every explicit [alias] yields an [alias declaration] and every declaration
                       derived from a [use declaration] is accounted for, including duplicates,
                       collisions and invalid targets as evidence
    use expansion      each explicit continuation of a [use declaration] maps to one local spelling
                       from its final segment, with no [alias] for the prefix, wildcard inference or
                       additional implicit continuation
    alias targets      every [alias resolution] resolves only an already visible target through
                       [profile_base.integration.references.reference sight],
                       [profile_base.integration.references.target identity] and
                       [profile_base.integration.references.resolution]; collisions, cycles,
                       ambiguity and unresolved targets yield a
                       [profile_base.integration.references.uncertain finding]
    edition exactness  every [edition identity] joins its named edition to [canonical resolution]
                       exact enough to recover its authoritative binding records, with no edition
                       inherited between independent [package] or [workspace] declarations
    binding authority  every [edition binding] is carried as a record of its named
                       [edition identity]'s authority; canonical neither invents a binding nor
                       enumerates or substitutes consumer targets
    selection completeness  every [layout.source file] receives [selected bindings] by applying its
                            omitted, empty or explicit-subset [prelude selection] to exactly the
                            bindings of its [edition identity], with unknown or duplicate selections
                            retained as explicit uncertainty
    binding opacity    every [edition binding] and [selected bindings] carries an opaque
                       [profile_base.integration.references.target identity] without interpreting
                       consumer meaning or creating a [profile_base.foundation.dependency],
                       [canonical sight] or [canonical exposure] edge

  impl [profile_full.publication]:
  requires:
    publication authority     release, selector, source, distribution and workspace declarations
                              retain their canonical owners, with [package id], [canonical version],
                              [dependency mapping] and [selected state] supplying base evidence;
                              this realization adds no metadata mirror or second resolver authority
    release exactness     every [release evidence] joins [package identity], [canonical version] and
                          exact [selected state]; [selector evidence] alone never supplies an exact
                          [release]
    source and integrity  every [source evidence] keeps location distinct from [package identity],
                          and [distribution evidence] carries exact content and integrity evidence;
                          [lock evidence] supports rather than replaces [exact selection]
    membership completeness   every member of [workspace evidence] yields [membership evidence] and
                              every member's independent edition declaration is preserved, with no
                              member inheriting [workspace edition] and no unlisted member invented
                              from storage alone
    workspace entry evidence  every supplied [workspace decision] yields
                              [profile_full.intent.entry occurrence] evidence attached through
                              [workspace entries], preserving fields and [reference]s while giving
                              no member [module] ownership or sight over it
    coordination evidence     every [coordinated publication] preserves shared-version and
                              coordinated release declarations and their stated dependency order,
                              without making [workspace evidence] a [package] or inferring an
                              undeclared release relation
    workspace uncertainty     unsupported, ambiguous or incomplete workspace, membership, edition,
                              entry or [coordination evidence] yields a
                              [profile_base.integration.references.uncertain finding] naming the
                              affected declaration and unsupported representation scope

  impl [profile_full.composition]:
  requires:
    declaration evidence    every supplied profile, edition and capability declaration is attached
                            to its [layout.source file], [place] and unit under
                            [profile_base.integration.structure.attachment]; no profile or
                            declaration identity is inferred from location or syntax alone
    selection evidence  every [capability selection] identifies the selected implementation and
                        supplied capabilities needed by an actual artifact operation, with missing
                        selection or capability explicit; referring to a provider contract requires
                        no selection
    fidelity evidence   every profile, realization and overlay mapping declares [mapping fidelity],
                        including mechanical, inferred and reviewed, partial or unsupported quality
                        and every gap; [mapping fidelity] excuses no required evidence
    realization attachment  every [assembly declaration], [target declaration], [realization record]
                            and [trace occurrence] preserves artifact, [place] and attached-unit
                            evidence under [profile_base.integration.structure.attachment],
                            including an unsupported concrete carrier
    realization exactness   every [realization record] preserves exact source and target states and
                            actual source-to-unit mappings; no source authority, target authority or
                            semantic conformance is inferred from a mapping alone
    trace evidence      every [trace occurrence] preserves its declared role and
                        [profile_base.integration.references.occurrence] evidence, with no
                        undeclared [profile_base.foundation.dependency] created by a trace
                        attachment
    unsupported realization evidence  an open or unsupported assembly, target, realization or trace
                                      carrier yields a
                                      [profile_base.integration.references.uncertain finding] rather
                                      than a fabricated declaration, map or trace
    overlay presence    every settled [overlay marker] in canonical scope yields exact spelling and
                        [attachment]; no canonical metadata, storage or inheritance rule is imposed
                        on its native carrier
    overlay declarations    every [overlay declaration] preserves supplied profile, edition and
                            co-located-unit attachments, with no replacement of native declaration
                            authority and no concrete schema invented where one is absent
    overlay uncertainty     unsupported, ambiguous or incomplete [overlay marker]s, declarations or
                            schema evidence yield a
                            [profile_base.integration.references.uncertain finding] naming the open
                            carrier and affected unit
```
