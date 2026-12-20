+++
kind = "consumer"
"module lead" = true
prelude = []
+++
Representation-neutral [reference] meaning: interpretation of [profile_base.integration.references.occurrence], [profile_base.integration.references.target identity] and [profile_base.integration.references.uncertain target] evidence through [profile_base.integration.references.resolve], [profile_base.integration.references.check] and [profile_base.integration.references.find] under [profile_base.integration.references.established references], with [profile_full.naming.alias resolution], [profile_full.naming.use declaration], [profile_full.naming.prelude names] and [profile_full.publication.edition identity] supplying contextual designation evidence and [profile_full.design.pair evidence] identifying the [profile_base.foundation.pair] two design statements form, independently of the [profile_base.foundation.artifact] carrying either.

## Structure

```
  defines:
    reference  a [profile_base.foundation.reference] considered as the relation between its
               designation and the [profile_base.foundation.target] it denotes:
               [profile_base.integration.references.resolve] interprets its
               [profile_base.integration.references.occurrence] within the caller-supplied
               [profile_base.integration.references.source scope] and
               [profile_base.integration.references.target scope], establishing its
               [profile_base.integration.references.target identity] or an
               [profile_base.integration.references.uncertain target],
               [profile_base.integration.references.check] returns occurrences without an
               established [profile_base.integration.references.target identity] and
               [profile_base.integration.references.find] returns those designating a requested
               [profile_base.foundation.identity], including possible uncertain ones;
               [profile_full.naming.alias resolution] and [profile_full.naming.use declaration]
               supply explicit and derived contextual designations, while
               [profile_full.naming.prelude names] draws terminal names from the exact state
               identified by [profile_full.publication.edition identity]; its meaning and
               [profile_base.foundation.target] [profile_base.foundation.identity] are independent
               of where its [profile_base.integration.references.occurrence] or
               [profile_base.foundation.target] is stored, explicit semantic declarations and
               mappings alone assign semantic identities, and native candidate evidence assigns
               none; a shortened designation is contextual only where it leaves one possible
               [profile_base.foundation.target], ordinary unqualified
               [profile_base.foundation.item] lookup ranging only over the
               [profile_base.foundation.item]s its context supplies for bare designation and every
               other [profile_base.foundation.item] requiring a qualified path; this designation
               scope neither adds to nor narrows what the context may legally read and name;
               [profile_full.intent.entry reference] remains a collection-local specialized form
               and [profile_full.composition.native reference] a semantic-to-native specialized
               form, both using base [profile_base.integration.references.occurrence] and
               [profile_base.integration.references.target identity] evidence without wrapping
               every ordinary [reference] or merging their owner-specific meanings into it
```

## Rules

```
  requires:
    resolved  every [reference] has exactly one established
              [profile_base.integration.references.target identity], or an
              [profile_base.integration.references.uncertain target] naming its candidates and what
              remains open, under [profile_base.integration.references.established references] and
              the same rule for an internal or external reader; two correlated design statements
              may jointly carry one [profile_base.foundation.pair], whose two
              [profile_base.foundation.item] identities and [profile_base.foundation.identity]
              [profile_full.design.pair evidence] preserves; the cited
              [profile_base.integration.references.occurrence],
              [profile_base.integration.references.target identity],
              [profile_full.naming.alias resolution], [profile_full.naming.use declaration],
              [profile_full.naming.prelude names] and [profile_full.publication.edition identity]
              evidence supplies no exception to that rule; an ambiguous or unsupported designation
              fails explicitly rather than being settled by storage, spelling or precedence;
              restricting a context's bare [profile_base.foundation.item] candidates changes
              neither what the context may legally read and name nor the
              [profile_base.foundation.target] of a qualified designation, and no rule infers a
              common [profile_base.foundation.identity] across independent renames
```
