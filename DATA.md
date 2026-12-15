# Reply provenance: recorded recipient counts

`observations.json` has one anonymous row per underlying read event: captured,
joined, number of current recipients linked, and number of later recipients
linked, in that order. `reference.json` records the sizes of the separately
specified current and later reference sets, plus the frozen capture receipt.
The four positional keys are local to this reader. No identities, reply bodies,
requests, timestamps or collection metadata are included.

All four underlying reads in this one controlled run were captured and joined;
the capture recount checks the original receipt for this slice. Current and
later linked recipient counts both match their reference counts for 4/4 read
events. A zero-recipient later set is a real observation, not a missing value.
The reader compares per-event cardinalities before pooling so an overcount
cannot cancel an undercount. Matching cardinalities cannot prove membership
identity, execution attribution or coverage of other traffic. The six outer
requests are not the denominator for any number emitted by the reader.
