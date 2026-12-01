+++
kind = "consumer"
implementation = "self"
prelude = []
[exposes]
default = "default"
foundation = "foundation.default"
"integration.references" = "integration.references"
"integration.structure" = "integration.structure"
"integration.packages" = "integration.packages"
+++
The minimum representation-neutral surface for a native profile: the shared [foundation.default] and the [integration.references] and [integration.structure] evidence every native profile supplies, plus [integration.packages] evidence for one serving a quollified native [foundation.package], with no fuller provider capability or consumer meaning required.
