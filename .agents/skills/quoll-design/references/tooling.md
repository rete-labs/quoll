# Tooling changes

## Scope

This reference applies to changes to checkers, formatters, reference or dependent analysis, and comparable repository tooling. A role prompt supplies it to every relevant tooling writer and reviewer. Its abstract obligations apply to the tool being changed; its graph obligations are specific to Quoll and do not make unrelated software work into graph processing.

## Contract and input inventory

Before changing a tool, state its contract and enumerate its permitted input classes and the dimensions relevant to its behavior, such as input forms, dependencies, identities, sizes, shapes, and prior state. Include malformed, degenerate, large, or cyclic inputs only where that contract admits them; do not impose a universal checklist on unrelated tools. State the required termination, completeness, failure, and resource behavior for those inputs so that implementation and review can distinguish a violation from an out-of-contract case.

## Non-vacuous regressions

For each defect, demonstrate that its regression fails under the old implementation and passes under the fix, and measure the original defect rather than an incidental symptom. Distinguish semantic evidence from structural or resource evidence: a parse, exit status, time bound, or memory bound alone does not establish correct meaning. Assert the required output or effect; an empty result is not passing evidence where findings or other output are required, and an intentionally empty result needs its own explicit expectation.

## Bounded real-input smoke

Run each changed command against actual repository inputs or the closest semantically valid integrated overlay. Record exit status and output for every changed command, and wall time, address-space limits and peak memory only where the change touches termination, recursion or resource behavior. At an intermediate migration stage, distinguish a semantic check whose input is currently invalid from structural commands that can still run; report the invalid semantic check as such rather than as a successful validation. Resource limits catch runaway defects but do not by themselves establish correctness.

## Independent review

Have an independent reviewer examine the whole defect class and every relevant admitted input dimension, not only the reported example. For nontrivial transformations, use differential, exhaustive, or property-based oracles when proportionate to the change, with independently derived expectations. No particular external dependency is required.

## Quoll graph application

Current Quoll exposure and reference traversals must terminate and return every contract-required result across direct self-exposure, including `default = "default"`; multi-node cycles; acyclic chains deeper than the host language's recursion limit; diamonds and repeated aliases; cross-package identities; direct, inherited, and transitive items; and stale sites subsequently retargeted. Graph depth must not consume the host language call stack. Tests and independent review cover these cases together with the relevant command-level semantic results, rather than treating traversal termination alone as completeness.

## Future general guidance

The abstract contract-inventory, regression, real-input smoke, and independent-review practice may later move into general authoring guidance. Each project and tool must then supply its own input inventory, real inputs, oracles, and resource bounds, while project-specific obligations such as Quoll's graph cases remain local. This reference does not define that future framework.
