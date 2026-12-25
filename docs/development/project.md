# PlasmidSolver project plan and work board

[Project home](../../README.md) · [Contributing and review](../../CONTRIBUTING.md) · [Release and rollback](README.md#release-and-rollback) · [简体中文](project.zh-CN.md)

## Release objective

Ship PlasmidSolver 1.0.0 as one source archive and five Linux AMD64 images.
Users should be able to verify every download against the same Git commit.
The release covers packaging and software checks. It makes no claim about
performance on real samples or biological accuracy.

## Work board

| Item | Owner | Acceptance criteria |
| --- | --- | --- |
| PS-01 Scope | Maintainer | Match the version in the manifest, [changelog](../../CHANGELOG.md) and Git tag. Document migration steps in both languages. |
| PS-02 Privacy | Reviewer | Inspect the staged files and the extracted archive. Run the [privacy checks](repository.md#publication-scope) on both. Check the full public history before the first push. |
| PS-03 Validation | Test maintainer | Record the commit, environment, checks and gaps. Include invalid inputs and the controlled report test. |
| PS-04 Distribution | Release owner | Verify the [image checks](../../containers/README.md#ci-and-releases), the source checksum and anonymous access to all five versioned images. Record the digests on the release. |

## Tracking decisions

Use one issue per change. Record the owner, review date, impact, evidence and
any unresolved risk. Move the issue from open to in progress, then to review.
Close it when the reviewer confirms the acceptance criteria. Mark self-review
explicitly. Keep detailed logs and operational records private.

Use the [release checklist](README.md#release-and-rollback) to document
the decision and recovery plan. If a check fails, pause distribution and
record the conditions for resuming it. Keep published version tags unchanged.
Choose a previously verified commit and its matching image digests for recovery.
If none exists, withdraw the affected release and issue a corrected version.
