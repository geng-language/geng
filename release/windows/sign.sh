#!/bin/sh
# Signs a Windows exe or MSI with Gilbert's code signing certificate
# (docs/m4-windows.md §WN31): Certum's, its key in Certum's cloud, reached
# through SimplySign Desktop on beelink1, which must be logged in (a code from
# Gilbert's phone). The file is copied there, signed with Certum's RFC 3161
# timestamp, verified with `signtool verify /pa` and copied back. It replaces
# the file given once sign-check.py finds it to be that file, unchanged but for
# a good signature by the certificate the thumbprint names.
#
#   release/windows/sign.sh geng.exe
#   release/windows/sign.sh geng-VERSION-windows-x64.msi
#
# GENG_WINDOWS_HOST (beelink1) and GENG_SIGN_THUMBPRINT name another machine or
# certificate, and GENG_SIGN_CAFILE the CA certificates the chain is checked
# against, the system's by default. The file is left as it was when anything
# fails.
set -e
file=${1:?usage: release/windows/sign.sh FILE.exe|FILE.msi}
[ -f "$file" ] || { echo "sign.sh: no file $file" >&2; exit 1; }
host=${GENG_WINDOWS_HOST:-beelink1}
thumb=${GENG_SIGN_THUMBPRINT:-8BFCB2EA9F2D53D0497E39EA1C6C08D32796D8C2}
signtool='C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\signtool.exe'
dir=geng-sign-$$
# a name of its own there, since the file's may hold a space or a quote; its
# extension is kept, which signtool goes by
case $file in
*.exe) name=unsigned.exe ;;
*.msi) name=unsigned.msi ;;
*) echo "sign.sh: $file is neither an .exe nor an .msi" >&2; exit 1 ;;
esac
local_copy=$(mktemp)
trap 'rm -f "$local_copy"; ssh "$host" "Remove-Item -Recurse -Force $dir -ErrorAction SilentlyContinue" >/dev/null 2>&1 || true' EXIT

echo "== signing $file on $host"
# the login shell there is PowerShell 5: `;` between commands, `&` to run
# a quoted path, and $LASTEXITCODE for a program's failure
ssh "$host" "New-Item -ItemType Directory -Force $dir | Out-Null"
scp -q "$file" "$host:$dir/$name"
ssh "$host" "Set-Location $dir; & '$signtool' sign /sha1 $thumb /fd sha256 /tr http://time.certum.pl /td sha256 '$name'; if (\$LASTEXITCODE -ne 0) { exit 1 }; & '$signtool' verify /pa '$name'; if (\$LASTEXITCODE -ne 0) { exit 1 }" || {
    echo "sign.sh: signing failed; is SimplySign Desktop logged in on $host?" >&2
    exit 1
}
scp -q "$host:$dir/$name" "$local_copy"
python3 "$(dirname "$0")/sign-check.py" "$file" "$local_copy" "$thumb" ${GENG_SIGN_CAFILE:+"$GENG_SIGN_CAFILE"} || {
    echo "sign.sh: what came back is not $file signed by $thumb; $file left as it was" >&2
    exit 1
}
cp "$local_copy" "$file"
echo "== signed: $file"
