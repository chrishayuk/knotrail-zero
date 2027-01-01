# Source from a Foundation replay script, after enabling errexit.
bash foundation/night/backup.sh
source_repo=$PWD
revision=$(git rev-parse --verify "$revision^{commit}")
inputs=${ZERO_EVIDENCE:-"$PWD/work/night/recovery"}
if [[ ! -d "$inputs" && -z "${ZERO_EVIDENCE:-}" ]]; then
    inputs="$PWD/../foundation-learn/work/night/recovery"
fi
root=$(cd "$inputs/$revision" && pwd -P)
(cd "$root" && shasum -a 256 -c "$manifest.sha256")
if [[ "${1:-}" == "--check-inputs" ]]; then exit 0; fi
repo=$(mktemp -d "${TMPDIR:-/tmp}/zero-replay.XXXXXXXX")
trap 'rm -rf -- "$repo"' EXIT
repo=$(cd "$repo" && pwd -P)
