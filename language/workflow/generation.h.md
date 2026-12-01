+++
kind = "consumer"
implementation = "self"
prelude = ["workspace", "package", "module", "interface", "item", "decision"]
+++
Generation over authoritative and derived [profile_base.foundation.unit]s, interpreting neutral [profile_full.composition.assembly declaration], [profile_full.composition.target declaration], [profile_full.composition.realization record] and [profile_full.composition.trace occurrence] evidence: [source] and [target] authority, [generation activity] and exact [provenance], bounded [projection], ticketed [realization], [assembly], [target map]s, [view closure], directional [trace link]s and [trace index]es, and profile-neutral [backend orchestration] through a [generation backend].

## Structure

```
  source              a [profile_base.foundation.unit] insofar as it is authoritative for the
                      maintained facts it owns, whether a person or an agent writes it and whether
                      it has an implementation output; each such fact has one [source]
  target              a [profile_base.foundation.unit] insofar as it is derived from authoritative
                      [source]s and is not independently authoritative for their facts, with a
                      [profile_full.composition.target declaration] supplying neutral declaration
                      evidence where one exists; it is authoritative only for choices explicitly
                      delegated to it and may change incrementally within those bounds without
                      becoming a second [source]; this derived-unit role is not a
                      [profile_base.foundation.target], which is what a
                      [semantics.reference.reference] designates
  generation activity  every local agent-authored modification of a [profile_base.foundation.unit],
                       whether authoritative or derived; the activity alone makes no
                       [profile_base.foundation.unit] a [source] or [target]
  provenance          the authoritative [source] [profile_base.foundation.unit]s of a [target] and
                      the mappings between their [profile_base.foundation.unit]s, sufficient to
                      revisit the [target] when a [source] changes; it distinguishes the
                      source-realizing [workflow.profile.representation profile], the
                      target-realizing [workflow.profile.representation profile], and the
                      operational adapter, backend and tool [semantics.graph.version]s as separate
                      exact facts, and one profile fills both realization roles only where it
                      genuinely interprets both; this is neither an ordinary reliance relation nor a
                      claim of independent implementation or conformance
  derived view        a scoped [target] derived from [source] [profile_base.foundation.unit]s
                      supporting a proposal and its [workflow.generation.realization] without
                      becoming a second current implementation [source]; it is non-authoritative at
                      extraction, while an accepted design delta may direct a change to the [source]

  generation backend  one profile-neutral external capability composing
                      [workflow.profile.profile adapter]s to read authoritative [source]s and
                      produce or update authoritative and derived [profile_base.foundation.unit]s
                      under [workflow.profile.representation profile]s; several coordinated
                      [package]s may implement it; each backend and operational tool has an exact
                      [semantics.graph.version]
  target support      external reusable native libraries and build or runtime facilities used by
                      generated [target]s, whether quollified and generated or independently
                      authored; the umbrella need not denote the framework [semantics.graph.role]
  target binding      a reusable realization for one [target] supplied by [target support]: a
                      [module] implementing a provider [interface], using native facilities directly
                      where they keep its promises and adapting semantic differences otherwise; a
                      platform built-in needs no artificial native [package] or
                      [workflow.composition.native overlay], and the binding is no ordinary
                      [semantics.graph.dependency] or per-consumer inference

  assembly            an authoritative [source] [package]'s declaration of its intended derived
                      [target]s, discovered as [profile_full.composition.assembly declaration]
                      evidence where supplied: per [workflow.generation.target] and configuration,
                      which [module]s and [interface]s participate, which implementations or
                      [target binding]s serve them, and which [workflow.generation.target]
                      [workflow.profile.representation profile] and [generation backend] choices
                      apply; it mirrors no generated native [profile_base.foundation.unit], and a
                      [package] has one exactly where it declares derived [target]s; an ephemeral
                      [derived view] likewise has an [assembly] only where it declares
                      [workflow.generation.target]s of its own; [generation activity] is the agents'
                      work from this declaration, while native compilation, testing and packaging
                      remain native tooling
  projection          derivation of a bounded canonical Quoll [derived view] at an exact base
                      [semantics.graph.version] or immutable [semantics.graph.resolution], supported
                      by [profile_base.integration.packages.selected state]: the
                      [generation backend] and [workflow.profile.profile adapter]s select the
                      [module]s, public [interface]s, [semantics.design.body]s, [decision]s and
                      [semantics.graph.dependency] context needed for a proposed change; each
                      surviving projected [profile_base.foundation.unit] retains its [source]
                      [profile_base.foundation.identity] and authority, while an agent may split,
                      merge, rename or reframe [item]s into [semantics.rich.view]s with no
                      one-to-one source-item mapping and every transformed result carries exact
                      [provenance] to all contributing [source] [profile_base.foundation.unit]s; its
                      mechanical, agent-inferred, omitted and lossy information is explicit;
                      surviving facts are referenced rather than duplicated where practical,
                      [workflow.profile.profile fidelity] may be partial, and byte-for-byte
                      reconstruction of the base is neither required nor evidence of semantic
                      [workflow.profile.profile fidelity]
  realization         implementation of an accepted design delta as coherent implementation tickets
                      and per-[profile_base.foundation.unit] source-to-target mappings, with actual
                      mappings preserved by [profile_full.composition.realization record] evidence:
                      each ticket realizes a coherent part and runs its required conformance and
                      dependent-review checks; work tracking records ordering and completed,
                      deferred and conflicted [profile_base.foundation.unit]s, while current
                      [provenance] records only what has actually been realized; a rebase compares
                      the proposal's exact base with the new authoritative state, revisits affected
                      [semantics.reference.reference]s and [decision]s through
                      [profile_base.integration.references.occurrence] and
                      [profile_base.integration.references.resolution] evidence, and regenerates or
                      revises the remaining delta rather than blindly replaying text patches; direct
                      and ephemeral workflows follow these same rules, and a change spanning
                      [package]s uses their states and diffs, coordinated [workspace] [decision]s,
                      tickets and per-unit [provenance], with no first-class change [package]
  target map          the persistent [workflow.generation.realization] record for a [target]
                      [package], interpreted from [profile_full.composition.realization record]
                      evidence: its exact [source] state, native [profile_base.foundation.unit]s and
                      contracts, source-to-unit [provenance], authority, [realization] state and
                      [semantics.reference.reference]s to target-local [decision] collections;
                      [provenance] records the source-realizing and target-realizing
                      [workflow.profile.representation profile] [workflow.profile.profile identity]s
                      and [semantics.graph.version]s separately, together with the operational
                      [workflow.profile.profile adapter], [generation backend] and other tool
                      [semantics.graph.version]s; native locators remain profile-interpreted, and
                      the record describes actual [workflow.generation.realization] rather than
                      owning [source] semantics or [semantics.graph.dependency]
                      [semantics.graph.resolution]; a mixed [package] maps its derived
                      [profile_base.foundation.unit]s alone, an authoritative native [package] with
                      no derived [profile_base.foundation.unit]s carries none, and an ephemeral
                      [derived view] may carry this base and [workflow.generation.realization]
                      mapping temporarily, retiring it with the [workflow.generation.derived view]
  view closure        completion of a [projection] and its [realization]: accepted [decision]s move
                      to the [module]s owning surviving authoritative
                      [profile_base.foundation.unit]s, retaining IDs and move history and
                      retargeting their [semantics.reference.reference]s to surviving [item]s;
                      rejected alternatives survive in those [decision]s, and
                      [semantics.rich.open question]s return to their owning authoritative [item]s
                      or the work tracker; only the minimal co-located canonical contract or
                      decision-bearing [item] needed to carry an accepted choice is added where no
                      surviving [item] can carry it; the [derived view], its derived-only links and
                      its temporary [target map] leave the current
                      [workflow.composition.mixed graph], its exact base and proposal remaining in
                      work history rather than becoming hidden semantic context
  trace link          a directional, versioned [semantics.graph.public reference] from a native
                      realization, test or [decision] to the public requirement or [interface]
                      [item] it implements, checks or traces, with an explicit role and its
                      occurrence and attachment carried by
                      [profile_full.composition.trace occurrence]; the existing implementing
                      relation is used where it already carries that meaning; canonical statements,
                      [decision]s, [workflow.composition.native overlay]s and [provenance] carry the
                      same roles through ordinary [semantics.reference.reference]s; the
                      specification does not enumerate its realizations; one canonical-default
                      structured native-comment or annotation form carries the common role and
                      [semantics.reference.reference], and a [workflow.profile.native profile] may
                      specialize concrete spelling only by declaring the mapping, preserving
                      [semantics.reference.reference] and role meaning, and letting its
                      [workflow.profile.profile adapter] resolve and check it; no native comment
                      creates an undeclared [semantics.graph.dependency]
  trace index         an optional derived aggregation of [trace link]s for cross-cutting queries and
                      external tooling, never a second authority for them and never required of the
                      specification
  open:
    assembly form       the concrete grammar, filename and configuration notation of an [assembly],
                        which wait for the first derived-target implementation
    target map form     the concrete common grammar, filename and schema of a [target map], shared
                        by every [workflow.profile.representation profile] and waiting for the first
                        derived-target implementation; per-profile map grammars are not alternatives
    resources           exact statements in a [target]'s own form, each named by a [interface],
                        which [generation activity] takes as input; how and where they are written
                        waits on the parts that write them
    tests               a [package]'s [workflow.generation.tests], written in Quoll, their cases
                        checking what users notice through a [module]'s
                        [semantics.rich.full interface]s and every one of the [resources], with the
                        fixtures only they use; their remaining statements and concrete form wait
    trace link form     the exact role spellings, native tokens and placement of the one
                        canonical-default structured native-comment or annotation form carrying a
                        [trace link], which wait for the first [workflow.profile.native profile] and
                        [workflow.profile.profile adapter] needing them
```

## Rules

```
  ensures:
    single authority      every maintained fact has exactly one [source]; a [target] never becomes
                          independently authoritative for a [source]'s facts through generation,
                          publication or incremental patching, while its delegated choices persist
                          and later [generation activity] reads them; a choice that becomes
                          externally visible requires an explicit change to its authoritative
                          contract
    provenanced           every [target] carries [provenance] to its exact [source]
                          [profile_base.foundation.unit]s and their [profile_base.foundation.unit]
                          mappings; a [derived view] is non-authoritative at extraction, an accepted
                          design delta may direct a change to the [workflow.generation.source], and
                          completing that change leaves the designated authoritative
                          [profile_base.foundation.artifact]s and preserved [decision]s
                          authoritative
  requires:
    quollified targets  every generated native [target] is quollified: it carries a
                        [workflow.composition.native overlay] declaring its selected
                        [workflow.profile.profile identity] and [semantics.graph.edition], exact
                        [provenance] and a [target map] mapping its [source]s to the
                        [workflow.generation.target], and canonical intent for its target-local
                        [decision]s; neutral [profile_full.composition.overlay declaration] and
                        [profile_full.composition.realization record] evidence supplies the
                        declarations and mappings without taking their authority, and prerequisite
                        design settles every concrete form before generation consumes it
    generated only        the [generation backend] and [target support] together provide [assembly]
                          and [binding selection], native contracts and [semantics.design.body]s,
                          [resources], [tests], target-framework integration, [provenance],
                          conformance, localized updates and diagnostics mapped to authoritative
                          [item]s and source places; people need not routinely read or edit native
                          code, and native failures or escape hatches return as reported
                          [workflow.generation.source] questions rather than an independent native
                          design workflow
    backend orchestration  one profile-neutral [generation backend] composes the
                           [workflow.profile.profile adapter]s needed for authoritative and derived
                           [profile_base.foundation.unit]s and orchestrates authority, [provenance],
                           dependent review, incremental selection, [decision] preservation,
                           [semantics.rich.conformance evidence] and diagnostics across base and
                           proposed states
    binding selection     a [generation backend] deterministically selects the registered default or
                          an explicitly configured [target binding] and records the selection in the
                          generated [target]'s [provenance]; [target support] owns the
                          implementation and its conformance [workflow.generation.tests], and no
                          consumer infers its own mapping
    contract first        the [workflow.generation.target] architect and reviewer settle native
                          contracts before implementation agents write native
                          [semantics.design.body]s; one-to-one module-to-native-unit mapping is
                          common and every grouping or splitting is declared, while each
                          [semantics.design.body] [item] and each [semantics.design.pair] standing
                          in one constrains its native [semantics.design.body] only to the depth the
                          [source] states, leaving remaining choices to persistent target-local
                          [decision]s
    localized generation  later [generation activity] reads persistent target-local [decision]s and
                          the [target map], patching or regenerating only affected
                          [profile_base.foundation.unit]s and preserving unrelated
                          [semantics.design.body]s and [decision]s; a missing [source] promise
                          returns as a question reported against that [workflow.generation.source]
                          rather than becoming a silent [workflow.generation.target] choice, and a
                          target-local choice becoming externally visible requires an explicit
                          source-contract change
    realization closure   dependent review revisits the union of Quoll, native and generated
                          dependents through available [semantics.reference.reference]s,
                          implementing relations, [workflow.composition.public closure] and the
                          [target map]; mechanical mappings support mechanical closure, while
                          inferred or partial mappings produce explicit review obligations and
                          findings of uncertainty rather than silent success, and conformance is
                          checked against [source] promises rather than textual similarity to a
                          proposal
    trace validity        every [trace link] participates in dependent review and
                          [semantics.graph.version] upgrades, whose broken or changed
                          [profile_base.foundation.target]s are revisited; neither a link nor a
                          [trace index] supplies [semantics.rich.conformance evidence], and
                          [workflow.profile.native profile]s may vary concrete notation alone, never
                          the common [semantics.reference.reference] or role meaning
```
