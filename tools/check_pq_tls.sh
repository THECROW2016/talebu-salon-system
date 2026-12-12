#!/bin/sh
# Does a website negotiate a post-quantum (hybrid ML-KEM) TLS key exchange?   usage: tools/check_pq_tls.sh your-app.up.railway.app [port]
# Needs OpenSSL 3.5 or newer (older versions cannot speak ML-KEM). Result is about the server at that hostname, i.e. the platform edge.
host="${1:?usage: $0 hostname [port]}"; port="${2:-443}"
ver=$(openssl version 2>/dev/null | awk '{print $2}')
if ! openssl list -kem-algorithms 2>/dev/null | grep -qi mlkem; then
  echo "Your OpenSSL ($ver) has no ML-KEM support. Install OpenSSL 3.5+ (e.g. 'brew install openssl@3' or a recent Linux image) and run again."; exit 2
fi
for group in X25519MLKEM768 X25519; do
  out=$(echo | openssl s_client -connect "$host:$port" -servername "$host" -tls1_3 -groups "$group" 2>&1)
  got=$(printf '%s\n' "$out" | sed -n 's/.*Negotiated TLS1.3 group: *//p' | head -1)
  echo "offered $group -> server chose: ${got:-<handshake failed>}"
  [ "$group" = X25519MLKEM768 ] && [ "$got" = X25519MLKEM768 ] && { echo "RESULT: post-quantum hybrid key exchange is ACTIVE for $host"; exit 0; }
done
echo "RESULT: $host only offers classical key exchange. Traffic recorded today could be decrypted by a future quantum computer. See docs/QUANTUM_SAFETY.md for options."; exit 1
