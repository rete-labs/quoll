+++
kind = "provider"
prelude = []
+++
Representation-neutral design and rich-source evidence.

## Structure

```
  defines:
    interface  a [profile_base.foundation.unit] stating the promises and freedoms its consumers may
               rely on
    interface implementation  the [profile_base.foundation.implementation] through which an
                              [interface]'s promises are supplied by itself or another
                              [profile_base.foundation.unit]
    body       a [profile_base.foundation.unit] holding the choices through which a
               [profile_base.foundation.module] supplies [interface implementation]
    consumer   the declared kind of an [interface] whose contract its clients use directly
    provider   the declared kind of an [interface] whose implementations supply its capabilities
    structure view  the semantic kind of a view for what something is made of and speaks of
    flow view  the semantic kind of a view for how something acts over time
    rules view      the semantic kind of a view for what holds throughout
    opaque view     the semantic kind of a view established as unrecognized, its statements
                    preserved without standard rich interpretation
    defining   a qualifier a declared item carries when its
               [profile_base.foundation.item declaration] fully defines it, so that no
               [interface implementation] supplies it
    implementing    a qualifier a declared item carries when an [interface implementation] must
                    supply it
    requiring  a qualifier a declared rule carries when consumers or callers must satisfy it at call
               sites
    open       a qualifier a declared item carries when it is left open

  interface kind evidence     a discovered declaration of an [interface]'s kind as [consumer] or
                              [provider], attached to the identified [interface], preserving
                              concrete form, place and
                              [profile_base.integration.structure.statement attachment]
  inclusion evidence  a discovered declaration that one [interface] includes another, preserving its
                      relation spelling, place, attached unit and the
                      [profile_base.integration.references.target identity] of the [interface] it
                      names, or a [profile_base.integration.references.uncertain target]
  implementation evidence     a discovered declaration of an [interface]'s
                              [interface implementation] supplied by the [interface] itself, another
                              [interface] or a [body], preserving its spelling, place, declared
                              owner and [profile_base.integration.structure.statement attachment],
                              the [profile_base.integration.references.target identity] of the
                              implemented [interface], or an
                              [profile_base.integration.references.uncertain target]
  default interface evidence  a discovered default-interface relation, preserving its
                              [profile_base.foundation.module] and [interface] identities under
                              [profile_base.integration.structure.module mapping], its concrete form
                              and its [profile_base.foundation.artifact] place
  structural locator  a [profile_base.foundation.reference] designating a selected
                      [profile_base.foundation.module], named [interface],
                      [profile_base.foundation.module]'s default [interface] through contract
                      selection, its intrinsic [body] through implementation selection, or a
                      [profile_base.foundation.item] continuation of one, preserving its concrete
                      form and place, the selected [profile_base.foundation.unit]'s or
                      [profile_base.foundation.item]'s [profile_base.foundation.identity] as its
                      base target identity, and whole, contract or implementation selection, or
                      [profile_base.integration.finding.uncertain] where target or selection is not
                      established; an item continuation retains the selected item identity and
                      enclosing selection rather than reducing to a whole unit, and no selection
                      means the whole target
  pair evidence       a discovered declaration that one [profile_base.foundation.item]'s
                      [profile_base.foundation.item implementation] carries out another
                      [profile_base.foundation.item]'s [profile_base.foundation.item declaration] of
                      an [interface], preserving its [interface] identity, both item identities, the
                      [profile_base.foundation.identity] of the [profile_base.foundation.pair] they
                      form, concrete form, place and attachment under
                      [profile_base.integration.structure.item mapping]
  view occurrence     a discovered declared view in a [profile_base.foundation.artifact], preserving
                      its spelling, place, attached [profile_base.foundation.unit] and its kind as
                      [structure view], [flow view], [rules view] or [opaque view]
  view membership     the association of an item identity supplied by
                      [profile_base.integration.structure.item mapping] with a [view occurrence],
                      preserving declaration order and concrete attachment
  item qualifier      the qualifier a declared item in a [view occurrence] carries, as [defining],
                      [implementing], [requiring] or [open], preserving its statement, place and
                      attachment
  label occurrence    a discovered label in a [profile_base.foundation.artifact], preserving its
                      exact spelling, place and the [profile_base.foundation.item] or
                      [profile_full.intent.entry identity] it is attached to
```

## Rules

```
  interface kind coverage  every declaration of an [interface]'s kind in the
                           [profile_base.foundation.artifact]s the caller supplies yields
                           [interface kind evidence] or
                           [profile_base.integration.finding.uncertain]; an identified [interface]
                           with no kind declaration, duplicate kind declarations, and unknown or
                           ambiguous classification yield
                           [profile_base.integration.finding.uncertain] naming the affected
                           [interface] or declaration and its open kind evidence
  relation completeness    in the [profile_base.foundation.artifact]s the caller supplies, every
                           declaration of one [interface] including another yields
                           [inclusion evidence]; every declaration of an [interface]'s
                           [interface implementation] supplied by the [interface] itself, another
                           [interface] or a [body] yields [implementation evidence]; every
                           default-interface relation yields [default interface evidence] and every
                           item pair declaration yields [pair evidence]
  view coverage  every declared view in the [profile_base.foundation.artifact]s the caller supplies
                 yields a [view occurrence] and every declared item attachment yields
                 [view membership]
  rich markers   every declared item in a [view occurrence] whose kind is [structure view],
                 [flow view] or [rules view] yields an [item qualifier] and every label yields a
                 [label occurrence]
  design completeness      every [structural locator] designation in the
                           [profile_base.foundation.artifact]s the caller supplies yields
                           [structural locator] evidence; an inclusion or implementation declaration
                           whose named unit has no
                           [profile_base.integration.references.target identity] established,
                           [implementation evidence] or [default interface evidence] whose owner,
                           identity or attachment no means establishes, a pair declaration with a
                           missing or ambiguous half, a declared view whose kind is missing or
                           ambiguous rather than established as [opaque view], a declared view or
                           item attachment whose corresponding evidence no means establishes, a
                           declared item in a [view occurrence] whose kind is [structure view],
                           [flow view] or [rules view] whose [item qualifier] no means establishes,
                           a [structural locator] designation whose selected unit or item identity
                           or whole, contract or implementation selection is missing, ambiguous or
                           unsupported, or a label whose [label occurrence] no means establishes
                           yields [profile_base.integration.finding.uncertain] naming the affected
                           designation or declaration and open evidence
```
