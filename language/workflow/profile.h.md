+++
kind = "consumer"
implementation = "self"
"module lead" = true
prelude = ["package", "module", "interface", "decision"]
+++
Representation-neutral interpretation and selection: [semantic profile]s and their selectable [layer]s, [representation profile]s and [native profile]s, full required [provider capabilities] and separate optional ones, mapping [profile fidelity], exhaustive [native interface kinds], [native evidence], [semantic delta]s and [bounded inputs].

## Structure

```
  semantic profile      a versioned interpretation of [profile_base.foundation.artifact]s in
                        selected consumer semantics, stating the limits of that interpretation and
                        supplying every declaration its selection requires without changing the
                        selected meanings
  layer                 a named semantic scope a [semantic profile] selects, with only the semantics
                        and principle applicability that scope declares; it is no fixed stack of
                        representation, publication or rich semantic obligations
  representation profile  a concrete [semantic profile] supplying visibility, notation, storage and
                          representation mappings for its selected [layer]s, with explicit optional
                          or required profile-specific principles that neither restate nor weaken
                          shared ones
  native profile        a [representation profile] interpreting native
                        [profile_base.foundation.artifact]s through minimal provider integration and
                        mapping their evidence into selected consumer semantics; it may compose
                        native [profile_base.foundation.artifact]s with co-located canonical
                        statements, while a native-only system needs no separate Quoll surface

  semantic delta        the [interface]s, [semantics.design.body]s, [decision]s and other
                        [profile_base.foundation.unit]s a change affects, classified by a
                        [semantic profile] independently of how [profile_base.foundation.artifact]s
                        divide or combine them; the classification declares whether it is
                        mechanical, inferred or partial, so physical co-location alone joins neither
                        ownership nor contract and implementation
  profile adapter       optional external operational access to [profile_base.foundation.artifact]s
                        under a [representation profile]: observing, checking, extracting or
                        modifying them, or supplying target-specific operational guidance and
                        tooling; the profile retains every semantic mapping,
                        [profile_base.integration.structure.interface kind] judgement and
                        [workflow.profile.profile fidelity] claim, and the adapter owns none
  open:
    profile identity    the versioned [profile_base.foundation.identity] and language
                        [semantics.graph.edition] under which a [semantic profile] participating in
                        a [profile_base.foundation.package] and its per-unit selections are declared
                        and discovered; [profile_full.composition.profile declaration] and
                        [profile_full.references.edition identity] supply neutral declaration
                        evidence, while a shared [native profile] may be a versioned [package] whose
                        own [module]s and [decision]s state its mappings, a first project-local
                        profile may remain structured [decision]s, and the concrete
                        [profile_base.foundation.identity], discovery and selection joins wait for
                        the first consumer needing them
    framework rules     what a framework, as [semantics.graph.role] has it, declares over the
                        [module]s implementing its [interface]s, including profile-specific kinds
                        and rules and any additional rich [semantics.rich.view]s with their
                        statement and responsibility semantics, naming rules and intended readers;
                        both remain open and impose no [semantics.rich.view] on a structural-only
                        [native profile]
```

## Rules

```
  requires:
    profile semantics     every [representation profile] states how its representation exposes
                          [module]s, [interface]s, [semantics.design.body]s, [decision]s and
                          [semantics.reference.reference]s; where it supplies publication semantics
                          it also maps [semantics.graph.exposure]s, [semantics.graph.public unit]s,
                          [semantics.graph.dependency]s and ecosystem-owned [package] metadata;
                          toolchains and [profile adapter]s may consume or implement profile
                          operations but do not own these mappings
    provider capabilities  every [native profile] implements [profile_base.integration.references]
                           and [profile_base.integration.structure], every obligation of each in
                           full; one serving a quollified native [package] also implements
                           [profile_base.integration.packages] in full; canonical alone implements
                           [profile_full.intent], [profile_full.design], [profile_full.references],
                           [profile_full.publication] and [profile_full.composition] in full, while
                           each remains separately optional for another profile and no
                           [native profile] is required to realize recorded-choice intent or any
                           other full capability; an optional provider obligation stands in a
                           separate provider [interface], discovered and evolved as its own
                           capability, never as an unsupported obligation of a required one;
                           referring to any provider contract requires no
                           [semantics.design.provider realization], while an actual artifact
                           operation requires a selected [semantics.design.provider realization]
                           supplying its capability under [semantics.design.provider backed]
    provider mapping      a [native profile] maps those capabilities into selected consumer
                          semantics rather than implementing the consumer ontology, workflow, rich
                          semantics, [decision]s or intent one-to-one;
                          [profile_base.integration.structure.design sight] supplies visible
                          [profile_base.foundation.unit]s and [profile_base.foundation.item]s for
                          each declared semantic design context at [profile_base.foundation.unit] or
                          [profile_base.foundation.item] level, never
                          [profile_base.foundation.artifact] level, preserving profile-specific
                          visibility and declared [profile fidelity]; for a [module] context it
                          supplies [semantics.design.sight], including non-interface parent context;
                          [profile_base.integration.structure.uses] records actual reliance on
                          visible [profile_base.foundation.unit]s other than those the context
                          itself provides, whether or not they are [interface]s, and
                          [profile_base.integration.structure.interface uses] remains the
                          [interface] subset; neither visibility nor reliance makes a parent
                          [module] an [interface]
    profile fidelity      each [workflow.profile.semantic profile] declares which mappings and
                          guarantees are mechanical, agent-inferred and reviewed, partial or
                          unsupported, with [profile_full.composition.mapping fidelity] carrying the
                          declared quality and gaps of profile, realization and overlay mappings;
                          these describe the quality of supplied mappings, never permission to omit
                          an obligation required by [provider capabilities]; where rich semantics
                          apply, an unsupported obligation prevents a claim of full
                          [semantics.rich.fidelity], and [semantics.rich.conformance evidence] never
                          completes a [semantics.rich.semantic surface] by itself; a structural-only
                          [native profile] acquires no [semantics.rich.view] or rich semantic
                          obligation from this declaration
    native interface kinds  every native [interface] receives an exhaustive
                            [profile_base.integration.structure.interface kind] judgement through
                            declared profile conventions, canonical supplements or reviewed
                            inference; mechanical conventions need no native markers, reviewed
                            inference carries explicit [profile fidelity] and records each
                            uncertainty where partial, no [interface] is unclassified, and neither
                            native syntax nor a realization relation alone establishes the judgement
    native evidence       native compilers and tools supply candidate
                          [semantics.reference.reference] and [semantics.graph.dependency] sites;
                          semantic review establishes their coverage,
                          [profile_base.foundation.target] meanings and correctness, with each
                          incomplete-evidence uncertainty recorded; syntactic success is not
                          semantic correctness, and
                          [profile_base.integration.references.occurrence discovery] for changed
                          spelling or [profile_base.foundation.target] meaning supplies no
                          provider-owned judgement of which statements need rewriting
    external roles        no [native profile] or [profile adapter] is a built-in [module] of the
                          language or a mandatory separate product; a workflow uses only the
                          capabilities it needs, and one distribution may carry several
    bounded inputs        legal [semantics.design.sight] is only an upper bound: every generating or
                          reviewing task receives only the [interface]s, [semantics.design.body]s,
                          [decision]s and [semantics.graph.dependency] context it needs; native
                          visibility and review may provide partial enforcement, whose limits the
                          [semantic profile] declares rather than claiming repository access is
                          bounded by compiler visibility alone
    semantic ownership    contract and cross-module choices belong to contract review and
                          [semantics.design.body] choices to implementation review even where one
                          native [profile_base.foundation.artifact] holds both; a [semantic delta],
                          not file ownership, bounds each review, and a question visible outside the
                          [module] returns to the contract owner and person
```
