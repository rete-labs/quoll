+++
kind = "consumer"
implements = ["alignment"]
prelude = []
+++
How the [grammar.item]s of a Quoll [grammar.view block] align their statements, for whoever writes or formats one and for a structural checker: [required start]s, [alignment scope]s and adaptive [alignment class]es, exact statement and continuation [grammar.column]s, extreme-name [placement] and preservation of compliant line breaks, while [alignment slips] leave every [grammar.construct] readable as written.

## Structure

```
  required start   the [grammar.column] at which an [grammar.item]'s statement starts inline with
                   its minimum separation: its [grammar.item] indentation plus its name's length
                   plus two
  alignment scope  one group of a [grammar.view block], including one opened by its single
                   `implements` [grammar.opener], or one contiguous run of the [grammar.item]s
                   outside every group; blank lines do not split a scope
  alignment class  one nonempty class in a partition of an [alignment scope]: its membership is
                   contiguous after the scope's [grammar.item]s are sorted by [required start],
                   independent of source order, its members' largest and smallest
                   [required start]s are at most six [grammar.column]s apart, and its own column
                   is exactly its largest [required start]
```

## Rules

```
  requires:
    class choice  choose the [alignment class] partition of each [alignment scope] with the fewest
                  classes, then the least total amount by which adjacent class [grammar.column]s
                  fall short of separation by four, then the least total extra padding, each
                  member's class [grammar.column] minus its [required start] summed over the scope,
                  then the lexicographically smallest sequence of class sizes in ascending
                  [required start] order; no fixed class-count cap applies
    placement     an [grammar.item]'s statement starts inline at its [alignment class]'s
                  [grammar.column] whenever its first unbreakable statement chunk fits there within
                  [grammar.width]; otherwise its name stands alone and its statement starts at the
                  smallest class [grammar.column] in its [alignment scope] that fits that chunk
                  within [grammar.width], or at its [grammar.item] indentation plus two where no
                  class fits
    continuations     every nonblank continuation of an [grammar.item]'s statement starts exactly at
                      the statement [grammar.column] selected by [placement]
    preserved breaks  an already compliant statement keeps its existing line breaks; a statement is
                      rewrapped only where changed statement or continuation [grammar.column]s,
                      [grammar.width] or [placement] require it, retaining the existing greedy
                      line-breaking behavior for that statement alone, with no whole-statement or
                      whole-document normalization otherwise

  alignment slips  a [grammar.construct] written against [class choice], [placement] or
                   [continuations] is still the [grammar.construct] it reads as
```
