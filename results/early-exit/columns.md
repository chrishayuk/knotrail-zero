# Reading the EARLY-EXIT ledgers

| File | Meaning |
|---|---|
| thresholds.txt | Smallest margin that allows a shortcut, per history |
| calibration.txt | Decisions sampled, shortcuts taken at that threshold, unsafe ones among them |
| holdout.txt | One line per kind of game: decisions, shortcuts, wrong moves, right moves with another controller, unsafe decisions, number of such games |
| games.txt | Results, own decisions, shortcuts, mean CPU, then against the full selector: games with a different move, games whose controller changed before any move did, better results, worse results |
| bench.txt | CPU per decision for each of 25 rounds on the same decisions |
| profile.txt | Decisions, unanimous ones, shortcuts of each kind and unanimous ones among them, then the cost of the original choice, one compiled policy, five votes, votes with features, and a full decision when unanimous and when disputed |
| panels.txt | Roots, wins of the original selector, of the full selector, of this method, original wins kept, full wins kept, wins gained |
| excluded.txt | Roots per panel, and those removed as contaminated |

A cluster row of panels.txt counts, over the six histories of one root, the wins of full, then of legacy, exit and first, each followed by the wins it shares with full. The last number is how many roots have those counts. The spent panel is the final holdout of GENERALISE.
