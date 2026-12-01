+++
implements = ["default"]
+++
How each target language's standard library provides [default].

## Rules

```
  ensures:
    delegation  provide [default] through the target language's standard library, adapting it only
                where needed to keep [default]'s promises
```
