# The engine on knotrail.org/zero

The source of the first engine that runs on [knotrail.org/zero](https://knotrail.org/zero): the released players, their search and a small neural opponent, in one WebAssembly file. The live file was built on Knotrail 0.8.0. The source here uses 0.10.2.

`build.sh SITE` tests it, builds it and puts it into a checkout of the site. It needs that checkout, zig and PyTorch. The tests read `players/`, which `data.py` makes from the frozen archive.
