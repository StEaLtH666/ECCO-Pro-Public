#!/bin/bash
# Stage a SET of ECCO card bundles into the instance's www folder (read only copies of built bundles; nothing is built or changed in the worktrees).
# usage: stage_set.sh <set-name> <worktree-dir>[:tag,tag,...] ...      a worktree without tags stages every ecco-* bundle it has
# bundle of a tag: frontend/<tag>/dist/<tag>.js, else the folder-root frontend/<tag>/<tag>.js of a plain-JS card. The set is served as /local/ecco/sets/<set>/<tag>.js
# and described by /local/ecco/sets/<set>/manifest.json ({tag: {sha256, bytes, from}}), which the render tool reads to register the resources.
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
SET=$1; shift
D=$CFG/www/ecco/sets/$SET
rm -rf $D; mkdir -p $D
echo "{" > $D/manifest.json
FIRST=1
for spec in "$@"; do
  W=${spec%%:*}; TAGS=""
  case "$spec" in *:*) TAGS=${spec#*:};; esac
  [ -d "$W/frontend" ] || { echo "no frontend folder in $W"; exit 2; }
  if [ -z "$TAGS" ]; then TAGS=$(ls $W/frontend | grep '^ecco-' | tr '\n' ',' ); fi
  for tag in $(echo $TAGS | tr ',' ' '); do
    F=""
    for c in $W/frontend/$tag/dist/$tag.js $W/frontend/$tag/$tag.js; do [ -f "$c" ] && { F=$c; break; }; done
    [ -n "$F" ] || continue
    cp "$F" $D/$tag.js
    SUM=$(sha256sum $D/$tag.js | cut -c1-64); BYTES=$(stat -c %s $D/$tag.js)
    [ $FIRST = 1 ] || echo "," >> $D/manifest.json
    FIRST=0
    printf '  "%s": {"sha256": "%s", "bytes": %s, "from": "%s"}' "$tag" "$SUM" "$BYTES" "$(basename $W)" >> $D/manifest.json
  done
done
echo "" >> $D/manifest.json; echo "}" >> $D/manifest.json
echo "set $SET: $(grep -c sha256 $D/manifest.json) bundles"
