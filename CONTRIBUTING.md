# Contributing to Reply Provenance Count Replay

We welcome fixes to the offline reader, tests, and documentation. Please follow
our [Code of Conduct](CODE_OF_CONDUCT.md).

## Development process

GitHub receives changes through a one-way sync. Accepted contributions are
applied to the source repository first and appear on GitHub in a later sync.

The reader compares recorded recipient counts, not recipient identities or
sets. Keep changes to that offline comparison: do not run an agent, client,
collector, or live service.
Keep the observations separate from the reference. Do not change recorded
outcomes or denominators to make a test pass. Do not include private records,
identifiers, service details, or workflows that run new experiments.

## Pull requests

1. Fork the repository and branch from `main`.
2. Add or update tests and documentation for behavior changes.
3. Update `TREE.json` for changes to tracked reader files and run the offline
   verification, replay, and tests in the [README](README.md) from a clean archive.
4. Keep Python changes consistent with the surrounding code.
5. Complete the Contributor License Agreement (CLA) if you have not already.

You only need to complete the CLA once for Meta open source projects. The form
is at <https://code.facebook.com/cla>.

## Reporting issues

For reader bugs, open a GitHub issue with the revision, Python version, and
steps to reproduce the problem using the shipped inputs. Do not post private
records. For security bugs, follow the reporting steps at the
[Meta Bug Bounty program](https://bugbounty.meta.com/) instead of filing a
public issue.

## License

By contributing, you agree that your contributions will be licensed under the
root [LICENSE](LICENSE).
