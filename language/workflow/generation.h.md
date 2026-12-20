+++
kind = "consumer"
implements = ["generation"]
prelude = ["workspace", "package", "module", "interface", "item", "decision"]
+++
Generation over authoritative and derived [semantics.design.unit]s, interpreting current [profile_full.composition.target mapping] and [profile_full.composition.fact authority] evidence with operation-local [workflow.composition.realization evidence]: [source] and [target] roles, [generation activity] and exact operation-local [provenance], bounded [projection], ticketed [realization], module-local [target map]s, [derived interfaces], [view closure], and profile-neutral [backend orchestration] through a [generation backend].

## Structure

```
  source        a [semantics.design.unit] insofar as it holds
                [profile_full.composition.fact authority] for the maintained facts it owns, whether
                a person or an agent writes it, whether Quoll-authoritative or native-authoritative
                statements supply it and whether it has an implementation output
  target        a [semantics.design.unit] insofar as it is derived from authoritative [source]s and
                holds no [profile_full.composition.fact authority]; positive membership in a current
                [profile_full.composition.target mapping] establishes this role for a native
                [semantics.design.unit], it cannot become a [source] of
                [profile_full.composition.realization], and this derived role is not a
                [profile_base.foundation.target], which is what a [semantics.reference.reference]
                designates
  generation activity  every local agent-authored modification of a [semantics.design.unit], whether
                       authoritative or derived; the activity alone makes no
                       [semantics.design.unit] a [source] or [target]

  target map    the current module-local record of meaningful N:M derivation for native [target]s of
                a semantic [source] [package], interpreted from
                [profile_full.composition.target mapping] evidence and consuming selected
                [profile_full.design.structural locator]
                [profile_base.integration.references.target identity] and role evidence for every
                authoritative [source] root and native [target]; context may supply the default
                selection and explicit selection refines it, neither omitting that evidence; other
                authoritative [source] [semantics.design.unit]s required through
                [profile_base.foundation.implementation], [semantics.design.uses],
                [semantics.graph.public reference] and declared-resource closure are derivation
                inputs rather than roots, materialized by the operation rather than manually
                duplicated in the map; a derived [semantics.design.body] behind a
                native-authoritative [interface] selects the implementation role while the
                contract-role input remains outside the write set, and current N:M enumeration
                expresses derived [interface] and [item] memberships at finer granularity;
                [workflow.composition.positive target membership] supplies derived status and
                bounded writes, review may mark existing native statements derived without literal
                regeneration, and entries exist only for current derived mappings and leave with an
                authority transfer; exact states and optional digests remain operation-local, no
                evidence-method, coverage or manually maintained input inventory belongs to this
                reviewed relation, no target lock is required, and unresolved or ambiguous bindings
                or structural evidence are explicit [workflow.composition.operation evidence]
  provenance    the operation-local derivation evidence for a [target]: its current [target map]s
                and the exact [source] and native states, [source]-interpreting and [target]-native
                [workflow.profile.representation profile]s, operational
                [workflow.profile.profile adapter], [generation backend] and tool
                [semantics.graph.version]s under which one operation reads or writes it; one profile
                fills both profile roles only where it genuinely interprets both, exact joins and
                directional findings belong to [workflow.composition.realization evidence], and
                optional digest caches remain operation-local rather than a persistent realization
                registry, target lock or mandatory [source]-dependency inventory; this is neither
                an ordinary reliance relation nor a claim of independent implementation or
                conformance

  generation backend   one profile-neutral external capability composing
                       [workflow.profile.profile adapter]s to read authoritative [source]s and
                       produce or update authoritative and derived [semantics.design.unit]s under
                       [workflow.profile.representation profile]s; several coordinated [package]s
                       may implement it; each backend and operational tool has an exact
                       [semantics.graph.version]
  target support       external reusable native libraries and build or runtime facilities used by
                       derived native [target]s; the umbrella need not denote the framework
                       [semantics.graph.role]
  target binding       a reusable native implementation for one [target] supplied by [target
                       support]: a [module] implementing a provider [interface], using native
                       facilities directly where they keep its promises and adapting semantic
                       differences otherwise; a platform built-in needs no artificial native
                       [package] or [workflow.composition.realization declaration], and the binding
                       is no ordinary [semantics.graph.dependency] or per-consumer inference

  realization   application of [profile_full.composition.realization] to an accepted design delta
                as coherent implementation tickets and per-[semantics.design.unit] [source]-to-
                native mappings, with actual mappings carried by current [target map]s and exact
                joins by [workflow.composition.realization evidence]: each ticket carries out a
                coherent part's [profile_full.composition.realization] and runs its required
                conformance and dependent-review checks; work tracking records ordering and
                completed, deferred and conflicted [semantics.design.unit]s, affected scopes
                receive [workflow.composition.realization status] without a global status matrix,
                and current [provenance] records only what has actually been realized; a rebase
                compares the proposal's exact base with the new authoritative state, revisits
                affected [semantics.reference.reference]s and [decision]s through
                [profile_base.integration.references.occurrence] and
                [profile_base.integration.references.target identity] evidence established by
                [profile_base.integration.references.resolve], and regenerates or revises the
                remaining delta rather than blindly replaying text patches; direct and ephemeral
                workflows follow these same rules, and a change spanning [package]s uses their
                states and diffs, coordinated [workspace] [decision]s, tickets and
                per-[semantics.design.unit] [provenance], with no first-class change [package]
  derived view  a scoped [target] derived from [source] [semantics.design.unit]s supporting a
                proposal and its [workflow.generation.realization] without becoming a second
                current implementation [source]; an accepted design delta may direct a change to
                the [source]
  projection    derivation of a bounded Quoll [derived view] at an exact base
                [semantics.graph.version] or immutable [semantics.graph.resolution], supported by
                exact [semantics.graph.resolution] evidence: the [generation backend] and
                [workflow.profile.profile adapter]s select the [module]s, public [interface]s,
                [semantics.design.body]s, [decision]s and [semantics.graph.dependency] context
                needed for a proposed change; each surviving projected [semantics.design.unit]
                retains its [source] [profile_base.foundation.identity], with
                [profile_full.composition.fact authority] remaining in that [source], while an agent
                may split, merge, rename or reframe [item]s into [semantics.rich.view]s with no
                one-to-one [source]-[item] mapping and every transformed result carries exact
                proposal-local [provenance] to all contributing [source]
                [semantics.design.unit]s; extraction, transformations, omissions and losses are
                exact or explicit uncertainty within declared [workflow.profile.profile fidelity]
                limits, surviving facts are referenced rather than duplicated where practical,
                byte-for-byte reconstruction of the base is neither required nor evidence of
                semantic [workflow.profile.profile fidelity], and this Quoll-to-Quoll derivation is
                not [profile_full.composition.realization]
  view closure  completion of a [projection] and its [realization]: accepted [decision]s move to
                the [module]s owning surviving authoritative [semantics.design.unit]s, retaining
                IDs and move history and retargeting their [semantics.reference.reference]s to
                surviving [item]s; rejected alternatives survive in those [decision]s, and
                [semantics.rich.open question]s return to their owning authoritative [item]s or the
                work tracker; only the minimal Quoll contract or decision-bearing [item] needed
                to carry an accepted choice is added where no surviving [item] can carry it; the
                [derived view], its proposal-local links and its temporary [target map] leave the
                current [workflow.composition.realization state], its exact base and proposal
                remaining in work history rather than becoming hidden semantic context
  documentation        a possible native [target] of [profile_full.composition.realization];
                       authored user guides consume public [interface]s in their own semantic
                       [package] through [workflow.composition.public reading], a different read
                       path from curated design documentation
  open:
    resources  exact statements in a [target]'s own form, each named by an [interface], which
               [generation activity] takes as input; how and where they are written waits on the
               parts that write them
    tests      a [package]'s [workflow.generation.tests], written in Quoll, their cases checking
               what users notice through a [module]'s [semantics.rich.full interface]s and every
               one of the [resources], with the fixtures only they use; their remaining statements
               and concrete form wait
```

## Rules

```
  derived interfaces  a derived [target] may expose an [interface] shared by many consumers through
                      ordinary [semantics.graph.dependency] and [semantics.design.uses] relations;
                      that consumption grants no [profile_full.composition.fact authority] and does
                      not make the [target] a [source] of [profile_full.composition.realization]
  provenanced  an operation establishing or changing a [target] joins its current [target map]s to
               exact [source] [semantics.design.unit]s and their mappings through operation-local
               [provenance]; a [derived view] holds no [profile_full.composition.fact authority], an
               accepted design delta may direct a change to the [source], and completing that
               change leaves the designated authoritative [profile_base.foundation.artifact]s and
               preserved [decision]s authoritative
  requires:
    attached targets   every derived native [target] belongs to a
                       [workflow.composition.realization composition] declared by its
                       authoritative semantic [package], with current module-local [target
                       map]s and exact operation-local [workflow.composition.realization
                       evidence]; no Quoll-specific native addition is required, and current
                       [profile_full.composition.target mapping] evidence supplies mappings without
                       taking their authority
    derived only       the [generation backend] and [target support] together provide
                       [binding selection], native contracts and [semantics.design.body]s,
                       [resources], [tests], [target]-framework integration, [provenance],
                       conformance, localized updates and diagnostics mapped to authoritative
                       [item]s and [source] places; people need not routinely read or edit native
                       code, and native failures or escape hatches return as reported [source]
                       questions rather than an independent native design workflow
    backend orchestration  one profile-neutral [generation backend] composes the
                           [workflow.profile.profile adapter]s needed for authoritative and derived
                           [semantics.design.unit]s and orchestrates authority, [provenance],
                           dependent review, incremental selection, [decision] preservation,
                           [semantics.rich.conformance evidence] and diagnostics across base and
                           proposed states
    binding selection  a [generation backend] deterministically selects the explicitly
                       configured [target binding] or the default [target support] supplies for
                       that operation and records the actual selection in the derived
                       [target]'s operation-local [workflow.composition.realization evidence];
                       no [source]-side declaration, realization registry or persistent default
                       record supplies the selection, [target support] owns the implementation
                       and its conformance [workflow.generation.tests], and no consumer infers
                       its own mapping
    contract first     the [target] architect and reviewer settle native contracts before
                       implementation agents write native [semantics.design.body]s; one-to-one
                       [module]-to-native-[semantics.design.unit] mapping is common and every
                       grouping or splitting is declared, while each [semantics.design.body] [item]
                       and each [semantics.design.pair] standing in one constrains its native
                       [semantics.design.body] only to the depth the [source] states, leaving
                       remaining incidental choices to the derived native implementation; a choice
                       that must be maintained belongs to an authoritative semantic or native
                       [source], and [interface]-only or [semantics.design.body]-only [target map]s
                       are used only where write sets, authority, lifecycle or [target] joins
                       genuinely differ, never merely to narrate workflow stages
    localized generation   later [generation activity] reads the current [target map]s, patching or
                           regenerating only affected [semantics.design.unit]s and preserving
                           unrelated native [semantics.design.body]s; a missing [source] promise
                           returns as a question reported against that [source] rather than becoming
                           a silent [target] choice, and an incidental [target] choice becoming
                           externally visible requires an explicit [source]-contract change
    realization closure    dependent review starts from exact old and new
                           [semantics.design.unit] diffs and revisits the union of authoritative
                           and derived dependents through available
                           [semantics.reference.reference]s, attachments,
                           [semantics.design.implementation] relations, [resources],
                           [workflow.composition.public closure] and current [target
                           map]s; mechanical mappings support mechanical closure, agentic mappings
                           receive the writer/reviewer review inherent in their method, which alone
                           makes no coverage uncertain, and partial, unknown or unsupported evidence
                           produces explicit review obligations and
                           [profile_base.integration.finding.uncertain] for unresolved scopes rather
                           than silent success; exact states and optional digest caches remain
                           operation-local, no target lock is required, and conformance is checked
                           against [source] promises rather than textual similarity to a proposal;
                           any native-to-semantic designation retained for this review is an
                           ordinary [semantics.reference.reference] established through
                           [profile_base.integration.references.occurrence] and
                           [profile_base.integration.references.target identity] evidence, never a
                           special trace item or revived registry
```
