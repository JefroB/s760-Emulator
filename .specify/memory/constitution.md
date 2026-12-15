# S-760 development constitution

## Core principles

1. **Observed behavior before parity claims.** Distinguish original hardware, original firmware in native MAME, OS Next, and host models. Keep input identities and reproducible captures with nontrivial claims.
2. **Preserve the sampler contract.** Changes to firmware, storage formats, Wave RAM ownership, MIDI, and interrupt timing must respect existing call contracts and avoid corrupting user samples or blocking real-time input.
3. **Bounded hardware operations.** Measure and limit Wave RAM transfer size, IRQ-disabled intervals, foreground latency, and static RAM growth. Prefer data already passing through CPU buffers over rescanning large samples.
4. **Verify at the right layer.** Use targeted host tests for pure reduction/math, an OS Next build for memory/layout, and native MAME checks for actual CRT/LCD and control behavior. Physical claims require physical evidence.
5. **Keep findings and defects traceable.** Update the maintained bug backlog for defect state changes, preserve uncertainty, and link compact evidence from project documentation.

## Implementation constraints

The OS Next target is the Intel MCS-96 S-760 environment with banked code and bounded RAM. Original Roland binaries and sample disk templates stay immutable. The checkout may contain concurrent agent changes; edit only task-owned hunks and do not reset or rebase shared work.

## Workflow

For major features, write measurable requirements, a plan, and stable task IDs before production edits. Review the staged code against the spec, then run the narrowest checks that establish the acceptance criteria. Do not equate a host simulation with native or physical acceptance.

## Governance

This project draft records working constraints for Spec-Kit artifacts. Repository instructions and user requests take precedence. Changes to these principles should include a concrete reason and updated dependent specs.

**Version**: 0.1.0 draft | **Ratified**: pending | **Last Amended**: 2026-12-10
