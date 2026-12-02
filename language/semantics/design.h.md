+++
kind = "consumer"
implementation = "self"
prelude = []
+++
Representation-neutral design structure interpreted from base structural evidence and full design declarations: [unit] and [item] relations, [module]s, [interface]s and [body]s, [default interface]s and [pair]s, legal [sight] and actual [uses], with selected provider capabilities supplying operational backing.

## Structure

```
  unit       a [profile_base.foundation.unit] considered with its structural role and relations to
             other [profile_base.foundation.unit]s; every contributing
             [profile_base.foundation.artifact] attaches its statements to that same [unit] through
             [profile_base.foundation.identity], [profile_base.integration.structure.unit identity]
             and [profile_base.integration.structure.attachment], rather than a coincident name or
             storage location creating a parallel [unit]
  item       a [profile_base.foundation.item] whose membership and statements belong to the [unit]
             owning them through [profile_base.integration.structure.item mapping]; its
             [profile_base.foundation.identity] and structural meaning are independent of any rich
             classification, and its granularity belongs to the interpretation mapping the
             [profile_base.foundation.artifact]s that state it
  module     a [profile_base.foundation.module] identified by
             [profile_base.integration.structure.module mapping], whose nested [module]s, provided
             contracts and implementation relations form one coherent design boundary, with no
             particular name, storage boundary or single-secret rule supplying its
             [profile_base.foundation.identity]
  sight      the [profile_base.foundation.unit]s and [profile_base.foundation.item]s legally visible
             to a declared semantic design context, interpreted from
             [profile_base.integration.structure.design sight], which may be a
             [profile_base.foundation.module], [profile_base.foundation.interface],
             [profile_base.foundation.body] or [profile_base.foundation.item], never an
             [profile_base.foundation.artifact]; it bounds what that context may read and name

  interface  a [profile_base.foundation.interface] identified by
             [profile_base.integration.structure.interface mapping] and given a kind, `consumer` or
             `provider`, by [profile_base.integration.structure.interface kind]: a consumer
             [interface] is used directly by its clients and may implement provider [interface]s,
             while a provider [interface] states a capability and implements nothing; an [interface]
             includes only [interface]s of its own kind within its [sight], each included [item]
             becoming its own direct [item] unchanged, with no nested path or alias created
  body       a [profile_base.foundation.body] identified by
             [profile_base.integration.structure.body mapping], whose [item]s state implementation
             choices for its [profile_base.foundation.module]; its statements and visibility are
             representation-dependent, while its [profile_base.foundation.identity] and relation to
             the [module] remain semantic
  implementation        the one intrinsic implementation of a consumer [interface], interpreted from
                        [profile_full.design.implementation declaration] and
                        [profile_full.design.relation evidence]: either `self`, explicitly declared
                        by an action-free [interface] whose own statements are its complete
                        implementation, or exactly one [body] of its owning [module] that explicitly
                        names it; a self-implementing [interface]'s [body] may implement other
                        [interface]s but not it, and no [body]'s existence or a default relation
                        supplies an implementation implicitly
  provider realization  a selected implementation of a provider [interface] supplying one of its
                        capabilities and identified by
                        [profile_full.composition.capability selection]; several may exist for one
                        provider [interface], while merely referring to its contract selects none
  default interface     the one consumer [interface] a [module] may provide as its own face,
                        identified by [profile_full.design.default relation], whose [implementation]
                        is either self or an explicit owning-[body] relation, the reserved `default`
                        name included in that [body]'s implements list
  pair       an optional stated relation carried by [profile_full.design.pair evidence] and joining
             an [item] of an [interface] to the [item] of a [body] or non-private consumer
             [interface] that carries it out; neither half's spelling, storage or physical
             separation supplies the relation, an unpaired promise is kept all the same, and a
             public [pair] states a semantic mapping rather than an executable implementation or
             generated output; the [pair]'s two halves jointly form one
             [profile_base.foundation.target] of a [semantics.reference.reference], with
             [profile_full.design.pair target identity] identifying that one logical
             [profile_base.foundation.target] seen as promise and realization, while a path through
             the [interface] names the promise alone

  uses       the [profile_base.foundation.unit]s within a context's [sight], other than those the
             context itself provides, whose statements it actually relies on through its
             [semantics.reference.reference]s, as recorded by
             [profile_base.integration.structure.uses]; interface [uses] is the subset landing on
             [profile_base.foundation.interface]s, recorded by
             [profile_base.integration.structure.interface uses], and a context with no such
             reliance stands alone
```

## Rules

```
  ensures:
    meaning alone  the structural meaning of these [item]s rests on no file, text as written or
                   storage location, so it remains stated independently of the
                   [profile_base.foundation.artifact]s carrying it
  requires:
    independent  no [semantics.reference.reference] in an [interface] lands on a [body], an [item]
                 of one, or a [module] that implements or [uses] it; an [interface]'s own [item]s
                 state what its rules need without binding it to an implementation or user
    item scope   ordinary unqualified [semantics.reference.reference] lookup in an [interface]
                 ranges over that [interface]'s direct [item]s alone, included [item]s among them,
                 an [item] of another [interface] requiring a path through that [interface] within
                 existing [sight]; a [body]'s own [item]s remain bare throughout it, and within one
                 [pair] the [interface] its explicit implementation relation names also supplies its
                 direct [item]s bare, while outside a [pair] every [interface] [item] needs
                 qualification; a public consumer [interface]'s [pair] retains that owning
                 [interface]'s scope, its implementation relation adding none of the implemented
                 provider [interface]'s [item]s bare
    implementable    a [module] implements only an [interface] within the [sight] it would have were
                     it to implement none, or one its parent provides; it implements a consumer
                     [interface] only where its own [module] provides that [interface], every such
                     relation explicit in its [body]'s implements list, and an [interface]
                     implements only provider [interface]s within its providing [module]'s [sight];
                     [profile_full.design.relation evidence] supplies declarations for this legality
                     rule, never its judgement
    implemented  every consumer [interface] has exactly one [implementation]: a self declaration
                 only where it promises no Flow action, or one explicit owning-[body] relation;
                 missing, self-plus-body and duplicate [body] [implementation]s fail
    provider backed  a [semantics.reference.reference] to a provider [interface] needs no
                     [provider realization]; actual occurrence discovery, target resolution,
                     structural or publication mapping, or another supplied artifact capability
                     requires a selected [provider realization] supplying that capability, with
                     [profile_full.composition.capability selection] identifying the selection and
                     supplied capability and a missing selection or capability failing explicitly
    includable   an [interface] includes only same-kind [interface]s within its providing [module]'s
                 [sight], judging the includes declarations carried by
                 [profile_full.design.relation evidence]
    paired       every [pair] joins an [item] of an [interface] its [module] or consumer [interface]
                 implements to an [item] of that [module]'s [body] or of that consumer [interface];
                 the relation is explicit in [profile_full.design.pair evidence] and neither half is
                 inferred from a shared name or location

    unique names     no two [item]s of one [interface], included [item]s among them, share a name
                     but in public [pair]s with different provider [interface]s; nor two [item]s of
                     one [body] but in [pair]s with different [interface]s; nor two [interface]s one
                     [module] provides; nor two [module]s of one tree; nor an [interface] a [module]
                     provides and one of its parts
    defaults     no [module], [interface] or [item] bears the name `default`, which names a
                 [module]'s [default interface] alone, and no name is both an [item] of a [module]'s
                 [default interface] and another [interface] it provides
```
