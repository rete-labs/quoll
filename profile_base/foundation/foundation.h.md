+++
kind = "consumer"
implementation = "self"
"module lead" = true
prelude = []
+++
The representation-neutral core of a design: [artifact]s and [unit]s, [identity], [reference]s and their [target]s, and the structural and publication [unit]s consumers share.

## Structure

```
  identity    what makes something the same thing across statements and changes
  unit        a semantic container with [identity] and authority
  artifact    a concrete representation supplying statements about [unit]s through their [identity]
              and attachment, commonly but not necessarily a file, with no mandatory [identity]
              independent of those [unit]s, any [identity] it does bear distinct from theirs
  target      anything with [identity]
  reference   an occurrence in an [artifact] that designates a [target]

  item        a named member of a [unit], with [identity]
  interface   a [unit] stating the promises and freedoms its consumers may rely on
  module      a [unit] grouping and owning a coherent part of a design and its boundary
  body        a [unit] holding a [module]'s implementation choices

  package     a [unit] of publication, versioning and trust, composed of [unit]s
  dependency  another [package] that a [package] depends on
```
