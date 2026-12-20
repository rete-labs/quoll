+++
kind = "consumer"
prelude = ["package", "module", "interface", "item", "decision"]
+++
Operational composition across [workflow.profile.representation profile]s: one [semantic overlay] owning [realization declaration]s and representation-only [realization attachment]s, specialized [native reference]s, current [profile_full.composition.target mapping]s, independently identified [native publication]s, exact [realization state]s and directional [realization evidence], ordinary semantic [public reference]s and [public closure], generic [public reading], and [contract placement] over Quoll and native representations.

## Structure

```
  defines:
    realization composition  one named [profile_full.composition.realization] of a semantic
                             [package], with cooperating
                             [profile_full.composition.realization member]s; alternative
                             [profile_full.composition.realization]s have distinct
                             [profile_full.composition.realization alias]s, while members of one
                             composition may use different profiles
    realization declaration  the semantic [package]'s authoritative declaration of a
                             [realization composition], interpreted from
                             [profile_full.composition.realization declaration] and
                             [profile_full.composition.realization member evidence]; it creates no
                             ordinary [semantics.graph.dependency] and requires no Quoll-specific
                             native addition
    realization attachment   a semantic [item]'s representation-only declaration joining it to its
                             native [profile_full.composition.realization], interpreted from
                             [profile_full.composition.realization attachment] and always consuming
                             the selected native [profile_base.foundation.target] and whole,
                             contract or implementation role through
                             [profile_full.design.structural locator] evidence; enclosing context
                             may supply the default selection and an explicit selector refines it,
                             never omitting that evidence, with missing, ambiguous or unsupported
                             [profile_base.integration.references.target identity] or role evidence
                             yielding [profile_base.integration.finding.uncertain]; it is distinct
                             from [realization declaration] and
                             [profile_base.integration.structure.statement attachment] and creates
                             no [semantics.graph.exposure], [semantics.graph.dependency] or
                             [profile_full.composition.fact authority]
    native reference    a semantic-source [profile_full.composition.native reference] designating a
                        native [profile_base.foundation.target] under its selected
                        [profile_full.composition.realization]; base
                        [profile_base.integration.references.occurrence] and
                        [profile_base.integration.references.target identity] evidence or
                        [profile_base.integration.finding.uncertain] supplies its result, while the
                        designation creates no [realization attachment], semantic
                        [semantics.design.unit], [semantics.graph.exposure],
                        [profile_base.integration.structure.statement attachment] or cross-package
                        [semantics.graph.dependency]
    realization status  directional evidence of how far a selected native
                        [profile_full.composition.realization] carries out a semantic
                        [profile_base.foundation.unit]'s required promises in a declared scope:
                        `full`, every such promise realized with supporting evidence and no known
                        breach; `partial`, at least one realized and every gap or breach named;
                        `unrealized`, none realized, whether no
                        [profile_full.composition.realization] was selected or the selected one
                        supplies none; or `unknown`, checking not performed or evidence insufficient
    realization evidence     the derived semantic evidence of one check, generation, review or
                             [semantics.graph.release] operation, joining an exact semantic
                             [semantics.graph.resolution] to exact
                             [profile_base.integration.packages.state] and
                             [profile_base.integration.packages.profile version] evidence returned
                             by [profile_base.integration.packages.map package] for a selected
                             [realization composition] and its members, or their absence where none
                             is selected; it reports affected scopes and findings, each scope's
                             [realization status] and every affected promise, gap or breach, without
                             becoming an ordinary [semantics.graph.dependency], a compatibility
                             symmetry or a new resolver

    semantic overlay    a semantic `pkg:quoll` [package] owning its purpose, boundary and
                        [realization declaration]s, whose Quoll and native-attached statements form
                        one [semantics.decisions.module tree]; all overlay additions belong to it,
                        no native [profile_full.composition.realization] requires a Quoll-specific
                        addition, and no synthetic [semantics.graph.public unit] or [interface] is
                        created where none is declared
    realization state   the exact operation-local view of the independent semantic
                        [semantics.graph.dependency] and native dependency graphs for one consuming
                        root and selected [realization composition], carried by
                        [realization evidence]; it joins exact semantic and native states without
                        adding a cross-layer [semantics.graph.dependency], re-resolving either
                        subgraph or requiring a persistent registry, and unavailable exact evidence
                        remains explicit uncertainty
    native publication  a native [package] member with the
                        [profile_base.integration.packages.identity], [semantics.graph.version] and
                        [semantics.graph.release] mechanics its own ecosystem requires; separately
                        selected [native publication]s of one semantic design have separate
                        identities and [semantics.graph.release] mechanics, while their derived
                        [semantics.design.unit]s hold no [profile_full.composition.fact authority];
                        their exact states enter [realization evidence], while their
                        [semantics.design.unit] mappings enter current
                        [profile_full.composition.target mapping]s; neither relation is an ordinary
                        [semantics.graph.dependency] or proof of conformance, and a
                        [realization declaration] covers no [semantics.design.unit] its mappings do
                        not join
    package sight       the [semantics.graph.package sight] composed for a semantic design context
                        from each contributing representation's declarations: the visible semantic
                        [semantics.design.unit]s and [item]s retain their explicit
                        [profile_base.foundation.identity] and
                        [profile_base.integration.structure.statement attachment], and no coincident
                        name, filename or directory merges them
    public reference    an ordinary [semantics.graph.public reference] whose
                        [profile_base.integration.references.occurrence] may be read under any
                        selected [workflow.profile.semantic profile]: every
                        [profile_base.foundation.target] is a semantic [semantics.design.unit] or
                        [item], [profile_base.integration.references.resolve] supplies
                        [profile_base.integration.references.target identity] or
                        [profile_base.integration.references.uncertain target] evidence, and
                        [profile_full.publication.dependency authorization] authorizes every
                        semantic [package] crossing; a [native reference] supplies representation
                        evidence but creates no public semantic path or
                        [semantics.graph.dependency], while a [realization attachment] always
                        supplies [profile_full.design.structural locator] evidence for its selected
                        [profile_base.foundation.target] and role and native resolution may supply
                        [profile_base.integration.structure.statement attachment], without creating
                        a raw-native public path, [semantics.graph.exposure] or cross-package
                        [semantics.reference.reference]; unmarked prose creates no formal
                        [semantics.reference.reference], and a [workflow.profile.semantic profile]
                        claiming full [workflow.profile.profile fidelity] for
                        [profile_base.foundation.reference] mapping flags every suspected
                        designation in that prose for review rather than silently ignoring it
  open:
    realization evidence carrier  the concrete persistent or output carrier of [realization
                                  evidence], which waits for a consumer demonstrating that the
                                  operation's reconstructible evidence must be stored or published
```

## Rules

```
  requires:
    attachment authority        every [realization declaration] belongs to the semantic [package]
                                and names each intended [realization composition]; every
                                [realization attachment] belongs to the semantic [item] it joins to
                                a native [profile_full.composition.realization]; a native
                                [profile_base.foundation.artifact] may carry discoverable
                                realization output, but no native [profile_base.foundation.artifact]
                                owns a competing attachment relation or needs a Quoll-specific
                                addition, and a [native reference] creates neither attachment kind
    composition identity        one [profile_full.composition.realization alias] names one
                                cooperating composition rather than one alias per
                                [profile_full.composition.realization member]; alternative
                                [profile_full.composition.realization]s remain distinct, each member
                                retains its [profile_base.integration.packages.identity] and
                                independent exact state, and adding an alternative
                                [profile_full.composition.realization] does not rewrite the semantic
                                history or require an existing unaliased [realization attachment] or
                                [native reference] to select the first
                                [profile_full.composition.realization]
    independent resolution      semantic requirements, [semantics.graph.resolution] and
                                [semantics.graph.lock]s govern only semantic states, while native
                                requirements, resolution and locks govern only native states; a
                                [realization declaration] carries no exact native revision and
                                neither graph gains an ordinary [semantics.graph.dependency] on the
                                other
    operation evidence  every actual [profile_full.composition.realization] check, generation,
                        review or [semantics.graph.release] supplies reconstructible
                        [realization evidence] for its exact semantic and any selected native
                        states, reporting only affected scopes and findings; no persistent
                        [realization evidence] registry or exhaustive project-wide status matrix is
                        required, and an unresolved or ambiguous
                        [profile_full.composition.realization],
                        [profile_full.composition.realization member] or
                        [profile_full.composition.target mapping] binding yields explicit
                        uncertainty rather than an implicit default
    directional status  every checked affected scope receives its semantic-to-native
                        [realization status] with supporting evidence and every affected promise,
                        gap or breach named; [semantics.graph.version] matching, attachment or a
                        mapping alone never proves `full` [profile_full.composition.realization], no
                        global compatibility claim follows, and an existing
                        [semantics.design.implementation] without native
                        [profile_full.composition.realization] is `unrealized`, not abstract
    positive target membership  positive membership in each current
                                [profile_full.composition.target mapping] determines which native
                                [semantics.design.unit]s are derived and bounds the operation's
                                write set, while unlisted native [semantics.design.unit]s remain
                                authoritative outside that mapping and a native-authoritative
                                [interface] needed by a derived [semantics.design.body] is an input
                                outside that write set; neither a [realization attachment] nor a
                                [profile_full.composition.target mapping] alone transfers
                                [profile_full.composition.fact authority] or proves full
                                [profile_full.composition.realization]
    unit composition    a semantic [package] retains one [semantics.decisions.module tree] and the
                        [semantics.decisions.decision authority] of each composed [module] across
                        Quoll and native representations; explicit semantic structure and
                        [realization attachment]s let their statements contribute through
                        [profile_base.foundation.identity] and
                        [profile_base.integration.structure.statement attachment], with no parallel
                        semantic [semantics.design.unit], [decision] history or native [package]
                        identity created by representation or storage coincidence
    contract placement  the semantic [package] owns every public identity and
                        [semantics.graph.exposure] while each maintained fact has exactly one
                        [profile_full.composition.fact authority] in Quoll-authoritative or
                        native-authoritative statements; a semantic [item] attached to native public
                        contract statements may hold that authority at [item] or fact granularity
                        where the selected profile supplies exact contract reading and semantic
                        equivalence, Quoll rules retain promises native form cannot express,
                        implementation choices remain in the [semantics.design.body], and authority
                        transfer ends the previous authoritative [semantics.design.unit]'s authority
                        for transferred facts without requiring deletion of its
                        [semantics.design.unit] or text, preserves identities,
                        [semantics.graph.exposure]s and [decision] history through explicit
                        [decision] migration and before/after public-surface comparison; behavioral
                        [profile_full.composition.realization] alone does not authorize that
                        transfer, and no fact is maintained in both homes
    public reading      a public reader or its [workflow.profile.profile adapter] starts from a
                        semantic [package]'s named [semantics.graph.edition], identified exactly by
                        [profile_full.publication.edition identity], and root-reachable
                        [semantics.graph.exposure]s, follows those [semantics.graph.exposure]s and
                        the ordinary [semantics.reference.reference]s of exposed contracts under
                        [profile_full.publication.dependency authorization], and collects the
                        ordinary [semantics.graph.public closure] established by supplied evidence
                        as [semantics.graph.public unit]s with [semantics.design.unit]
                        [profile_base.foundation.identity], locators, their own representation
                        declarations and public [semantics.graph.dependency] declarations; each
                        selected [workflow.profile.semantic profile] reads the semantic
                        [semantics.design.unit]s it supplies, every collected
                        [semantics.reference.reference] resolves from this collection and the named
                        [semantics.graph.edition] alone through
                        [profile_base.integration.references.resolve], no private [module],
                        [semantics.design.body], [decision] or author-only [semantics.design.sight]
                        enters the reading, and missing, ambiguous or unsupported
                        [profile_base.integration.references.occurrence],
                        [profile_base.integration.references.target identity] or
                        [profile_base.integration.packages.state] evidence leaves
                        [profile_base.integration.finding.uncertain] and no claim of a complete
                        surface
    public closure      every ordinary [public reference] in the collected public surface lands on
                        an [item] of a root-reachable exposed [interface] or a declared semantic
                        [semantics.graph.dependency]'s public surface, with base
                        [profile_base.integration.references.occurrence],
                        [profile_base.integration.references.target identity],
                        [profile_base.integration.references.uncertain target] and
                        [profile_base.integration.finding.uncertain] supplying explicit evidence;
                        unresolved or unauthorized crossings fail explicitly, native visibility and
                        dependencies add no edge, same-kind inclusion under
                        [semantics.design.includable] alone publishes no [semantics.graph.exposure]
                        alias, [semantics.design.implementation] relation names add no ordinary
                        closure edge, ordinary [semantics.reference.reference]s in public
                        [semantics.design.pair]s close with their contract, and no derived binding
                        copy becomes a reading authority
    independent exactness       semantic and native resolvers and exact-state evidence each govern
                                their own dependency graph alone; an operation's [realization state]
                                joins their exact states through [realization evidence] without
                                re-resolving either graph, adding a cross-layer
                                [semantics.graph.dependency] or duplicating either a semantic
                                [semantics.graph.lock] or a native lock, and reports explicit
                                uncertainty where no reproducible exact join is available
```
