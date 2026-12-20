+++
kind = "consumer"
implements = ["graph"]
prelude = ["module", "interface", "item", "decision", "uses"]
+++
Representation-neutral publication and trust interpreted from base [profile_base.integration.packages] and [profile_base.integration.references] evidence together with full [profile_full.design], [profile_full.naming], [profile_full.publication] and [profile_full.composition] evidence: [package] [profile_base.foundation.identity], exact state and integrity, [version]s and [release]s, [dependency] requirements, [workspace]s and [edition]s, local [use] and [alias] declarations, authoritative [prelude binding]s, and root-reachable [exposure]s and [public reference]s.

## Structure

```
  package id        the globally namespaced, location-independent, unversioned `pkg:quoll`
                    [profile_base.foundation.identity] of a semantic
                    [profile_base.foundation.package], established as
                    [profile_base.integration.packages.identity] by
                    [profile_base.integration.packages.map package] and stable across hosting,
                    mirror and storage-location moves; native ecosystem identities are the same base
                    [profile_base.integration.packages.identity] notion for
                    [profile_full.composition.realization member]s rather than alternative forms of
                    this semantic identity
  package    a [profile_base.foundation.package] with its [package id] and name, whose exact
             designation [profile_base.integration.packages.map package] reads as
             [profile_base.integration.packages.identity],
             [profile_base.integration.packages.version] where one exists,
             [profile_base.integration.packages.state] and [profile_base.foundation.dependency]s,
             each with its designating [profile_base.foundation.reference], together with the
             [profile_base.integration.packages.profile version] that produced the evidence; exactly
             one [decisions.module tree], whose root is the [package] itself, bears its name and
             states its purpose and boundary; and a surface of public paths reachable from that
             root, which alone cross its bounds, adding publication, versioning, trust and
             [profile_base.foundation.dependency] semantics without a second design history or
             decision-ID space
  exposure   an explicit [exposure] alias declared by a [module], associating a name or path with
             one whole [interface] within its [design.sight] and carried by
             [profile_full.publication.exposure]: every [item] of that [interface], one included
             whole among them, is readable through it; the [exposure] alias identifies the same
             [interface] and creates no [profile_base.foundation.unit] or [item], while an
             intermediate [exposure]
             becomes externally public only through a chain reaching the [package] root; an
             unidentified, ambiguous, partial or unsupported [exposure] yields
             [profile_base.integration.finding.uncertain] and no claim of a complete public surface

  version    the ecosystem-owned [profile_base.integration.packages.version] under which a [package]
             is published and selected, distinguishing that published state from every other state
             of the same [package id]
  selector   an ecosystem-owned [profile_base.integration.packages.selector] requirement for a
             [package], designating it by a requirement rather than an exact selection and fixing no
             [profile_base.integration.packages.state] or selected
             [profile_base.foundation.identity] by itself; its interpretation and any compatible
             requirement combination remain under that ecosystem's rules
  source locator    the ecosystem-owned [profile_full.publication.source locator] of one selection
                    of a [package id], joining its [selector] to where it is found and at which
                    revision, distinct from that [package id] and changing independently when
                    hosting or storage moves; an unestablished
                    [profile_full.publication.source locator] yields
                    [profile_base.integration.finding.uncertain]
  distribution      delivery of a [package]'s content under its ecosystem's publication and
                    integrity rules, carried by [profile_full.publication.distribution evidence],
                    with exact content evidence able to verify the same exact state independently
                    of a mutable location or mirror and unestablished
                    [profile_full.publication.distribution evidence] yielding
                    [profile_base.integration.finding.uncertain]

  workspace  a [profile_base.foundation.workspace] gathering [package]s by one declaration,
             discovered as [profile_full.publication.workspace evidence] with positive
             [profile_full.publication.membership evidence] for each member: it is no
             [profile_base.foundation.unit] or [package], bears no
             [profile_base.foundation.identity] and publishes no [package] itself; each member
             remains independently readable and fetchable, member and [workspace] artifacts name
             their own independent [profile_full.publication.edition identity] without inheritance,
             and workspace-owned [decision]s attach directly to the [workspace] rather than a member
             [module], concerning its membership and shared-version or ordered [release]s alone
             through ordinary [profile_full.publication.release evidence] and
             [profile_full.publication.membership evidence]; no member is inferred from storage
             alone, and a declaration whose [profile_full.publication.workspace evidence] or
             [profile_full.publication.membership evidence] is unestablished yields
             [profile_base.integration.finding.uncertain]
  dependency        a [profile_base.foundation.dependency] declared by a
                    [profile_base.foundation.reference] in metadata its ecosystem owns and returned
                    with that [profile_base.foundation.reference] by
                    [profile_base.integration.packages.map package]: a [selector] states a
                    requirement, while an exact [profile_base.foundation.reference] designates one
                    [package] directly; the declaration is the same for an external consumer and a
                    [workspace] member, and only explicit supported tooling may substitute the
                    member's working tree at head, never a hidden location rewrite or context that
                    changes a fetched [package]'s meaning
  release    publication of one [package] at one [version] under its ecosystem's mechanics,
             discovered as [profile_full.publication.release evidence]; members may share a
             [version] or publication order through ordinary
             [profile_full.publication.release evidence] and
             [profile_full.publication.membership evidence] while retaining each member's own
             [package id], exact state and publication authority; unestablished
             [profile_full.publication.release evidence] yields
             [profile_base.integration.finding.uncertain]
  resolution        selection of the exact state of a [dependency] within its ecosystem's own
                    subgraph: where its designating [profile_base.foundation.reference] is a
                    [selector], [profile_base.integration.packages.select package] returns the exact
                    designating [profile_base.foundation.reference] and
                    [profile_base.integration.packages.map package] then reads that
                    [profile_base.foundation.reference], while an already exact designation goes
                    directly to [profile_base.integration.packages.map package], each returning
                    [profile_base.integration.packages.uncertain package] where its exact result is
                    not established; the resolver remains authoritative, and the selected [package
                    id], [version] where one exists, [profile_base.integration.packages.state],
                    [source locator] and exact content evidence identify a reproducible consumer
                    state, incompatible states may coexist, and no selection changes silently
  lock       an optional ecosystem-owned [lock] or equivalent exact-state
             [profile_base.foundation.artifact] supporting the exact direct-and-transitive
             [profile_base.integration.packages.state]s of one consuming root's [resolution]; its
             form and authority remain ecosystem-owned, and another exact-state form serves where no
             [semantics.graph.lock] exists

  use        one whole explicit prefix-and-continuations mapping in a
             [profile_base.foundation.artifact], discovered as
             [profile_full.naming.use declaration]: its continuations yield local
             [profile_full.naming.alias]s, including an empty result, while an unsupported or
             ambiguous mapping yields [profile_base.integration.finding.uncertain]; it declares no
             [dependency], [exposure] or new [profile_base.foundation.target]
  alias      an artifact-local [profile_full.naming.alias] declared explicitly or derived from a
             [use], interpreted from [profile_full.naming.alias resolution] preserving its complete
             source declaration and established
             [profile_base.integration.references.target identity] or explicit
             [profile_base.integration.finding.uncertain]; explicit and derived [alias]s share one
             [profile_full.naming.alias resolution], and duplicates, collisions, cycles or
             unresolved [profile_base.foundation.target]s choose no
             [profile_base.foundation.target] by spelling or precedence
  prelude binding   one authoritative association of a terminal spelling with its consumer
                    [profile_base.foundation.target], published by the language definition and
                    selected for each [profile_base.foundation.artifact] through
                    [profile_full.naming.prelude names] from the exact state identified by
                    [profile_full.publication.edition identity]: exactly `module` → [module],
                    `interface` → [interface], `item` → [item], `uses` → [uses], `workspace` →
                    [workspace], `package` → [package] and `decision` → [decision]; an omitted
                    selection yields that inventory, an empty selection none and an explicit subset
                    only its selected spellings, each with its opaque
                    [profile_base.integration.references.target identity]; an unknown, duplicate,
                    missing, ambiguous or unresolved selection yields
                    [profile_base.integration.finding.uncertain], and a spelling or
                    [profile_base.foundation.target] changes only with the language [version]
  edition    the language definition at one [version], itself a [package], whose
             [profile_base.foundation.identity] a source [package]'s or [workspace]'s own artifacts
             name to fix what the language's terms mean in that source;
             [profile_full.publication.edition identity] joins that declaration to the definition's
             [profile_base.integration.packages.identity] and exact
             [profile_base.integration.packages.state], from which
             [profile_full.naming.prelude names] supplies each artifact's selection without
             assigning its consumer meaning; an [edition] whose exact state no means establishes
             yields [profile_base.integration.packages.uncertain package], and the definition is
             written in the [edition] that is its own [version]
  role       what a [package] is to those around it: a library, one others depend on; a framework, a
             library whose provider [interface]s its users implement and which owns the flow calling
             them; and a system, one no other depends on
  package sight     the [design.sight] of a [module] in a [package], adding each [dependency]'s
                    surface and, as wholes, the [module] or [package] providing something visible;
                    no [workspace] [decision] enters it
  public reference  a [semantics.reference.reference] designating a [package] as a whole or a
                    root-reachable [exposure] and its [item]s through a package-qualified public
                    address, within one [package] or across a declared [dependency];
                    [profile_base.integration.references.occurrence],
                    [profile_base.integration.references.target identity] or
                    [profile_base.integration.references.uncertain target] evidence, established by
                    [profile_base.integration.references.resolve], identifies its designation under
                    [profile_full.publication.dependency authorization]; its complete designation
                    has one established [profile_base.foundation.target] or explicit uncertainty
                    for every reader, a published address carries the exact [version] or immutable
                    exact state, and it is not an internal [semantics.reference.reference] with a
                    removable [package] prefix
  public unit       an identified [profile_base.foundation.unit] supplied through a root-reachable
                    [exposure] for exact reading of a public surface, whose exact content and place
                    [profile_full.publication.exposure] carries under
                    [profile_base.integration.packages.state], traceable to its [package]'s
                    [resolution]; it need not be a file
```

## Rules

```
  abstract publication  [package id], [version], [distribution] and [resolution] state
                        publication, source [profile_base.foundation.identity] and exact selected
                        content without prescribing a concrete file syntax or one ecosystem's
                        selection algorithm
  requires:
    self-contained    a [package]'s meaning and [dependency] declarations rest on its own source,
                      its [edition] and its [dependency]s' public surfaces alone, never on its
                      originating [workspace], an inherited [version], a hidden local location or a
                      publication transformation; explicit at-head substitution changes no fetched
                      [package]'s declarations or meaning
    public closure    every ordinary [semantics.reference.reference] in a root-reachable
                      [exposure]'s contract or supplied declaration [profile_base.foundation.unit],
                      including one brought in directly by [interface] inclusion, lands on an [item]
                      of a root-reachable exposed [interface] of the same [package] or on a
                      [dependency]'s public surface; closure follows [exposure]s and those ordinary
                      [semantics.reference.reference]s recursively, no inclusion alone creating a
                      public [exposure] alias or private [profile_base.foundation.target] becoming
                      exposed implicitly; a [profile_full.design.structural locator] creates no
                      [exposure], [design.sight], [dependency] or [public closure] edge, is not a
                      [public reference], and changes no ordinary
                      [semantics.reference.reference]; an implementing relation or an
                      edition-authority [prelude binding] adds no ordinary [uses] or closure edge,
                      while ordinary [semantics.reference.reference]s in a public [design.pair]
                      close with their contract
    workspace decision scope  a [workspace] [decision] acquires no bare [item] namespace: its
                              ordinary [semantics.reference.reference]s resolve through member
                              [package]s and their root-reachable [exposure]s under
                              [public reference], never through member-[module] [design.sight]
    package names     every declared [exposure] path, public or intermediate, identifies exactly one
                      [profile_base.foundation.target], though one [profile_base.foundation.target]
                      may have several paths, never a [module] or [item]
                      [profile_base.foundation.target]; every legal continuation to an [item],
                      including a [design.default interface]'s [item] under every legal [exposure]
                      alias, identifies exactly one [item], and no facade or module-first precedence
                      resolves a collision; names by which [dependency] surfaces are designated are
                      unique wherever no explicit distinguishing name is supplied
    dependency alone  a [dependency] makes a surface visible and never itself claims another
                      relation; a design-time contract [dependency] supplies no runtime artifact,
                      and no relation alone establishes that an implementation keeps its promises
```
