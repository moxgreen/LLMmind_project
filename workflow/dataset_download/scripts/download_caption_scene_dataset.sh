#!/usr/bin/env bash
# edited with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-16, see docs/changelog/developers/ for details
set -euo pipefail

LINKS="$1"
OUTDIR="$2"

mkdir -p "$OUTDIR"

while IFS= read -r url || [[ -n "$url" ]]; do
    [[ -z "$url" ]] && continue
    url="${url//$'\r'/}"

    relpath="$(python3 -c '
import sys
from urllib.parse import urlparse, parse_qs, unquote

url = sys.argv[1]
qs = parse_qs(urlparse(url).query)
p = qs.get("path", [""])[0]
print(unquote(p).lstrip("/"))
' "$url")"

    if [[ -z "$relpath" ]]; then
        echo "Could not extract path from: $url" >&2
        continue
    fi

    outfile="$OUTDIR/$relpath"
    mkdir -p "$(dirname "$outfile")"

    if [[ -s "$outfile" ]]; then
        echo "Already exists, skipping -> $outfile"
        continue
    fi

    echo "Downloading -> $outfile"

    tmpfile="${outfile}.part"
    max_attempts=20
    attempt=1

    while true; do
        set +e
        wget \
            --continue \
            --server-response \
            --tries=1 \
            --timeout=90 \
            --read-timeout=90 \
            -O "$tmpfile" \
            "$url" 2> "${tmpfile}.wget.log"
        status=$?
        set -e
    
        if grep -q "HTTP/.* 403" "${tmpfile}.wget.log"; then
            echo "HTTP 403 Forbidden. Skipping inaccessible file:" >&2
            echo "  $url" >&2
            echo "$url" >> "${OUTDIR}/forbidden_urls.txt"
            rm -f "$tmpfile" "${tmpfile}.wget.log"
            break
        fi

        if [[ "$status" -eq 0 ]]; then
            mv "$tmpfile" "$outfile"
            rm -f "${tmpfile}.wget.log"
            break
        fi

        if grep -q "HTTP/.* 429" "${tmpfile}.wget.log"; then
            sleep_time=$((attempt * 10))
            echo "SciDB returned HTTP 429. Sleeping ${sleep_time}s before retry ${attempt}/${max_attempts}..."
        else
            sleep_time=$((attempt * 10))
            echo "wget failed with exit code ${status}. Sleeping ${sleep_time}s before retry ${attempt}/${max_attempts}..."
            cat "${tmpfile}.wget.log" >&2
        fi

        if [[ "$attempt" -ge "$max_attempts" ]]; then
            echo "Failed after ${max_attempts} attempts: $url" >&2
            rm -f "$tmpfile" "${tmpfile}.wget.log"
            exit "$status"
        fi

        sleep "$sleep_time"
        attempt=$((attempt + 1))
    done

    # Slow down between successful downloads too.
    sleep 5

done < "$LINKS"