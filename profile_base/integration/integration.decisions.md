+++
prelude = []
+++
**INTEGRATION-1.** *Superseded by* INTEGRATION-4

**INTEGRATION-2.** *Superseded by* INTEGRATION-9

**INTEGRATION-3.** *Superseded by* INTEGRATION-10

**INTEGRATION-4.** *Superseded by* INTEGRATION-11

**INTEGRATION-5.** *Superseded by* INTEGRATION-9

**INTEGRATION-6.** *Superseded by* INTEGRATION-10

**INTEGRATION-7.** *Superseded by* INTEGRATION-10

**INTEGRATION-8.** *Superseded by* INTEGRATION-10

**INTEGRATION-9. Supply [structure.statement attachment]s, the [structure.module mapping]s of [foundation.module]s and [structure.item mapping]s of [foundation.item]s with whichever of the [foundation.item declaration] and [foundation.item implementation] each [foundation.item] carries told apart, and the [structure.implementation relation]s a representation shows, without semantic structural judgements.**
*Stated by* [integration.structure].
*Because* a provider needs to resolve the requested [foundation.reference] and supply exact statement evidence with the relations its representation shows, while canonical semantic declarations alone own unit identities, structural locators, interface kinds, design sight, uses and implementation legality.
*Accepting* [structure.statement attachment] independent of concrete form or authority, one [structure.module mapping] covering a [foundation.module]'s whole subtree, how a [foundation.module] nests [foundation.unit]s being the provider's own, the same [foundation.statement]s supplying an [foundation.item]'s two parts where the representation shows them coinciding, a [foundation.item]'s granularity as the representation supplying its statements declares it, every [structure.implementation relation] a [foundation.item] takes part in carrying the implementing [foundation.item]'s own [foundation.item implementation] as the [foundation.statement]s that carry it out, which [foundation.item]s a relation joins being the representation's own, no provider-owned selection or dispatch, and [structure.structural mappings] alone reporting an [structure.uncertain mapping], never an empty result where the requested [foundation.reference] designates no [foundation.module] or [foundation.item].
*Rejected* provider-assigned semantic unit identities, structural locators, interface kinds, design sight or uses; a separate mapping for an interface or a body, or a standalone projection item duplicating the [structure.module mapping] and [structure.item mapping] or conflating extraction with semantic pairs; one shared attachment term concealing canonical realization attachments from statement evidence; identity merged by coincident names, paths or locators; canonical mirrors of every construct; attachment treated as fact authority, derived-target status or realization completeness; abstract consumer interfaces or multiple consumer bodies inferred from what a representation shows; and provider judgements of implementation legality or realization status.

**INTEGRATION-10.** *Superseded by* INTEGRATION-12

**INTEGRATION-11. Supply representation-neutral [references.occurrence]s, each with the [references.target identity] a provider attributes or an [references.uncertain target], over a requested [references.source scope] and [references.target scope], as the evidence semantic closed change runs on.**
*Stated by* [integration.references].
*Because* closed change is only as good as the [references.occurrence]s a provider discovers, and a designation whose [foundation.target] it cannot establish must be reported rather than left silently unresolved.
*Accepting* a [references.target identity] attributed under the supplying representation's own visibility and scope rules rather than semantic design sight or [foundation.package] authorization, a provider's identity of a [foundation.target] rather than a semantic [foundation.unit] identity, exactly one such identity established within the [references.target scope] for each [references.occurrence] or an [references.uncertain target] naming the occurrence, its candidate [foundation.target]s and what remains open, a provider's evidence being exact or such a finding for what no means establishes, and a requested [references.source scope] and [references.target scope] for every action.
*Rejected* a separate resolution or sight item beside the [references.target identity], or separate design and intent resolution semantics; canonical or native occurrence markers in this neutral contract; [foundation.package] crossing authorization owned here; provider-owned semantic identity, sight, rewrite or publication judgements; an evidence method and coverage vocabulary stated in this interface, one flat value or two, or a persistent mapping-kind-by-scope registry; and a partial coverage reported as a value, leaving the consumer to widen the search.

**INTEGRATION-12. Narrow the packages provider to the exact-state evidence of a [foundation.package]: its [packages.identity], its [packages.version], the [foundation.artifact]s of its [packages.state], its [foundation.dependency]s and the [packages.profile version] that produced them, or a [packages.uncertain package].**
*Stated by* [integration.packages].
*Because* closed change, realization, transfer of fact authority and design each run against an exact state that only the provider reading it can supply, the [packages.version] being a fact of a [foundation.package] in its ecosystem that the same reading supplies, every requested form being read under its ecosystem's own rules and a [packages.selector] needing selection, the ecosystem's resolver deciding, where any other [foundation.reference] designates one [foundation.package] that mapping only reads, while semantic publication of a [foundation.package], declarations and directional findings have semantic homes and must not become provider obligations.
*Accepting* an ecosystem-owned Package URL as a [packages.identity] distinct from a semantic one, a [packages.selector] designating a [foundation.package] by a requirement and fixing no [packages.state] by itself, also the input [packages.select package] takes, [packages.map package] reading a [foundation.reference] that designates a [foundation.package] exactly, the caller holding the root and a path [foundation.dependency] as designations, and [packages.select package] returning what [packages.map package] takes, the [foundation.reference] that designates exactly the [foundation.package] a [packages.selector] selects under its ecosystem's own rules, a [packages.version] under which a [foundation.package] is published and selected, a label that never makes a [packages.state] exact and is not the provider's own [packages.profile version], a [packages.state] whose [foundation.artifact]s are each exact under their own ecosystem's evidence and which a caller hands on as the scope of the other interfaces' actions, a [packages.profile version] covering whatever the profile takes to run and whose form is the implementer's own, each [foundation.dependency] returned with the [foundation.reference] that designates it and mapped only by a caller's own call, and nothing said of what a provider keeps between operations.
*Rejected* the former mixed semantic `pkg:quoll` identity, semantic version, dependency, exposure, publication, realization-declaration and realization-status surface; the former surface of visibility and public shape, member resolution, profile and tool state, bounded operations and operation-local realization evidence; provider-assigned semantic identity or realization findings; semantic exact states duplicated into native locks; a mandatory lock or a universal resolver; a rule of its own for exact selection beside a [packages.state] that is already exact; and exact state evidence omitted from realization operations.

**INTEGRATION-13. State the abstract [finding.uncertain] once in a fourth, small consumer interface of [integration], [integration.finding], and let each of the three provider interfaces state its own kind: [references.uncertain target], [structure.uncertain mapping] and [packages.uncertain package].**
*Stated by* [integration.finding].
*Because* the three provider interfaces need one home for the finding they share, which no representation has, and distinct names where one implementer pairs several of them.
*Accepting* each kind naming only what its own interface was asked for, `profile_full` left free to cite the abstract finding or state kinds of its own, and the general names fix, which would let one implementing interface carry same-named items of several provider interfaces, staying a separate ticket.
*Rejected* the abstract finding in [foundation.default]; and three same-named findings, one per provider interface.
