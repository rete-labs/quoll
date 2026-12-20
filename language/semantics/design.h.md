+++
kind = "consumer"
implements = ["design"]
prelude = []
+++
Representation-neutral design structure interpreted from base structural evidence and full design declarations: [unit] and [item] relations, [module]s, [interface]s and [body]s, [default interface]s and [pair]s, legal [sight] and actual [uses], with operational provider backing selected through declared profiles, implemented capabilities and exact base profile evidence.

## Structure

```
  unit    a [profile_base.foundation.unit] considered with its structural role and relations to
          other [profile_base.foundation.unit]s; explicit semantic declarations supply its
          [profile_base.foundation.identity], and every contributing
          [profile_base.foundation.artifact] joins its statements to that same [unit] through
          [profile_base.integration.structure.statement attachment], with native providers
          returning statement evidence rather than assigning semantic identity and no coincident
          name or storage location creating a parallel [unit]
  item    a [profile_base.foundation.item] whose membership and statements belong to the [unit]
          owning them through [profile_base.integration.structure.item mapping]; its
          [profile_base.foundation.identity] and structural meaning are independent of any rich
          classification, and its granularity belongs to the interpretation mapping the
          [profile_base.foundation.artifact]s that state it
  module  a [profile_base.foundation.module] identified by
          [profile_base.integration.structure.module mapping], whose nested [module]s, provided
          contracts and [profile_full.design.interface implementation] relations form one coherent
          design boundary, with no particular name, storage boundary or single-secret rule
          supplying its [profile_base.foundation.identity]
  sight   the [profile_base.foundation.unit]s and [profile_base.foundation.item]s legally visible
          to a declared semantic design context, which may be a [profile_base.foundation.module],
          [profile_full.design.interface], [profile_full.design.body] or
          [profile_base.foundation.item], never an [profile_base.foundation.artifact]; explicit
          semantic declarations own it, native visibility and scope supply candidate evidence
          rather than determining it, and it bounds what that context may read and name

  interface       a [profile_full.design.interface] identified through
                  [profile_base.integration.structure.module mapping] and
                  [profile_base.integration.structure.statement attachment], and given a kind,
                  [profile_full.design.consumer] or [profile_full.design.provider], by explicit
                  [profile_full.design.interface kind evidence]: a consumer [interface] is used
                  directly by its clients and may implement provider [interface]s, while a provider
                  [interface] states a capability and implements nothing; native syntax supplies
                  candidate evidence rather than this judgement; an [interface] includes only
                  [interface]s of its own kind within its [sight], each included [item] becoming
                  its own direct [item] unchanged, with no nested path created
  body    a [profile_full.design.body] identified through
          [profile_base.integration.structure.module mapping] and
          [profile_base.integration.structure.statement attachment], whose [item]s state
          implementation choices for its [profile_base.foundation.module]; its statements and
          visibility are representation-dependent, while its [profile_base.foundation.identity]
          and relation to the [module] remain semantic
  implementation  an [profile_full.design.interface implementation] interpreted from
                  [profile_full.design.implementation evidence], whose declared owner and
                  attachment identify supply by the [interface] itself, another [interface] or an
                  owning [body]: self [implementation] has the declaring [interface] as its
                  declared owner, a self consumer deliberately publishing both what and how with no
                  information hiding between the [interface] and its [implementation], while an
                  ordinary consumer's private [body] supplies how; native implementation candidates
                  may identify implementation possibilities but supply no implementation-legality
                  or owning-body judgement; a self consumer's [module] may keep a [body]
                  implementing its other [interface]s but never it, and no [body]'s existence or a
                  default relation supplies an [implementation] implicitly
  provider implementation  a [profile_base.foundation.implementation] of a provider [interface]
                           supplying one or more of its capabilities; several may exist for one
                           provider [interface], native implementation candidates may identify
                           possibilities but neither select among them for operation nor judge
                           their legality, and merely referring to the provider contract selects
                           none
  default interface        the one consumer [interface] a [module] may provide as its own face,
                           identified by [profile_full.design.default interface evidence], whose
                           [implementation] is self [implementation] with that [interface] as its
                           declared owner or, for an ordinary [interface] with
                           implementation-required behavior, an explicit owning-[body] relation in
                           [profile_full.design.implementation evidence]
  pair    a stated relation carried by [profile_full.design.pair evidence] and
          [profile_base.integration.structure.implementation relation], joining an [item]'s
          declaration in an [interface] to the [profile_base.foundation.item implementation]
          carrying it out in a [body] or non-private consumer [interface]; neither half's spelling,
          storage or physical separation supplies the relation, and a public [pair] states a
          semantic mapping rather than an executable body or derived native output;
          [profile_full.design.pair evidence] preserves both [profile_base.foundation.item]
          identities and the [profile_base.foundation.identity] of the one
          [profile_base.foundation.pair] they form, that [profile_base.foundation.pair] jointly
          supplying one [profile_base.foundation.target] of a [semantics.reference.reference] seen
          as promise and [profile_base.foundation.item implementation], while a path through the
          [interface] names the promise alone

  uses    the [profile_base.foundation.unit]s within a context's [sight], other than those the
          context itself provides, whose statements it actually relies on through its
          [semantics.reference.reference]s under explicit semantic interpretation; interface
          [uses] is the subset landing on [interface]s, and a context with no such reliance stands
          alone
```

## Rules

```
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
                 [pair], the [interface] named by that [pair]'s explicit relation also supplies its
                 direct [item]s bare, while outside a [pair] every [interface] [item] needs
                 qualification; a public consumer [interface]'s [pair] retains that owning
                 [interface]'s scope, that [pair]'s relation adding none of the implemented provider
                 [interface]'s [item]s bare
    implementable    a [module] implements only an [interface] within the [sight] it would have were
                     it to implement none, or one its parent provides; it implements a consumer
                     [interface] only where its own [module] provides that [interface], every such
                     relation explicit in [profile_full.design.implementation evidence], and, apart
                     from self [implementation] whose declared owner is the declaring [interface]
                     itself, an [interface] implements only provider [interface]s within its
                     providing [module]'s [sight]; the evidence supplies declarations for this
                     legality rule, never its judgement
    implemented  self [implementation] is valid only on a consumer [interface], whose
                 [profile_full.design.implementation evidence] declares that [interface] itself as
                 the supplier; it may contain Flow and needs no owning [body], a separate owning
                 [body] for it conflicting; every ordinary consumer [interface] with
                 implementation-required behavior has exactly one explicit owning-[body]
                 [implementation], while an ordinary action-free consumer [interface] with no
                 implementation-required [item] needs no [body] or implementation declaration;
                 missing or duplicate ordinary owning-[body] [implementation]s and self-plus-body
                 fail; [item]s included from a self-implementing [interface] retain that
                 [implementation] and impose no owning-body obligation on the includer; an existing
                 semantic [implementation] without native [profile_full.composition.realization] is
                 `unrealized`, not abstract, and native candidate evidence creates no abstract
                 consumer or additional owning [body]
    provider backed  a [semantics.reference.reference] to a provider [interface] needs no
                     [provider implementation]; actual occurrence discovery, target resolution,
                     structural or publication mapping, or another supplied artifact capability
                     requires one operational [provider implementation] supplying that capability,
                     selected through [profile_full.composition.profile declaration]s and
                     implemented capabilities with
                     [profile_base.integration.packages.profile version] and exact
                     [profile_base.integration.packages.state] evidence identifying the supplying
                     profile and its exact selected artifacts; a missing selection, capability or
                     exact evidence fails explicitly, and neither a
                     [semantics.reference.reference] nor a
                     [profile_full.composition.profile declaration] alone performs the selection
    includable   an [interface] includes only same-kind [interface]s within its providing [module]'s
                 [sight], judging the includes declarations carried by
                 [profile_full.design.inclusion evidence]
    paired       every [pair] joins a same-named [item] of an [interface] its [module] or consumer
                 [interface] implements to an [item] of that [module]'s [body] or of that consumer
                 [interface], through explicit [profile_full.design.pair evidence] naming the
                 implemented [interface]; neither half is inferred from a shared name or location
                 alone; every [item] carrying [profile_full.design.implementing] has a [pair] in
                 each implementing [profile_base.foundation.package] that supplies it unless its
                 [interface] implements itself, no [item] carrying [profile_full.design.defining]
                 or [profile_full.design.requiring] has a [pair], an [item] carrying
                 [profile_full.design.open] remains unsettled, and [profile_full.design.pair
                 evidence] matching no pairable [item] of the named [interface] is invalid; an
                 [item] included from a self-implementing [interface] requires no [pair] from the
                 includer

    unique names     no two [item]s of one [interface], included [item]s among them, share a name
                     but in public [pair]s with different provider [interface]s; nor two [item]s of
                     one [body] but in [pair]s with different [interface]s; nor two [interface]s one
                     [module] provides; nor two [module]s of one tree; nor an [interface] a [module]
                     provides and one of its parts
    defaults     [profile_full.design.default interface evidence] establishes a [module]'s only
                 [default interface] without assigning its concrete designation; no [module],
                 [interface] or [item] name makes that designation ambiguous, and no name is both
                 an [item] of a [module]'s [default interface] and another [interface] it provides
```
