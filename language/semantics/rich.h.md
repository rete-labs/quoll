+++
kind = "consumer"
implementation = "self"
prelude = ["module", "interface", "item", "decision"]
+++
Rich statement and contract semantics interpreted from [profile_full.design] and [profile_full.intent.entry identity] evidence: [view]s and their membership, the standard Structure, Flow and Rules classifications, [direction], [open question]s and [label]s, [full interface]s, [conformance evidence], and discovered [semantic surface] [fidelity].

## Structure

```
  view                a declared place for rich statements about [item]s, discovered as a
                      [profile_full.design.view occurrence] whose
                      [profile_full.design.view membership] joins
                      [profile_base.integration.structure.item mapping] identities to the [view] and
                      assigns their rich statements: their kinds, statement and responsibility
                      semantics, naming rules and intended readers; a structural [item] acquires no
                      [view] unless rich semantics apply to its contract; generic tooling may treat
                      statements of an unknown [view] as opaque while preserving structural
                      relations and operations, with richer checks belonging to the interpretation
                      declaring that [view]
  standard view       one of Structure, for what something is made of and speaks of, its [item] a
                      thing or noun; Flow, for how it acts over time, its [item] an action or verb;
                      and Rules, for what holds throughout, its [item] a rule or predicate
  direction           a rule's statement of who keeps it, interpreted from
                      [profile_full.design.direction evidence]: ensures, that whatever holds it
                      makes it true, each [module] or consumer [interface] implementing the
                      [interface] it stands in, or the [module] whose [design.body] holds it; or
                      requires, that whatever holds it relies on its users or the world making it
                      true; a rule speaking of its own [interface]'s [item]s is kept by them as
                      written
  open question       a [item] that, in place of its [view]'s kind and under
                      [profile_full.design.open evidence], states a question people keep open: it
                      promises what it states as settled and nothing of what remains open, bears no
                      [direction], and stays open until a [decision] of the [module] whose
                      [design.body] holds it, or which provides the [interface] it stands in,
                      answers it, when it becomes an ordinary [item]
  label               a free word a [item] or [decision] bears, its writer's choice, discovered as a
                      [profile_full.design.label occurrence] attached to an item identity or
                      [profile_full.intent.entry identity]: it binds nothing and no rule or check
                      rests on it, while a reader, person or agent, may take it as context

  full interface      a [interface] whose [item]s state everything its users notice through it, each
                      as a promise they may rely on or a freedom they may not; an implementation
                      states nothing against it, requiring no more and ensuring no less, so any
                      implementation keeping it may stand in for another
  conformance evidence  evidence that a [module] or consumer [interface] keeps a [full interface] it
                        implements, supplied by target-appropriate tests, checks and review; neither
                        an implementing claim, a [design.pair], nor provenance or derivation alone
                        supplies this evidence, and no uniform evidence form or new relation is
                        required
  semantic surface    the [interface] discoverable from all [profile_base.foundation.artifact]s that
                      deliberately state it: declarations, types and documentation, supplemental
                      statements, structured [decision]s, schemas and other contract
                      [profile_base.foundation.artifact]s; supplements close only actual gaps and
                      each fact has one home, while tests, fixtures and reviews supply
                      [conformance evidence] rather than silently becoming the complete contract
  fidelity            what a discovered [semantic surface] actually states of its [interface], with
                      every gap explicit: each [profile_base.foundation.artifact] claims only the
                      semantics it states, supplemental statements add only what closes a declared
                      gap, and no structural-only source acquires a rich promise by being mapped
```

## Rules

```
  ensures:
    stated effects   an action does nothing its statement and the rules on it do not state, so one
                     whose statement names no effect has none
  requires:
    surface fidelity  every [semantic surface] declares its [fidelity] and gaps; a surface claims no
                      promise its [profile_base.foundation.artifact]s do not state, and no permanent
                      mirror of every structural [interface] is required
```
