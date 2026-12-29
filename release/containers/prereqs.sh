#!/bin/sh
# Node from nodejs.org's binary distribution, on any Linux distribution, for
# the release gate's Node programs and `geng simulate`. Building Geng from its
# source tarball needs a C compiler alone, which the distribution's own
# packages give (each Containerfile). Run as root while an image is built, which
# is the only step with a network; the build itself has none.
set -eu
NODE=22.23.5

curl -fsSL "https://nodejs.org/dist/v$NODE/node-v$NODE-linux-x64.tar.xz" -o /tmp/node.tar.xz
mkdir -p /opt/node
tar -xJf /tmp/node.tar.xz -C /opt/node --strip-components=1
rm /tmp/node.tar.xz
ln -sf /opt/node/bin/node /usr/local/bin/node

node --version
