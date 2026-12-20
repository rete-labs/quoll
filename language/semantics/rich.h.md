+++
kind = "consumer"
implements = ["rich"]
prelude = ["module", "interface", "item", "decision"]
+++
Rich statement and contract semantics interpreted from [profile_full.design] and [profile_full.intent.entry identity] evidence: [view]s and their membership, the standard Structure, Flow and Rules classifications and opaque preservation, [direction], [open question]s and [label]s, [full interface]s, [conformance evidence], and discovered [semantic surface] [fidelity].

## Structure

```
  view       a declared place for rich statements about [item]s, discovered as a
             [profile_full.design.view occurrence] whose [profile_full.design.view membership]
             joins [profile_base.integration.structure.item mapping] identities to the [view] and
             assigns their rich statements in declaration order: their kinds, statement and
             responsibility semantics, naming rules and intended readers; a structural [item]
             acquires no [view] unless rich semantics apply to its contract; an unrecognized [view]
             is established as [profile_full.design.opaque view], preserving its spelling,
             statements and [profile_full.design.view membership] evidence without standard rich
             interpretation, a standard [profile_full.design.item qualifier] or uncertainty arising
             from opacity alone
  standard view   one of Structure, [profile_full.design.structure view], for what something is
                  made of and speaks of, its [item] a thing or noun; Flow,
                  [profile_full.design.flow view], for how it acts over time, its [item] an action
                  or verb; and Rules, [profile_full.design.rules view], for what holds throughout,
                  its [item] a rule or predicate
  direction  an [item]'s statement of who supplies or keeps it in a [standard view], interpreted
             from [profile_full.design.item qualifier]: [profile_full.design.defining] occurs only
             in Structure and marks a declaration that fully defines the [item] and needs no
             [design.pair], though implementations must not contradict it and conformance review
             can compare meaning; [profile_full.design.requiring] occurs only in Rules and marks a
             rule consumers or callers satisfy at call sites, including consumers of a
             [design.provider implementation]; [profile_full.design.open] occurs in any [standard
             view] and leaves pairing unsettled; every closed [item] in a [standard view] without
             another [profile_full.design.item qualifier] carries
             [profile_full.design.implementing], and every [item] carrying
             [profile_full.design.implementing], including a Flow action, has a [design.pair] in
             each implementing [profile_base.foundation.package] that supplies it unless its
             [interface] implements itself; [profile_full.design.pair evidence] states that
             [design.pair] without assigning another responsibility; a self consumer [interface]
             deliberately answers both what and how in its public statements, including a closed
             Flow algorithm, while an ordinary consumer [interface]'s statements carrying
             [profile_full.design.implementing] answer what and its private [design.body] answers
             how; mechanical completeness of these accounts is coverage evidence rather than proof
             of semantic conformance
  open question   an [item] that, in place of its [standard view]'s kind and under
                  [profile_full.design.item qualifier] carrying [profile_full.design.open], states a
                  question people keep open: it promises what it states as settled and nothing of
                  what remains open, bears no implementation or consumer responsibility, and stays
                  open until a [decision] of the [module] whose [design.body] holds it, or which
                  provides the [interface] it stands in, answers it, when it becomes an ordinary
                  [item]
  label      a free word an [item] or [decision] bears, its writer's choice, discovered as a
             [profile_full.design.label occurrence] attached to a [profile_base.foundation.item]
             identity or [profile_full.intent.entry identity]: it binds nothing and no rule or check
             rests on it, while a reader, person or agent, may take it as context

  full interface  an [interface] whose [item]s state everything its users notice through it, each
                  as a promise they may rely on or a freedom they may not; an implementation
                  states nothing against it, requiring no more and ensuring no less, so any
                  implementation keeping it may stand in for another
  conformance evidence  evidence that a [module] or consumer [interface] keeps a [full interface]
                        it implements, supplied by target-appropriate tests, checks and review;
                        neither an implementing claim nor a [design.pair] supplies this evidence,
                        and no other relation or derivation alone supplies it either; no uniform
                        evidence form or new relation is required
  semantic surface      the [interface] discoverable from all [profile_base.foundation.artifact]s
                        that deliberately state it: declarations, types and documentation,
                        supplemental statements, structured [decision]s, schemas and other
                        contract [profile_base.foundation.artifact]s; supplements close only
                        actual gaps and each fact has one home, while tests, fixtures and reviews
                        supply [conformance evidence] rather than silently becoming the complete
                        contract
  fidelity   what a discovered [semantic surface] actually states of its [interface], with every
             gap explicit: each [profile_base.foundation.artifact] claims only the semantics it
             states, supplemental statements add only what closes a declared gap, and no
             structural-only source acquires a rich promise by being mapped
```

## Rules

```
  stated effects  an action does nothing its statement and the rules on it do not state, so one
                  whose statement names no effect has none
  requires:
    surface fidelity  every [semantic surface] declares its [fidelity] and gaps; a surface claims no
                      promise its [profile_base.foundation.artifact]s do not state, and no permanent
                      mirror of every structural [interface] is required
```
