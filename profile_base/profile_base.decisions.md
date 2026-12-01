+++
prelude = []
+++
**BASE-1. Publish the minimum native-profile surface as profile_base, containing only the self-implementing [foundation.default] and the three abstract integration providers, with its root default and those four [foundation.interface]s exposed at their natural paths.**
*Because* native profiles need one small representation-neutral contract surface without optional canonical-reading capabilities or consumer semantics, while [foundation.package] boundaries make that minimum and its [foundation.dependency] direction explicit.
*Accepting* an empty [foundation.package] [foundation.dependency] list, no aggregate facade or duplicated part [foundation.item]s, an action-free self-implementing root, and direct whole-[foundation.interface] [integration.packages.exposure]s for the root, [foundation.default] and three integration providers.
*Rejected* retaining foundation and integration in one consumer-language [foundation.package]; combining the minimum and fuller provider surfaces in one [foundation.package]; naming this contract [foundation.package] `profile`; adding a consumer-semantic or workflow [foundation.dependency], optional full capabilities, a realizes relation, direct [foundation.item] aliases or aggregate facades to the native minimum.
*Formerly* QUOLL-13, in part
