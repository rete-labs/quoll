+++
kind = "consumer"
"module lead" = true
prelude = []
+++
The representation-neutral core concepts that consumers and provider integrations share.

## Structure

```
  defines:
    statement    something that supplies meaning, in whatever form it is written
    identity     what makes something the same thing across [statement]s and changes
    unit    a container, which may bear [identity]
    item    a named member of a [unit], with [identity]
    implementation       the relation through which what an [item] or a [unit] offers is carried out
                         by itself or by another [item] or [unit]
    item declaration     the part of an [item] that states what it offers, the offered side of an
                         [implementation] between [item]s
    item implementation  the part of an [item] through which it carries an [item declaration] out,
                         of its own [item] or of another [item], the carrying side of an
                         [implementation] between [item]s; one [item] implements another when its
                         [item implementation] carries out that other's [item declaration]; an
                         [item] may carry either part without the other, and both may coincide in
                         one [item]
    artifact     a set of [statement]s about [unit]s through the [identity] of the [unit]s and
                 [item]s that bear one, in one concrete representation, commonly but not necessarily
                 a file, with no mandatory [identity] independent of those [unit]s, any [identity]
                 it does bear distinct from theirs
    target  anything with [identity]
    pair    the one [target] that an [item declaration] and the [item implementation] carrying it
            out form together: the [item] itself where its two parts coincide, and otherwise a
            [target] whose [identity] is the two [item]s joined, distinct from either half's alone
    reference    a designation of a [target], in whatever form it is written

    module  a [unit] grouping and owning a coherent part of a design and its boundary, with
            [identity]
    module tree  a [module] and every [unit] and [item] nested in it

    package      a [unit] of publication, versioning and trust, composed of [unit]s, with [identity]
    dependency   another [package] that a [package] depends on
    workspace    a set of [package]s gathered by one declaration, which is itself no [package] and
                 bears no [identity] of its own
  open:
    workspace support  support for a [workspace], if it is ever required from profile_base
                       providers, will be a new interface in the `integration` [module]
```
