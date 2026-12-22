#!/usr/bin/env bash
set -euo pipefail
build_root="${CODEX_TOUCH_BUILD_DIR:-$HOME/codex-touch-build}"
version="$(cat "$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)/VERSION")"
package="${CODEX_TOUCH_PACKAGE:-$build_root/packages/touch-pickers-$version}"
[[ -f "$package/touch-build.json" && -x "$package/bin/codex" ]] || {
    printf 'No touch build at %s. Run scripts/build-touch.sh in Debian first.\n' "$package" >&2
    exit 1
}
export CODEX_TOUCH=1
exec "$package/bin/codex" "$@"
