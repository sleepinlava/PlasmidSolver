# Contributing to PlasmidSolver

[Project board](docs/development/project.md) · [Developer guide](docs/development/README.md) · [Changelog](CHANGELOG.md) · [简体中文](CONTRIBUTING.zh-CN.md)

Open a small pull request directly for a typo or broken link. For changes to
defaults, outputs or publication, check [existing issues](https://github.com/sleepinlava/PlasmidSolver/issues)
first. Explain who is affected and how to verify the outcome. The priorities
and states below can be recorded in plain text.

## Propose and take work

- Use the [bug report](.github/ISSUE_TEMPLATE/bug_report.md) for a version, minimal reproduction, expected result and observed behavior. Use synthetic examples or public fixtures.
- Use the [change proposal](.github/ISSUE_TEMPLATE/change_request.md) to identify users, scope, alternatives and observable results.
- Keep sample identifiers, resource configurations, credentials, cluster addresses, raw logs and unpublished research out of public records. Contact a maintainer privately about sensitive issues.

Maintainers prioritize by user impact and ability to recover. **Urgent** covers
suspected incorrect results, data exposure or an unrecoverable regression.
Pause affected delivery and assess the impact. **This cycle** covers blockers
to the current objective. Put other proposals in the **backlog**. P0 through
P4 in the test suite describe test levels.

| State | Who acts | What moves the work forward |
| --- | --- | --- |
| Triage | Maintainer | Set priority, scope and a verifiable outcome. Link duplicates to the original and close them |
| Unassigned | Contributor | Take ownership and record dependencies, a review date and the verification approach |
| In progress | Owner | Submit one reviewable change with evidence and any gaps |
| In review | Reviewer and author | Check acceptance criteria, resolve blockers and record the review outcome |
| Done | Owner | Link the merged PR or accepted document or decision, attach evidence and update the board and follow-ups |

Mark blocked work on the board as waiting for a decision or a specific milestone.
Record the cause, condition for resuming, follow-up owner and next review date.
Take unresolved scope questions to a maintainer with the
evidence and trade-offs. For decisions affecting compatibility or multiple
modules, add a short record to the proposal and link it from the board.

> ID and status · Date and decision maker · User problem and non-goals · Options and costs · Choice and rationale · Acceptance and rollback · Follow-up items

## Submit and review

Follow the [source layout and naming guide](docs/development/repository.md). Run
`python3 -B tests/test_repository_layout.py -v` in the checkout before proposing a change.
Run [privacy checks](docs/development/repository.md#publication-scope) on the working files
and staged content before sharing changes. Avoid uploading raw logs or a copy of your working directory.

Keep each [PR](.github/pull_request_template.md) focused on one problem and
include the relevant tests and documentation. Follow repository titles such as
`docs(report): clarify figure downloads`. Explain why the change matters and
what users will observe. Add migration and recovery advice for breaking changes.

| Change | Evidence to review |
| --- | --- |
| Documentation only | Check links, anchors, examples and equivalent English and Chinese sections. State which software tests were omitted |
| Parameters, defaults, outputs or batch tables | Compare [parameters](docs/reference/parameters.md), [outputs](docs/reference/outputs.md) and [batch guidance](docs/guides/batches.md). Record regression results for old and new behavior |
| Reports or plots | Choose applicable [focused or integration tests](docs/development/README.md#run-focused-tests) and inspect the affected report content |
| Workflows or dependencies | Describe the scope of [mock](tests/mock_e2e/README.md) and [tiered tests](tests/nf-test/README.md). Report native execution separately |
| Containers or publication | Link [image checks](containers/README.md#ci-and-releases), identify affected images and state whether publication ran |

Record the commit, environment, scope, result and evidence. Distinguish passed,
failed, blocked by environment and unrun checks. Keep claims about mocked
behavior, native execution and accuracy separate.

Ask a reviewer familiar with the area to check correctness, complexity,
compatibility, tests and documentation. For blocking comments, explain the
impact and what would resolve it. Mark optional feedback as `Nit`. Label
self-review explicitly when working alone and identify anything that still
needs independent review. Before tagging a release, check the [publication rules](docs/development/README.md#release-and-rollback).

This approach adapts Google Engineering Practices on [small changes](https://google.github.io/eng-practices/review/developer/small-cls.html)
and [the standard of code review](https://google.github.io/eng-practices/review/reviewer/standard.html).
