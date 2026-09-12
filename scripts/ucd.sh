#!/usr/bin/env bash
# Fetch the Unicode Character Database files the table generator reads, at the
# version `scripts/ucd-pins.tsv` pins, and check them against the checksums in
# that file. `docs/unicode.md` U3, `docs/m1b-str.md` §T16, D161.
#
#   ./scripts/ucd.sh              # fetch what is missing, verify everything
#   ./scripts/ucd.sh --verify     # verify only; never touch the network
#
# `vendor/unicode/<version>/` is git-ignored like the rest of `vendor/`, for the
# same reason: it is someone else's bytes, and this file plus the checksums is
# all this repository records about them. The tables generated *from* them are
# checked in, in the `core` fork, so a build never needs this directory — only
# `scripts/unicode-tables.py` does.
#
# The checksum is the pin and the URL is not: unicode.org's `Public/<version>/`
# directories are immutable once a version is final, but a fetch that silently
# got something else would put a wrong table in `core` with nothing to say so.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
pins="$root/scripts/ucd-pins.tsv"
dest="$root/vendor/unicode"

verify_only=0
case "${1-}" in
    --verify) verify_only=1 ;;
    '') ;;
    *) echo "usage: $(basename "$0") [--verify]" >&2; exit 2 ;;
esac

fetched=0
missing=0

while IFS=$'\t' read -r version path want; do
    case "$version" in ''|'#'*) continue ;; esac
    file="$dest/$version/$path"

    if [ ! -f "$file" ]; then
        if [ "$verify_only" -eq 1 ]; then
            echo "missing: $file"
            missing=$((missing + 1))
            continue
        fi
        mkdir -p "$(dirname "$file")"
        url="https://www.unicode.org/Public/$version/ucd/$path"
        echo "fetching $url"
        curl -fsS -o "$file" "$url"
        fetched=$((fetched + 1))
    fi

    got="$(sha256sum "$file" | cut -d' ' -f1)"
    if [ "$got" != "$want" ]; then
        echo "checksum mismatch: $file" >&2
        echo "  want $want" >&2
        echo "  got  $got" >&2
        exit 1
    fi
done < "$pins"

if [ "$missing" -gt 0 ]; then
    echo "$missing file(s) missing; run $(basename "$0") without --verify"
    exit 1
fi

echo "UCD verified ($fetched fetched) under $dest"
