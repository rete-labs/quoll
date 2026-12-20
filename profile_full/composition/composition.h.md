+++
kind = "provider"
prelude = []
+++
Representation-neutral [realization] evidence.

## Structure

```
  defines:
    fact authority      a [profile_base.foundation.unit]'s role of determining a maintained fact
    native       concerning an ecosystem representation such as Rust, TypeScript, documentation or
                 skills, rather than a file extension
    semantic     concerning the design a [profile_base.foundation.package] maintains, its identities
                 and meaning, however its statements are represented, including [native] statements
    realization  the directional relationship between [semantic] [profile_base.foundation.unit]s
                 holding [fact authority] for the realized facts and the selected [native]
                 [profile_base.foundation.unit]s carrying out their promises in a declared scope
    realization alias   a [profile_base.foundation.package]-local name designating one [realization]
    realization member  one [native] [profile_base.foundation.package] cooperating with the other
                        members of one [realization]

  realization declaration      a discovered declaration naming one [realization] by its
                               [realization alias], preserving its optional
                               [profile_base.foundation.reference] designating a [native] root
                               [profile_base.foundation.package], its nonempty cooperating
                               [realization member]s, concrete form, place and
                               [profile_base.integration.structure.statement attachment] to the
                               declaring [semantic] [profile_base.foundation.package]
  realization member evidence  a discovered assignment of one [realization member] to a
                               [realization declaration], preserving its declared [native]
                               [profile_base.integration.packages.identity] or
                               [profile_base.foundation.reference] designation, profile
                               designation, declared package-relative path or location where
                               co-located, concrete form, place and
                               [profile_base.integration.structure.statement attachment]
  profile declaration  a discovered declaration of a profile in a
                       [profile_base.foundation.artifact], preserving its supplied profile identity,
                       [profile_full.publication.edition identity], concrete form, place and
                       attached unit
  realization attachment       a discovered declaration joining a [semantic]
                               [profile_base.foundation.item] to its [native] [realization],
                               preserving the attached item identity, opaque [native] locator as
                               concrete input evidence, optional [realization alias], concrete form
                               and place, and always returning the selected [native] target and
                               whole, contract or implementation role through
                               [profile_full.design.structural locator] evidence; enclosing context
                               may supply the default selection and an explicit selector refines it,
                               never omitting the result
  target mapping       a current module-local meaningful N:M relation joining nonempty authoritative
                       [semantic] source roots to nonempty [native] targets, preserving each root
                       and target through [profile_full.design.structural locator] evidence with
                       its selected target identity and whole, contract or implementation role;
                       each selected identity may be [semantic] or provider-owned [native] without
                       this relation assigning semantic ownership; the mapping also preserves its
                       stable module-local [profile_base.foundation.identity], optional
                       [realization alias] or [native] [profile_base.foundation.package] binding
                       where location cannot infer one, concrete form, place and
                       [profile_base.integration.structure.statement attachment]
  native reference     a kind of [profile_base.foundation.reference] designating a [native]
                       [profile_base.foundation.target] through an opaque [native] locator,
                       optionally qualified by a [realization alias], preserving its concrete form
                       and place and supplying [profile_base.integration.references.occurrence] and
                       [profile_base.integration.references.target identity] evidence for the
                       selected [realization], or [profile_base.integration.finding.uncertain] where
                       its designation, [realization] or target is not established
```

## Rules

```
  composition completeness  in the [profile_base.foundation.artifact]s the caller supplies, every
                            declaration naming a [realization] by a [realization alias] yields a
                            [realization declaration] and every member assignment in one yields
                            [realization member evidence]; every declaration of a profile yields a
                            [profile declaration] with
                            [profile_base.integration.structure.statement attachment] to its
                            attached unit; every declaration joining a [semantic]
                            [profile_base.foundation.item] to a [native] [realization] yields a
                            [realization attachment] with
                            [profile_base.integration.structure.statement attachment]; every current
                            module-local relation of authoritative [semantic] source roots to
                            [native] target locators yields a [target mapping] with
                            [profile_base.integration.structure.statement attachment]; and every
                            designation of a [native] [profile_base.foundation.target] through an
                            opaque [native] locator yields a [native reference] with base
                            [profile_base.integration.references.occurrence] and
                            [profile_base.integration.references.target identity] evidence for the
                            selected [realization]; wherever designation, [realization], root,
                            member, target or other required evidence is unresolved, incomplete or
                            ambiguous, or [profile_full.design.structural locator] target or role
                            evidence is missing, ambiguous or unsupported, the result is
                            [profile_base.integration.finding.uncertain] naming the affected
                            declaration, member assignment, mapping, relation or designation and
                            what remains open
  requires:
    realization sides  canonical Quoll statements are [semantic] source and never a target of
                       [realization]; and Quoll-to-Quoll refinement is
                       [profile_full.design.interface implementation] or another [semantic]
                       relation, never [realization]
```
