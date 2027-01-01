# Knotrail Zero · Experimental history

These studies continue the [search study](search-study/README.md) from 0b47e0b, through Zero XV and the [measurement proposal for XVI](search-study/xvi/CONTRIBUTION.md). The work after them is in [foundation](foundation/README.md). No study here changed a released player.

## Where to start

* [Transfer to Othello](search-study/iii/README.md) records what transferred and why the absence test failed.
* [Earlier learning](search-study/vi/README.md) tests whether removing an acquired address can change what a player learns while preserving its initial moves.
* [Counterfactual histories](search-study/viii/README.md) compares restoring a dependency with restoring a revision and replaying learning.
* [Calibration](search-study/xv/README.md) compares a learned adjustment with a simple paired mean. The adjustment improved allocation on the primary panels. Choosing between competing approved moves remained unresolved.

For a lightweight check, run these commands at the repository root in a disposable checkout with Python 3.12. The scripts execute notebook cells on recorded data. They require no training or opponent downloads.

~~~sh
python3 search-study/vi/notebook.py
python3 search-study/xv/notebook15.py
(cd search-study/xv && shasum -a 256 --quiet -c SHA256SUMS)
~~~

The individual reproduction guides explain compute requirements, frozen assessment populations, dependencies and limitations. References to local-only availability, plans and host paths in those guides describe the experiment at the time. Some full studies require external inputs or rebuilding earlier local tools. No supplied benchmark constitutes a human rating.

## Publication review

The [identifier map](search-study/public-commits.tsv) lists the original research commit in the first column and its public counterpart in the second, in chronological order. Use it for historical references in protocols and reports. The 142 steps retain their order, timestamps and experimental conclusions, including unsuccessful replications. Commit addresses use the account’s GitHub noreply address. Original identifiers refer to local history.

The review covered historical file versions, including superseded files, notebook cells, nested ZIP and gzip evidence and embedded SQLite bytes. It checked credential patterns, personal paths, large objects, external inputs and release boundaries. A scan cannot guarantee the absence of sensitive information.

* One local rehearsal path now uses a repository-relative name. Its dependent checksum records were updated. Experimental observations were preserved.
* The browser integration step contributes only the [independent replay helpers](search-study/othello-replay) used in later investigations. Imports and their manifests reflect that extraction. That step left out the Othello browser package. It was added to main later, in [othello-web](othello-web/README.md), with its models and evidence.
* Separate language model measurements were omitted from two notes. The proposed counterfactual tests remain.
* Large research files include compressed graph snapshots. The largest is the 28 MiB learning checkpoint under search-study/consume/results. The study keeps these for reproducibility. Scratch builds and local working archives are excluded.

The [project licence](LICENSE) is reproduced from the public main branch at 2642d95. External opponent implementations, proprietary checkpoints and evaluation payloads are outside this publication. The [opponent reproduction guide](search-study/twin/reproduce.md) lists separate inputs and their sources. The research includes Zero's own comparison harnesses, game observations and results. Readers who obtain external material should check the corresponding upstream terms.
