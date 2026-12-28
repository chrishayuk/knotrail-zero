# ACCUMULATE · One compact player from three historical revisions

Written after fitting, before examining the combined players or generating new keys. The original 007D panels have been spent. Treat their union as a retrospective diagnostic. The independent test uses four further 600-board panels. All counts use board and training history together as the capability identity.

## Comparisons

The prior study fixed six histories, each with a five-specialist entry policy, a historical gate H and independent refits A and B. H, A and B can each supply a sixth move only if their trained gate allows it. All parameters and thresholds stay frozen. Test two fixed controls, taking the first available extra move in order A then B, or H then A then B. Entry acts on abstention. A historical retrieval option uses the original generation-100 selector and its controller state.

Use one shared template dictionary and the active additional columns, with no search at inference. Preserve each action's subsequent owner. The 1,248-byte routing table has 1,024 cells indexed by the five-way support masks for the original and entry moves when all gates abstain. The remaining 224 pair the nonempty subset of firing gates with entry support. Each cell chooses entry, H, A, B or the original. A disabled or abstaining gate returns entry. No state keys or tactical answers appear in the table.

## Training and qualification

Start both learners from entry. The internal historical set includes the 768 original calibration positions per history. Continue along that history's teacher experience up to 3,072 positions total, excluding earlier roots and reflections. For the extension, require at least one fixed specialist to demonstrate a nontrivial win against every legal defence in 512 calls. These are biased retention examples. The independent solver supplies no training targets.

Try the same ordered 500 proposals in both arms. Begin with six fixed gate orders and the complete generation-100 selector, then shuffle observed alternatives and resets at individual cells, recycling the candidate list as necessary. Some proposals have no effect. Strict accepts a higher total with zero lost training guarantees. Free accepts any higher total. Equal proposed changes do not imply equal CPU time. Recheck impacted strategies using the cells their prior proof or counterexample visited. A first behavioural difference must be at a visited cell. Recheck every root directly at 10, 100 and 500 proposals. Save every accepted table and count accepted revisions separately.

## Outcomes

The primary test is strict at 500 proposals against entry on fresh panels. Report every gain and loss by identity, including recovery of generation-100 wins, the proportion of the H/A/B/entry union realised, and wins outside that union. Report all accepted revisions including any intervening losses, and compare with free at the same budgets. Ten successive lossless acquisitions require ten accepted changes with gains and zero losses at each transition on the independent population, within the same history. A net gain alone is insufficient.

Preserve all six histories together when resampling whole boards within panels for 95% intervals. Verify every direct result in both traversal orders, including the original owner. Compare each shared decision with the separate parent implementations. Require the complete earlier joint counts to match 007D before attributing gains. On the 36 retrospective gains, test stored earlier players to distinguish recovery from first observation in the inventoried checkpoints. Newness is relative to this scope.

Draw four new streams once the source, plans, prior studies and previous exclusions are fixed. Exclude all 7,089,170 prior recorded roots up to reflection. Exclusions do not cover all transient positions. Retain only aggregate qualification results. Play against MCTS-100 on all four-move openings in both colours under five new opponent streams, 236200–236204, with the same seeds across arms. Measure thread CPU per decision. Time the separate historical gate as a parity control for the compact version. No deployment change.
