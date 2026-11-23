#!/bin/bash
# Usage: run.sh <case-dir>   runs the out.js that probe.sh built (it exports
# Gren.Main.init; plain `node out.js` prints nothing). main must be `Task Never {}`,
# printing with `import Console` / `Console.write "text\n"`.
cd "$1" && systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 -- timeout 60 /home/gram/prj/geng-lang/.devbox/nix/profile/default/bin/node -e "require('./out.js').Gren.Main.init()"
