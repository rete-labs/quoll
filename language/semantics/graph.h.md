+++
kind = "consumer"
implementation = "self"
prelude = ["module", "interface", "item", "decision", "uses"]
+++
Representation-neutral publication and trust interpreted from base [profile_base.integration.packages] and [profile_base.integration.references] evidence together with full [profile_full.references] and [profile_full.publication] evidence: [package] [profile_base.foundation.identity], exact state and integrity, [version]s and [release]s, [dependency] requirements, [workspace]s and [edition]s, authoritative [prelude binding]s, and root-reachable [exposure]s and [public reference]s.

## Structure

```
  package id       the globally namespaced, location-independent, unversioned
                   [profile_base.foundation.identity] of a [profile_base.foundation.package] under
                   its ecosystem's rules, carried by
                   [profile_base.integration.packages.package identity] and stable across hosting,
                   mirror and storage-location moves
  package          a [profile_base.foundation.package] with its [package id] and name, identified by
                   [profile_base.integration.packages.package identity] and read at an exact
                   [profile_base.integration.packages.selected state]; exactly one
                   [decisions.module tree], whose root is the [package] itself, bears its name and
                   states its purpose and boundary; and a surface of public paths reachable from
                   that root, which alone cross its bounds, adding publication, versioning, trust
                   and [profile_base.foundation.dependency] semantics without a second design
                   history or decision-ID space
  exposure         an explicit alias declared by a [module], associating a name or path with one
                   whole [interface] within its [design.sight] and carried by
                   [profile_base.integration.packages.exposure]: every [item] of that [interface],
                   one included whole among them, is readable through it; the alias identifies the
                   same [interface] and creates no [profile_base.foundation.unit] or [item], while
                   an intermediate [exposure] becomes externally public only through a chain
                   reaching the [package] root

  version          the ecosystem-owned state identifier under which a [package] is published and
                   selected, carried by [profile_base.integration.packages.version] and
                   distinguishing that published state from every other state of the same
                   [package id]
  selector         an ecosystem-owned requirement for a [package], carried by
                   [profile_full.publication.selector evidence] and carrying no selected
                   [profile_base.foundation.identity]; its interpretation and any compatible
                   requirement combination remain under that ecosystem's rules
  source locator   the ecosystem-owned location of one selection of a [package id], carried by
                   [profile_full.publication.source evidence], distinct from that [package id] and
                   changing independently when hosting or storage moves
  distribution     delivery of a [package]'s content under its ecosystem's publication and integrity
                   rules, carried by [profile_full.publication.distribution evidence], with exact
                   content evidence able to verify the same exact state independently of a mutable
                   location or mirror

  workspace        the unnamed [profile_base.foundation.unit] of maintenance and publication
                   coordination, discovered as [profile_full.publication.workspace evidence]:
                   [package]s kept at head together through
                   [profile_full.publication.membership evidence], each independently readable and
                   fetchable and naming its own independent
                   [profile_full.references.edition identity]; the workspace's own artifacts use
                   [profile_full.publication.workspace edition] without inheritance by a member,
                   optional [profile_full.publication.workspace entries] attach directly to the
                   workspace rather than a member [module], and
                   [profile_full.publication.coordinated publication] records shared-version and
                   dependency-order declarations; it publishes no [package] itself, and its
                   [decision]s bind [semantics.graph.workspace] membership and coordinated
                   publication alone
  dependency       a [profile_base.foundation.dependency] declared by a [selector] in metadata its
                   ecosystem owns and identified by
                   [profile_base.integration.packages.dependency mapping]; the declaration is the
                   same for an external consumer and a [workspace] member, and only explicit
                   supported tooling may substitute the member's working tree at head, never a
                   hidden location rewrite or context that changes a fetched [package]'s meaning
  release          publication of one [package] at one [version] under its ecosystem's mechanics,
                   discovered as [profile_full.publication.release evidence]; coordinated [release]s
                   recorded by [profile_full.publication.coordinated publication] may give members
                   one shared [version] while retaining each member's own [package id], exact state
                   and publication authority
  resolution       selection of the exact state of a [dependency] within its ecosystem's own
                   subgraph, whose resolver remains authoritative and whose outcome is
                   [profile_base.integration.packages.selected state]: the selected [package id],
                   [version] where one exists, [source locator] and exact content evidence identify
                   a reproducible consumer state, incompatible states may coexist, and no selection
                   changes silently
  lock             optional [profile_base.integration.packages.lock evidence] from an ecosystem's
                   own lock or equivalent record supporting the exact direct-and-transitive states
                   of one consuming root's [resolution]; its form and authority remain
                   ecosystem-owned, and another exact-state form serves where no
                   [semantics.graph.lock] exists

  prelude binding  one authoritative association of a terminal spelling with its consumer
                   [profile_base.foundation.target], published by the language definition as
                   [profile_full.references.edition binding] evidence: exactly `module` → [module],
                   `interface` → [interface], `item` → [item], `uses` → [uses], `workspace` →
                   [workspace], `package` → [package] and `decision` → [decision]; a spelling or
                   [profile_base.foundation.target] changes only with the language [version]
  edition          the language definition at one [version], itself a [package], whose
                   [profile_base.foundation.identity] a source [package] names to fix what the
                   language's terms mean in that source; [profile_full.references.edition identity]
                   joins that declaration to the definition's exact selected state and authoritative
                   [prelude binding]s, from which [profile_full.references.selected bindings]
                   supplies each artifact's selection without assigning their consumer meaning; the
                   definition is written in the [edition] that is its own [version]
  role             what a [package] is to those around it: a library, one others depend on; a
                   framework, a library whose provider [interface]s its users implement and which
                   owns the flow calling them; and a system, one no other depends on
  package sight    the [design.sight] of a [module] in a [package], adding each [dependency]'s
                   surface and, as wholes, the [module] or [package] providing something visible; no
                   [workspace] [decision] enters it
  public reference  a [semantics.reference.reference] designating a [package] as a whole or a
                    root-reachable [exposure] and its [item]s through a package-qualified public
                    address, within one [package] or across a declared [dependency];
                    [profile_base.integration.references.occurrence] and
                    [profile_base.integration.references.resolution] identify its designation under
                    [profile_base.integration.packages.dependency authorization]; its complete
                    designation has one target for every reader, a published address carries the
                    exact [version] or immutable exact state, and it is not an internal
                    [semantics.reference.reference] with a removable [package] prefix
  public unit      an identified [profile_base.foundation.unit] supplied through an [exposure] for
                   exact reading of a public surface, carried by
                   [profile_base.integration.packages.public unit] with content and a locator
                   traceable to its [package]'s [resolution]; it need not be a file
```

## Rules

```
  ensures:
    abstract publication  [package id], [version], [distribution] and [resolution] state
                          publication, source [profile_base.foundation.identity] and exact selected
                          content without prescribing a concrete file syntax or one ecosystem's
                          selection algorithm
  requires:
    self-contained        a [package]'s meaning and [dependency] declarations rest on its own
                          source, its [edition] and its [dependency]s' public surfaces alone, never
                          on its originating [workspace], an inherited [version], a hidden local
                          location or a publication transformation; explicit at-head substitution
                          changes no fetched [package]'s declarations or meaning
    public closure        every ordinary [semantics.reference.reference] in a root-reachable
                          [exposure]'s contract or supplied declaration
                          [profile_base.foundation.unit], including one brought in directly by
                          [interface] inclusion, lands on a [item] of a root-reachable exposed
                          [interface] of the same [package] or on a [dependency]'s public surface;
                          closure follows [exposure]s and those ordinary
                          [semantics.reference.reference]s recursively, no inclusion alone creating
                          a public alias or private [profile_base.foundation.target] becoming
                          exposed implicitly; an implementing relation or an edition-authority
                          [prelude binding] adds no ordinary [uses] or closure edge, while ordinary
                          [semantics.reference.reference]s in a public [design.pair] close with
                          their contract
    package names         every declared [exposure] path, public or intermediate, identifies exactly
                          one target, though one target may have several paths; every legal
                          continuation to a [item], including a [design.default interface]'s [item]
                          under every legal alias, identifies exactly one [item], and no facade or
                          module-first precedence resolves a collision; names by which [dependency]
                          surfaces are designated are unique wherever no explicit distinguishing
                          name is supplied
    dependency alone      a [dependency] makes a surface visible and never itself claims
                          implementing, generated-from, binding, tracing, conformance or provenance;
                          a design-time contract [dependency] supplies no runtime artifact, and no
                          relation alone establishes that an implementation keeps its promises
```
