#!/bin/sh
# What a user installs before building Geng from its source tarball, on any
# Linux distribution: GHC and cabal from ghcup's binary distributions, and Node
# from nodejs.org's. The distribution's own packages give the C toolchain and
# the libraries GHC links (each Containerfile). Run as root while an image is
# built, which is the only step with a network; the build itself has none.
set -eu
GHC=9.10.3
CABAL=3.12.1.0
NODE=22.23.5

export GHCUP_INSTALL_BASE_PREFIX=/opt
curl -fsSL https://downloads.haskell.org/~ghcup/x86_64-linux-ghcup -o /usr/local/bin/ghcup
chmod +x /usr/local/bin/ghcup
ghcup install ghc "$GHC" --set
ghcup install cabal "$CABAL" --set
for tool in ghc ghc-pkg cabal; do
    ln -sf "/opt/.ghcup/bin/$tool" "/usr/local/bin/$tool"
done

curl -fsSL "https://nodejs.org/dist/v$NODE/node-v$NODE-linux-x64.tar.xz" -o /tmp/node.tar.xz
mkdir -p /opt/node
tar -xJf /tmp/node.tar.xz -C /opt/node --strip-components=1
rm /tmp/node.tar.xz
ln -sf /opt/node/bin/node /usr/local/bin/node

ghc --version
cabal --version
node --version
