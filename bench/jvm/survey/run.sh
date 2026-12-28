#!/usr/bin/env bash
# The probes docs/m6-jvm.md cites. `run.sh` fetches what they need into
# .harness-work/jvm-survey and runs all six at once: about half a minute once fetched.
# JAVA21 and JAVA25 name JDK homes; without them they come from nixpkgs.
# Jenkins and Ghidra need JDKs with AWT, so not headless ones.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=${WORK:-$(cd "$here/../../.." && pwd)/.harness-work/jvm-survey}
dl=$work/dl
mkdir -p "$dl"
nixjdk() { nix --extra-experimental-features 'nix-command flakes' build --no-link --print-out-paths "nixpkgs#$1"; }
J21=${JAVA21:-$(nixjdk jdk21)}/bin
J25=${JAVA25:-$(nixjdk jdk25)}/bin
google=https://dl.google.com/android/maven2/com/android/tools
central=https://repo1.maven.org/maven2
get() { [ -s "$dl/$1" ] || { curl -sfL -o "$dl/$1.part" "$2" && mv "$dl/$1.part" "$dl/$1"; }; }
pids=()
get r8.jar $google/r8/9.6.3/r8-9.6.3.jar & pids+=($!)
get aapt2.jar $google/build/aapt2/9.5.3-16666295/aapt2-9.5.3-16666295-linux.jar & pids+=($!)
get apksig.jar $google/build/apksig/9.5.3/apksig-9.5.3.jar & pids+=($!)
# Stands in for the SDK's android.jar, which needs the SDK's license accepted.
get android-all.jar $central/org/robolectric/android-all/16-robolectric-13921718-2/android-all-16-robolectric-13921718-2.jar & pids+=($!)
get servlet.jar $central/jakarta/servlet/jakarta.servlet-api/5.0.0/jakarta.servlet-api-5.0.0.jar & pids+=($!)
get jenkins.war https://get.jenkins.io/war-stable/2.580.3/jenkins.war & pids+=($!)
get ghidra.zip https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip & pids+=($!)
for p in "${pids[@]}"; do wait "$p"; done
d8() { "$J21/java" -cp "$dl/r8.jar" com.android.tools.r8.D8 "$@"; }

shape() {
  local w=$work/shape; rm -rf "$w"; mkdir -p "$w"
  for row in "$J21 21 Modern" "$J25 25 Modern" "$J21 8 Plain"; do
    read -r j rel name <<<"$row"; mkdir -p "$w/$name$rel"
    "$j/javac" -Xlint:-options -d "$w/$name$rel" --release "$rel" "$here/shape/$name.java"
    echo "$name --release $rel: $("$j/java" -cp "$w/$name$rel" "$name")"
    for api in 24 26 34; do
      mkdir -p "$w/dex"; d8 --min-api $api --lib "$dl/android-all.jar" --output "$w/dex" "$w/$name$rel"/*.class 2>"$w/log"
      echo "  d8 --min-api $api: $(stat -c %s "$w/dex/classes.dex") bytes"
    done
  done
}
classfile() {
  local w=$work/classfile; rm -rf "$w"
  for v in 49 50 51 65; do
    mkdir -p "$w/$v" "$w/dex"; python3 "$here/classfile/classfile.py" $v "$w/$v/Loop.class"
    for j in "$J21" "$J25"; do
      echo "version $v, no StackMapTable, JDK $("$j/java" -version 2>&1 | head -1 | cut -d'"' -f2): $({ "$j/java" -cp "$w/$v" Loop 2>&1 || true; } | grep -oE '^[0-9]+$|VerifyError.*' | head -1)"
    done
    d8 --min-api 26 --output "$w/dex" "$w/$v/Loop.class" >"$w/log" 2>&1; echo "  d8: accepted, $(grep -c Warning "$w/log" || true) warning(s)"
  done
}
javac() {
  local w=$work/javac; rm -rf "$w"; mkdir -p "$w/out"; python3 "$here/javac/gen.py" "$w/gen"
  local t=$(date +%s%N); "$J21/javac" -proc:none -g -d "$w/out" "$w"/gen/*.java; echo "javac: $((($(date +%s%N) - t) / 1000000)) ms"
  for n in 1000 3000 10000; do
    python3 -c "n=$n; print('class Deep { static Object id(Object o){return o;} static Object d(){ return '+'id('*n+'null'+')'*n+'; } }')" >"$w/Deep.java"
    for x in "" -J-Xss512m; do "$J21/javac" $x -d "$w" "$w/Deep.java" >"$w/log" 2>&1 && r=compiles || r=fails; echo "a call nested $n deep, javac ${x:-default stack}: $r"; done
  done
}
jenkins() {
  local w=$work/jenkins; rm -rf "$w"; mkdir -p "$w"/{all,cls,hpi/WEB-INF/lib,home/plugins,home/init.groovy.d}
  unzip -qoj "$dl/jenkins.war" 'WEB-INF/lib/*.jar' -d "$w/all"; cp "$dl/servlet.jar" "$w/all"
  "$J21/javac" -proc:full -d "$w/cls" -cp "$w/all/*" "$here"/jenkins/geng/hello/*.java 2>/dev/null
  # The manifest goes in the inner jar as well: without it Jenkins refuses to
  # persist the plugin's classes (ForbiddenClassException).
  "$J21/jar" cfm "$w/hpi/WEB-INF/lib/geng-hello.jar" "$here/jenkins/plugin.mf" -C "$w/cls" .
  "$J21/jar" cfm "$w/home/plugins/geng-hello.jpi" "$here/jenkins/plugin.mf" -C "$w/hpi" .
  cp "$here/jenkins/run.groovy" "$w/home/init.groovy.d/"
  JENKINS_HOME=$w/home "$J21/java" -Djava.awt.headless=true -Djenkins.install.runSetupWizard=false -jar "$dl/jenkins.war" --httpListenAddress=127.0.0.1 --httpPort="${PORT:-18099}" >"$w/log" 2>&1 &
  local p=$!
  for _ in $(seq 120); do grep -q 'PROBE done' "$w/log" && break; kill -0 $p 2>/dev/null || break; sleep 0.5; done
  kill $p 2>/dev/null || true; wait $p 2>/dev/null || true
  grep PROBE "$w/log"; grep -q "PROBE result=SUCCESS" "$w/log"
}
android() {
  local w=$work/android; rm -rf "$w"; mkdir -p "$w"/{cls,dex,a2}
  unzip -qo "$dl/aapt2.jar" -d "$w/a2"; chmod +x "$w/a2/aapt2"
  "$J21/javac" --release 21 -cp "$dl/android-all.jar" -d "$w/cls" "$here/android/org/geng/hello/Main.java"
  d8 --min-api 26 --lib "$dl/android-all.jar" --output "$w/dex" "$w"/cls/org/geng/hello/*.class 2>"$w/log"
  "$w/a2/aapt2" link -I "$dl/android-all.jar" --manifest "$here/android/AndroidManifest.xml" -o "$w/unsigned.apk"
  (cd "$w/dex" && zip -q ../unsigned.apk classes.dex)
  "$J21/keytool" -genkeypair -keystore "$w/debug.p12" -storetype PKCS12 -storepass geng-debug -alias geng -keyalg EC -dname CN=debug -validity 9999 2>/dev/null
  "$J21/java" -cp "$dl/apksig.jar" "$here/android/Sign.java" "$w/debug.p12" "$w/unsigned.apk" "$w/hello.apk" 2>/dev/null
  "$w/a2/aapt2" dump badging "$w/hello.apk" | grep -E '^(package|minSdk|targetSdk|launchable)'
  echo "$(stat -c %s "$w/hello.apk") bytes: $w/hello.apk"
}
ghidra() {
  local w=$work/ghidra g=$work/ghidra-install/ghidra_12.2_PUBLIC; rm -rf "$w"; mkdir -p "$w"/{cls,home}
  [ -e "$work/ghidra-install/done" ] || { rm -rf "$work/ghidra-install"; mkdir -p "$work/ghidra-install"; unzip -qo "$dl/ghidra.zip" -d "$work/ghidra-install"; touch "$work/ghidra-install/done"; }
  # Class files a Java 21 host could load too: Ghidra 12.2 itself needs 25.
  "$J25/javac" -proc:none -Xlint:-options -source 21 -target 21 -d "$w/cls" -cp "$(find "$g/Ghidra" -path '*/lib/*.jar' | tr '\n' ':')" "$here"/ghidra/geng/hello/*.java 2>"$w/javac.log" || { cat "$w/javac.log"; return 1; }
  local x=$g/Ghidra/Extensions/GengHello; rm -rf "$x"; mkdir -p "$x/lib"
  cp "$here/ghidra/extension.properties" "$x/"; : >"$x/Module.manifest"; "$J25/jar" cf "$x/lib/GengHello.jar" -C "$w/cls" .
  # A native program: Ghidra turns every analyzer but its own off for a class file.
  # Ghidra refuses a project under a directory whose name starts with a dot,
  # as .harness-work does.
  local project; project=$(mktemp -d)
  # A home of its own, so no setting of the person running this is read or written.
  HOME=$w/home XDG_CONFIG_HOME=$w/home XDG_CACHE_HOME=$w/home JAVA_HOME=${J25%/bin} JAVA_HOME_OVERRIDE=${J25%/bin} PATH=$J25:$PATH \
    timeout 100 "$g/support/analyzeHeadless" "$project" probe -import "$(readlink -f /bin/true)" -scriptPath "$here/ghidra/scripts" -postScript Probe.java >"$w/log" 2>&1 || true
  rm -rf "$project"
  grep PROBE "$w/log" || true
  for want in 'PROBE analyzer:' 'PROBE plugin found:'; do grep -q "$want" "$w/log" || { echo "missing: $want"; tail -30 "$w/log"; return 1; }; done
}
probes=("$@"); [ $# -gt 0 ] || probes=(shape classfile javac jenkins android ghidra)
pids=(); for p in "${probes[@]}"; do (set -e; "$p") >"$work/$p.out" 2>&1 & pids+=($!); done
bad=0; for i in "${!pids[@]}"; do wait "${pids[$i]}" && s=ok || { s=FAILED; bad=1; }; echo "== ${probes[$i]}: $s"; cat "$work/${probes[$i]}.out"; done
exit $bad
