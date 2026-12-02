+++
kind = "consumer"
implementation = "self"
prelude = []
+++
How the [default.item]s of a canonical Quoll [default.view block] align their statements, for whoever writes or formats one and for a structural checker: [required start]s, [alignment scope]s and adaptive [alignment class]es, exact statement and continuation [default.column]s, extreme-name [placement] and preservation of compliant line breaks, while [alignment slips] leave every [default.construct] readable as written.

## Structure

```
  required start   the [default.column] at which an [default.item]'s statement starts inline with
                   its minimum separation: its [default.item] indentation plus its name's length
                   plus two
  alignment scope  one group of a [default.view block], an `impl` stack included, or one contiguous
                   run of the [default.item]s outside every group; blank lines do not split a scope
  alignment class  one nonempty class in a partition of an [alignment scope]: its membership is
                   contiguous after the scope's [default.item]s are sorted by [required start],
                   independent of source order, its members' largest and smallest [required start]s
                   are at most six [default.column]s apart, and its own column is exactly its
                   largest [required start]
```

## Rules

```
  requires:
    class choice  choose the [alignment class] partition of each [alignment scope] with the fewest
                  classes, then the least total amount by which adjacent class [default.column]s
                  fall short of separation by four, then the least total extra padding, each
                  member's class [default.column] minus its [required start] summed over the scope,
                  then the lexicographically smallest sequence of class sizes in ascending
                  [required start] order; no fixed class-count cap applies
    placement     an [default.item]'s statement starts inline at its [alignment class]'s
                  [default.column] whenever its first unbreakable statement chunk fits there within
                  [default.width]; otherwise its name stands alone and its statement starts at the
                  smallest class [default.column] in its [alignment scope] that fits that chunk
                  within [default.width], or at its [default.item] indentation plus two where no
                  class fits
    continuations     every nonblank continuation of an [default.item]'s statement starts exactly at
                      the statement [default.column] selected by [placement]
    preserved breaks  an already compliant statement keeps its existing line breaks; a statement is
                      rewrapped only where changed statement or continuation [default.column]s,
                      [default.width] or [placement] require it, retaining the existing greedy
                      line-breaking behavior for that statement alone, with no whole-statement or
                      whole-document normalization otherwise

  ensures:
    alignment slips  a [default.construct] written against [class choice], [placement] or
                     [continuations] is still the [default.construct] it reads as
```
