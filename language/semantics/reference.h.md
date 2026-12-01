+++
kind = "consumer"
implementation = "self"
"module lead" = true
prelude = []
+++
Representation-neutral [reference] meaning: interpretation of [profile_base.integration.references.occurrence], [profile_base.integration.references.reference sight], [profile_base.integration.references.target identity] and [profile_base.integration.references.resolution] evidence, with [profile_full.references.alias resolution], [profile_full.references.selected bindings] and [profile_full.design.pair target identity], into the [profile_base.foundation.identity] a designation denotes and the invariants of its [resolved] rule, independently of the [profile_base.foundation.artifact] carrying either.

## Structure

```
  reference    a [profile_base.foundation.reference] considered as the relation between its
               designation and the [profile_base.foundation.target] it denotes: its
               [profile_base.integration.references.occurrence] is interpreted under
               [profile_base.integration.references.reference sight] and
               [profile_base.integration.references.resolution], with
               [profile_full.references.alias resolution] and
               [profile_full.references.selected bindings] supplying contextual designations and
               [profile_full.design.pair target identity] identifying a jointly carried
               [profile_base.foundation.target]; its meaning and [profile_base.foundation.target]
               [profile_base.foundation.identity] are independent of where its occurrence or
               [profile_base.foundation.target] is stored, and a shortened designation is contextual
               only where it leaves one possible [profile_base.foundation.target]
```

## Rules

```
  requires:
    resolved    every [reference] has exactly one [profile_base.foundation.target], including one
                jointly carried by two correlated design statements and identified by
                [profile_full.design.pair target identity], under the same rule for an internal or
                external reader; [profile_base.integration.references.target identity] and
                [profile_base.integration.references.resolution] evidence, together with
                [profile_full.references.alias resolution] and
                [profile_full.references.selected bindings], supply no exception to that rule; an
                ambiguous or unsupported designation fails explicitly rather than being settled by
                storage, spelling or precedence, and no rule infers a common
                [profile_base.foundation.identity] across independent renames
```
