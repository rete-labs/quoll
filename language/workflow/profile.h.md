+++
kind = "consumer"
"module lead" = true
prelude = ["package", "module", "interface", "decision"]
+++
Representation-neutral interpretation and selection: [semantic profile]s and their selectable [layer]s, [representation profile]s and [native profile]s, required base and separate optional full [provider capabilities], [operational selection], current structural and exact [native evidence], declared [profile fidelity] limits, [semantic delta]s and [bounded inputs].

## Structure

```
  defines:
    semantic profile  a versioned interpretation of [profile_base.foundation.artifact]s in selected
                      consumer semantics, stating the limits of that interpretation and supplying
                      every declaration its selection requires without changing the selected
                      meanings
    layer  a named semantic scope a [semantic profile] selects, with only the semantics and
           principles that scope makes applicable; it is no fixed stack of representation,
           publication or rich semantic obligations
    representation profile  a concrete [semantic profile] supplying visibility, notation, storage
                            and representation mappings for its selected [layer]s, with explicit
                            optional or required profile-specific principles that neither restate
                            nor weaken shared ones
    native profile    a [representation profile] supplying native identities and opaque locators,
                      exact native member, profile and tool state, base occurrence and structural
                      evidence, and bounded native reads and writes for
                      [profile_full.composition.realization member]s; Quoll declarations own
                      [semantics.design.unit] identities, [interface] kinds,
                      [semantics.design.sight] and [semantics.design.uses],
                      [profile_full.composition.realization attachment]s and
                      [profile_full.composition.realization] findings, and native candidates supply
                      evidence rather than those semantic judgements

    semantic delta    the [interface]s, [semantics.design.body]s, [decision]s and other
                      [semantics.design.unit]s a change affects, classified by a [semantic profile]
                      independently of how [profile_base.foundation.artifact]s divide or combine
                      them; its evidence is exact or an explicit uncertainty within the profile's
                      declared limits, so physical co-location alone joins neither ownership nor
                      contract and [semantics.design.implementation]
    profile adapter   optional external operational access to [profile_base.foundation.artifact]s
                      under a [representation profile]: observing, checking, extracting or modifying
                      them, or supplying target-specific operational guidance and tooling; the
                      [semantic profile] retains every semantic mapping and judgement, and the
                      adapter returns only declared [native evidence] with explicit uncertainty and
                      declared evidence limits
    profile identity  the identity and exact selection evidence of a [semantic profile]: current
                      [profile_full.composition.profile declaration] and
                      [profile_full.publication.edition identity] evidence supplies its declared
                      [profile_base.foundation.identity] and language [semantics.graph.edition],
                      while [profile_base.integration.packages.profile version] identifies the exact
                      supplying profile and whatever it takes to run; a shared [native profile] may
                      be a versioned [package] whose own [module]s and [decision]s state its
                      mappings, and a first project-local profile may remain structured [decision]s
  open:
    profile discovery  the concrete discovery and invocation mechanics through which a workflow
                       finds and calls a [semantic profile], which wait for the first consumer
                       needing them
    framework rules    what a framework, as [semantics.graph.role] has it, declares over the
                       [module]s implementing its [interface]s, including profile-specific kinds and
                       rules and any additional rich [semantics.rich.view]s with their statement and
                       responsibility semantics, naming rules and intended readers; both remain open
                       and impose no [semantics.rich.view] on a structural-only [native profile]
```

## Rules

```
  requires:
    profile semantics      every [semantic profile] owns the consumer interpretation of its selected
                           representations, including semantic identities, [interface] kinds,
                           [semantics.design.sight] and [semantics.design.uses]; a [semantic
                           profile] interpreting Quoll publication evidence maps
                           [semantics.graph.exposure]s, [semantics.graph.public unit]s,
                           [semantics.graph.dependency]s and ecosystem-owned [package] metadata
                           through [profile_full.publication], with [profile_full.naming] supplying
                           local designation evidence; a [native profile] instead declares native
                           syntax, locators, mappings and evidence limits and supplies no semantic
                           publication or consumer judgement, while toolchains and [profile
                           adapter]s may consume or implement profile operations without owning
                           these mappings
    provider capabilities  every [native profile] implements [profile_base.integration.references]
                           and [profile_base.integration.structure], every obligation of each in
                           full; one participating in
                           [profile_full.composition.realization] operations also implements
                           [profile_base.integration.packages] in full, supplying exact native
                           member, profile and tool evidence and bounded native reads and writes;
                           the Quoll [representation profile] implements [profile_full.intent],
                           [profile_full.design], [profile_full.naming], [profile_full.publication]
                           and [profile_full.composition] in full, while each remains separately
                           optional for another profile and no [native profile] is required to
                           implement recorded-choice intent, semantic publication or any other full
                           capability; an optional provider obligation stands in a separate provider
                           [interface], discovered and evolved as its own capability, never as an
                           unsupported obligation of a required one; referring to any provider
                           contract requires no [semantics.design.provider implementation], while an
                           actual artifact operation requires a selected
                           [semantics.design.provider implementation] supplying its capability under
                           [semantics.design.provider backed]
    operational selection  an operation, under [semantics.design.provider backed], selects its
                           operational [semantics.design.provider implementation] through current
                           [profile_full.composition.profile declaration]s and the capabilities each
                           candidate implements, with
                           [profile_base.integration.packages.profile version] and exact
                           [profile_base.integration.packages.state] evidence identifying the
                           selected provider and its artifacts; native candidates identify
                           possibilities but neither make that selection nor judge
                           [semantics.design.implementation] legality, a
                           [profile_full.composition.profile declaration] alone selects none, and no
                           composition declaration supplies a capability-selection result or
                           protocol
    provider mapping  a [native profile] resolves opaque native locators through current
                      [profile_base.integration.structure.module mapping] and its own
                      [semantics.decisions.module tree] and module-relative rules, returning
                      [profile_base.integration.structure.statement attachment],
                      [profile_base.integration.structure.item mapping] and
                      [profile_base.integration.structure.implementation relation] evidence or
                      [profile_base.integration.structure.uncertain mapping], together with base
                      [profile_base.integration.references.occurrence] and
                      [profile_base.integration.references.target identity] evidence established by
                      [profile_base.integration.references.resolve],
                      [profile_base.integration.references.check] and
                      [profile_base.integration.references.find] within caller-supplied
                      [profile_base.integration.references.source scope] and
                      [profile_base.integration.references.target scope], and with
                      [profile_base.integration.structure.scoped reads] bounding structural reads;
                      [semantics.design.sight], [semantics.design.uses], [interface] kinds,
                      [semantics.design.implementation] legality, [semantics.graph.exposure],
                      [semantics.graph.dependency] and [profile_full.composition.realization]
                      findings remain semantic interpretations, and neither native visibility nor
                      reliance makes a parent [module] an [interface]
    profile fidelity  a [semantic profile] declares the limits of each applicable mapping and
                      guarantee, with operations supplying exact evidence or explicit uncertainty
                      for affected [semantics.design.unit] or [semantics.design.item] scopes rather
                      than a persistent default-and-exception matrix; these declarations never
                      permit omission of an obligation required by [provider capabilities]; where
                      rich semantics apply, an unsupported obligation prevents a claim of full
                      [semantics.rich.fidelity], and [semantics.rich.conformance evidence] never
                      completes a [semantics.rich.semantic surface] by itself; a structural-only
                      [native profile] acquires no [semantics.rich.view] or rich semantic obligation
                      from this declaration
    native evidence   native compilers and tools supply candidate [semantics.reference.reference],
                      native dependency and [semantics.design.implementation] relations; semantic
                      review establishes their identities, kinds, [semantics.design.sight],
                      [semantics.design.uses], [profile_base.foundation.target] meanings and
                      correctness, with each incomplete-evidence uncertainty recorded through the
                      applicable base uncertain result; native dependencies create no
                      [semantics.graph.dependency], syntactic success is not semantic correctness,
                      and [profile_base.integration.references.occurrence] or
                      [profile_base.integration.references.target identity] evidence for changed
                      spelling or [profile_base.foundation.target] meaning supplies no
                      provider-owned judgement of which statements need rewriting
    external roles    no [native profile] or [profile adapter] is a built-in [module] of the
                      language or a mandatory separate product; a workflow uses only the
                      capabilities it needs, and one distribution may carry several
    bounded inputs    legal [semantics.design.sight] is only an upper bound: every generating or
                      reviewing task receives only the [interface]s, [semantics.design.body]s,
                      [decision]s and [semantics.graph.dependency] context it needs; every provider
                      read is limited to the [profile_base.foundation.artifact]s its caller supplies
                      and every native write to the operation's supplied write set; native
                      visibility and review may provide partial enforcement, whose limits the
                      [semantic profile] declares rather than claiming repository access is bounded
                      by compiler visibility alone
    semantic ownership     contract and cross-module choices belong to contract review and
                           [semantics.design.body] choices to implementation review even where one
                           native [profile_base.foundation.artifact] holds both; a [semantic delta],
                           not file ownership, bounds each review, and a question visible outside
                           the [module] returns to the contract owner and person
```
