#!/bin/sh
# Erlang/OTP for the BEAM target, built from its source tarball (releasing.md
# Dgmk88): Geng's BEAM output needs OTP 27.3.4.3, or 28.1 or later
# (m2-beam.md §BM27), and Beam.Terminal needs 28 (m4-terminal.md Dgmk117),
# which none of the images' distributions packages. The version is the one
# devbox.json pins for development, and the tarball is checked against the
# digest GitHub publishes for the release's asset. Run as root while an image is
# built, after the distribution's C toolchain, ncurses and OpenSSL headers are
# in (each Containerfile).
#
# Kept: erts, kernel, stdlib, compiler (erlc), sasl and systools (geng release),
# crypto (Random's strong_rand_bytes) and the rest a plain build makes. Left
# out: wx, the Java interface, ODBC and the GUI tools, which nothing of Geng's
# uses and which would need libraries the images do not have.
set -eu
OTP=28.5.0.11
SHA256=8a16d1cc815be6c3ae327cfafb56bc84b309334867df2cf477e6778dd215d717

cd /tmp
curl -fsSL "https://github.com/erlang/otp/releases/download/OTP-$OTP/otp_src_$OTP.tar.gz" -o otp.tar.gz
echo "$SHA256  otp.tar.gz" | sha256sum -c -
tar -xzf otp.tar.gz
cd "otp_src_$OTP"
./configure --prefix=/opt/otp \
    --without-wx --without-javac --without-odbc \
    --without-debugger --without-observer --without-et \
    --with-ssl >/tmp/otp-configure.log
make -j"$(nproc)" >/tmp/otp-make.log 2>&1 || { tail -n 40 /tmp/otp-make.log; exit 1; }
make install >/dev/null
cd /tmp
rm -rf "otp_src_$OTP" otp.tar.gz /tmp/otp-*.log
for tool in erl erlc escript; do
    ln -sf "/opt/otp/bin/$tool" "/usr/local/bin/$tool"
done

# the version, and crypto, which a build without OpenSSL leaves out silently
erl -noshell -eval '
    {ok, V} = file:read_file(filename:join([code:root_dir(), "releases", erlang:system_info(otp_release), "OTP_VERSION"])),
    ok = application:load(crypto),
    _ = crypto:strong_rand_bytes(8),
    io:format("OTP ~s, erts ~s, crypto ok~n", [string:trim(V), erlang:system_info(version)]),
    halt().'
