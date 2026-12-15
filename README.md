# Reply provenance replay

This reader checks whether the numbers of recipients in a recorded provenance
control match its separately recorded reference. It covers the four underlying
read events in one controlled collaboration run, not the six outer requests.
The identity of each recipient is deliberately absent.

The reader does not connect to a service or run a client, proxy, collector or
workload. It does not identify which read supplied a particular reply, establish
recipient-set equality, or generalize to natural or production traffic. See
`DATA.md` for what the counts do and do not show.

## Run offline

Use Linux with unprivileged user and network namespaces and Python 3.12. There
are no third-party Python dependencies. Start in a clean extraction of exactly
this reader tree (no `.git` or generated files). `TREE.json` identifies all
members other than itself; use its SHA-256 from the reviewed source revision,
not an untrusted copy. `PIN` below is that trusted SHA-256.

```sh
unshare -Urn python3.12 -I -B replay.py verify --manifest-sha256 "$PIN"
unshare -Urn python3.12 -I -B replay.py replay --manifest-sha256 "$PIN"
unshare -Urn env PYTHONNOUSERSITE=1 python3.12 -B -m unittest -v test_replay
unshare -Urn python3.12 -I -B replay.py verify --manifest-sha256 "$PIN"
```

The commands write no result files. A bad pin, different inventory, malformed
record, or capture count inconsistent with the frozen receipt exits nonzero.
If the network namespace cannot be created, the commands fail rather than
running without isolation. CI uses a Git archive of the reviewed tree and runs
the same verify–replay–test–verify sequence.

## License

The reader code uses the MIT license in [LICENSE](LICENSE). This candidate is not cleared for distribution.
