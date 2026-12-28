# Recovery test for the inactive histories

**The local archive is `work/archives/inactive-9cfbc75/`. Keep the whole directory together.** It occupies 2,141,947,044 bytes, about 1.995 GiB. It is on the same volume as the originals and cannot protect against loss of that volume. No original was replaced or removed. Nothing under `work/for-converter/` was included. The archive is private and ignored by Git.

[Independent checksums](SHA256SUMS) · [Repository counts](repositories.tsv) · [Recovery evidence](restoration.txt)

| Content | Files | Bytes before compression |
|---|---:|---:|
| Database main files | 236 | 7,548,178,432 |
| WAL files, including three nonempty | 7 | 14,650,816 |
| Shared-memory files | 7 | 229,376 |
| All historical work files, including the above | 11,421 | 8,110,009,906 |
| Git bundle, offline dependencies and configuration | 3,453 | 96,147,958 |
| Total | 14,874 | 8,206,157,864 |

The original inventory included the protected fixture. This snapshot excludes it, includes all the other inactive work files, and adds offline build inputs. There are 12,724 unique payloads. The manifest maps each path to a SHA-256, size, modification time and mode. A second index maps each unique digest to its own compressed stream. Each path is restored as an independent regular file, including sidecars for identical main files. The archive preserves the bytes needed for these experiments. It does not record ACLs, Finder metadata, extended attributes or empty directories. The separate Git bundle carries the full ancestry of HEAD at 9cfbc75. It excludes later work, other unmerged branches and uncommitted source edits.

## Restore from the project root

Use a trusted local copy of the checksum file in this directory. Choose a new destination with room for roughly 9 GiB of restored files and build products. The helper refuses to restore over an existing directory. The archive contains all Rust dependency sources pinned in Cargo.lock, including Knotrail v0.8.0 at da17de7f. Bring an appropriate Rust toolchain, Git, Python 3.12, a C toolchain and the platform SDK.

```sh
a=work/archives/inactive-9cfbc75
dest=work/archives/new-restoration
(cd "$a" && shasum -a 256 -c ../../../results/archival/SHA256SUMS)
python3 "$a/restore.py" restore "$a" "$dest" 0f7be636194b76a7aeb973d5d584450d93a65fc317577e3cf78a763db723047c
python3 "$a/restore.py" check "$dest"
scripts/history-benchmark.sh "$dest"
scripts/history-resume.sh "$dest"
python3 scripts/history-verify.py "$dest" replay
```

The restoration contains the historical files under `work/` and the bundled project and vendored dependencies under `build/`. For an independent working checkout, use the following in the restored directory. Copy an experiment and all its siblings into the checkout's work directory before using it. Opening SQLite can change its sidecars.

```sh
git clone build/zero.bundle project
cp -R build/vendor build/.cargo project/
(cd project && cargo build --frozen --release --bin zero)
```

For a later snapshot, stop historical writers and use `scripts/history-create.sh NAME` with a fresh name. The builder checks the inventory before and after packing and rejects links. This is a quiescent file snapshot, so a live writer is inappropriate. The builder excludes archives, the protected fixture and the active achievable study. Review exclusions if another study is active. Keep independent copies of the new manifest and script digests. Verify a separate restoration before any decision about originals.

## What passed

* Every restored file matched its source digest. A second read after the tests confirmed all restored bytes, and the original 11,420 historical inputs apart from the live test log were rehashed successfully. The earlier test log is in the archive.
* Disposable copies passed SQLite integrity and foreign-key checks. Knotrail loaded all 236 repositories with immediate verification, traversed 903 branch tips and reconstructed 13,563 distinct reachable revisions summed across databases. A second pass replayed the edits behind every tip with `verify_history`. No external packs were reported. Shared ancestors are counted once within each database in the ledger.
* The restored Git bundle built offline with an initially empty Cargo home. Exporting a copy of the finished run matched all [31 benchmark checksums](../../bench/full-loop/SHA256SUMS). The previous 380-case [intervention report](../adversary/interventions.txt) reproduced byte for byte.
* The engine opened copies of all three nonempty-WAL repositories. Each exported completed players through generation nine, starting with generation zero. The interrupted seed-one benchmark had also recorded the value update of generation ten. Resuming there through generation thirty gave the same 31 hashes and the same final Knotrail commit as the stored run.
* A separate [rebuild of CAPABILITY](../../scripts/achievable-recheck.sh) added the later Rust experiment code to the restored checkout and used the historical inputs. The fit, training ledgers, gates, allocation results, sixth columns and 19 exclusion files matched byte for byte. It drew no new qualification positions.

## Restoring the subsequent research code

The local incremental Git bundle `work/archives/capability.bundle` and its `.sha256` sidecar accompany the archive. Keep them with the baseline archive and save an independent copy of the digest. The bundle requires the base Git history from `9cfbc75`. It adds the subsequent research code, results and reports. New local training roots can be rebuilt using the [study reconstruction commands](../achievable/README.md#offline-inspection-and-verification).

With the clean project clone from the restoration instructions above, run the following from the original project root. The clone must be a disposable restoration. The final command checks the aggregate replication result without requiring any new training or examination.

```sh
bundle="$PWD/work/archives/capability.bundle"
shasum -a 256 -c "$bundle.sha256"
git -C "$dest/project" bundle verify "$bundle"
git -C "$dest/project" fetch "$bundle" HEAD
git -C "$dest/project" checkout --detach FETCH_HEAD
git -C "$dest/project" fsck --full
(cd "$dest/project" && python3 scripts/handoff-replica-audit.py | cmp - results/handoff-replica/summary.txt)
```
