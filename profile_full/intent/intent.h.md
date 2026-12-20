+++
kind = "provider"
"module lead" = true
prelude = []
+++
Decision-entry evidence for a [profile_base.foundation.module] or [profile_base.foundation.workspace].

## Structure

```
  defines:
    field role  the semantic role of a field: the [profile_base.foundation.item]s enacting the
                choice; reasons; accepted costs; revisit conditions; rejected alternatives;
                successor designation; an identity formerly borne; or writer role

  decision entry    a discovered recorded entry in a [profile_base.foundation.artifact], preserving
                    its concrete form, place and the evidence needed to revisit it
  decision collection   an owner-scoped collection explicitly containing [decision entry]s,
                        independent of the [profile_base.foundation.artifact]s and storage locations
                        carrying them
  owner attachment  the explicit relation of a [decision collection] to exactly one owning
                    [profile_base.foundation.module] or [profile_base.foundation.workspace]
  entry identity    the stable [profile_base.foundation.identity] attributed to a [decision entry],
                    scoped by its [decision collection] and retained across changes to its carrying
                    [profile_base.foundation.artifact] or location
  entry reference   a [profile_base.foundation.reference] designating an [entry identity] under the
                    collection-local visibility of a [decision collection], preserving its concrete
                    form and place and supplying [profile_base.integration.references.occurrence]
                    and [profile_base.integration.references.target identity] evidence, or
                    [profile_base.integration.finding.uncertain] where its designation, visibility
                    or target is not established
  entry form        the active statement and fields or pointer-only form of a [decision entry],
                    preserved as written, a pointer-only form designating its sole successor through
                    an [entry reference]
  field occurrence  a discovered field of a [decision entry], preserving its [field role], contents
                    and place, with contained [profile_base.integration.references.occurrence]
                    evidence, including [entry reference] evidence where applicable
  successor evidence    the [entry reference] declared by an [entry form] to designate its
                        successor, with the resolved successor [entry identity] or
                        [profile_base.integration.finding.uncertain]
  former identity   an [entry identity] formerly borne by the same [decision entry], with the
                    declared whole- or in-part relation
  writer role evidence  the writer role declared for a [decision entry], preserving its concrete
                        statement and place
```

## Rules

```
  collection coverage  the recorded entries in the [profile_base.foundation.artifact]s the caller
                       supplies yield a [decision collection] and [owner attachment] for each owning
                       [profile_base.foundation.module] or [profile_base.foundation.workspace], each
                       collection containing its owner's [decision entry]s
  entry coverage       every recorded entry in the [profile_base.foundation.artifact]s the caller
                       supplies yields a [decision entry], and every declared field in one a
                       [field occurrence]
  decision history     every [decision entry] yields its [entry identity] and [entry form], its
                       identity scoped by its [decision collection]; every pointer-only [entry form]
                       yields [successor evidence], every declaration of an identity formerly borne
                       by the same entry yields [former identity], and every declaration of a writer
                       role yields [writer role evidence]
  entry reference discovery  every candidate designation of an [entry identity] within a
                             [decision collection] in the
                             [profile_base.foundation.artifact]s the caller supplies yields an
                             [entry reference] with collection-local visibility and base
                             [profile_base.integration.references.occurrence] and
                             [profile_base.integration.references.target identity] evidence where
                             established
  entry completeness   missing, duplicate, ambiguous or unsupported [decision collection],
                       [owner attachment], [decision entry], [entry identity], [entry form],
                       [field occurrence], [successor evidence], [former identity] or
                       [writer role evidence], or an unestablished [entry reference] designation,
                       visibility or target, yields one
                       [profile_base.integration.finding.uncertain] naming the affected entry or
                       collection and what remains open
```
