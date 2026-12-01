+++
kind = "provider"
prelude = []
+++
Representation-neutral design and rich-source evidence: [relation evidence], explicit [implementation declaration]s and [default relation]s, [pair evidence] with [pair target identity], and [view occurrence], [view membership], [direction evidence], [open evidence] and [label occurrence] mappings over base structural identities, without consumer legality or rich interpretation.

## Structure

```
  relation evidence  a discovered implements or includes declaration in a
                     [profile_base.foundation.artifact], preserving its relation spelling, place,
                     attached [profile_base.foundation.unit] and
                     [profile_base.integration.references.target identity] as supplied, including a
                     declaration whose target or use is invalid
  implementation declaration  an explicit self or owning-body declaration attached through
                              [profile_base.integration.structure.interface mapping] or
                              [profile_base.integration.structure.body mapping], preserving its
                              spelling, place and declared owner without deciding whether it is
                              legal
  default relation    a discovered default-interface relation, preserving its module and interface
                      identities under [profile_base.integration.structure.module mapping] and
                      [profile_base.integration.structure.interface mapping], its concrete form and
                      its [profile_base.foundation.artifact] place
  pair evidence       a discovered impl declaration, preserving its interface identity, both item
                      identities, concrete form, place and attachment under
                      [profile_base.integration.structure.interface mapping] and
                      [profile_base.integration.structure.item mapping], including an incomplete or
                      invalid declaration as evidence
  pair target identity  the [profile_base.foundation.identity] attributed to a [pair evidence]'s
                        logical promise-and-realization target, distinct from either half's identity
                        and supplied without deciding whether the pair is lawful
  view occurrence     a discovered declared view in a [profile_base.foundation.artifact], preserving
                      its spelling, place and attached [profile_base.foundation.unit], whether or
                      not its view kind is recognized
  view membership     the association of an item identity supplied by
                      [profile_base.integration.structure.item mapping] with a [view occurrence],
                      preserving declaration order and concrete attachment without assigning rich
                      meaning
  direction evidence  the direction spelling and attachment of a declared rule or group in a
                      [view occurrence], preserved as written without interpreting its force
  open evidence       the open-marker spelling and attachment of a declared item in a
                      [view occurrence], preserving its statement and place without answering or
                      classifying the question
  label occurrence    a discovered label in a [profile_base.foundation.artifact], preserving its
                      exact spelling, place and attached item or recorded-entry identity without
                      assigning consumer meaning
```

## Rules

```
  requires:
    relation completeness  every implements, includes, self, body, default and impl declaration in
                           the provider's declared [profile_base.foundation.artifact] scope yields
                           [relation evidence], an [implementation declaration], a
                           [default relation] or [pair evidence] as applicable, including invalid,
                           ambiguous and unresolved declarations rather than only accepted ones
    implementation evidence  every [implementation declaration] and [default relation] preserves
                             explicit self, owning-body and default ownership evidence and its exact
                             attachment, with no legality judgement supplied by this provider
    pair identity             every [pair evidence] joins its interface identity and both item
                              identities and receives [pair target identity] where determined;
                              missing or ambiguous halves yield a
                              [profile_base.integration.references.uncertain finding], never a pair
                              inferred from shared spelling or location
    view coverage             every declared view yields a [view occurrence] and every declared item
                              attachment yields [view membership], including an unknown view kind,
                              which remains opaque rather than being discarded or normalized
    rich markers              every direction, open and label marker yields [direction evidence],
                              [open evidence] or [label occurrence] with exact spelling and
                              attachment preserved
    rich uncertainty          missing, ambiguous or unsupported view, membership, direction, open or
                              label evidence yields a
                              [profile_base.integration.references.uncertain finding]; no rich
                              promise is derived from base structure alone and no gap is silently
                              omitted
```
