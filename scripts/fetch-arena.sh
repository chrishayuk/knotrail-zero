#!/bin/bash
# Optional published data only. The weights are local and excluded from git.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/crossover
cd work/crossover
fetch() {
  local dest="$1" digest="$2" path="$3"
  if [[ ! -e "$dest" ]]; then
    local tmp
    tmp=$(mktemp "$dest.XXXXXX")
    curl --fail --silent --show-error --location --proto '=https' "https://huggingface.co/$path" -o "$tmp"
    echo "$digest  $tmp" | shasum -a 256 -c -
    mv -n "$tmp" "$dest"
  fi
  echo "$digest  $dest" | shasum -a 256 -c -
}
fetch arena.pt d323100d3a6edfc4de331fd294b04b25fb733a3489740f21484ec52ba7b6141e arena-education/2.5-alphazero-connect4-weights/resolve/0fcc06cd60c8df7cb3ce7d84085b7c8b459604d9/model.pt
if [[ "${1:-}" == "--exam" ]]; then
  fetch pons.json edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762 datasets/arena-education/connect4-pons-eval/resolve/049bbb8440a58168d9b1ad165c48dfb466ab4438/pons_eval_dataset.json
fi
