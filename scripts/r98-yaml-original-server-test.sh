#!/usr/bin/env bash
# Run the pinned upstream server itself, not a stand-in Express application.
# Disposable loopback-only test. No production identity, tokens or secrets.
set -euo pipefail
umask 077
root="$(realpath "$1")"
out="$(realpath "$2")"
private="$(mktemp -d)"
pid=
cleanup(){
  if test -n "$pid"; then kill -TERM "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
  rm -rf -- "$private"
}
trap cleanup EXIT
cd "$root"
test "$(id -u)" != 0
test "$(ip -json link show | jq 'length')" = 1
test "$(ip -json link show | jq -r '.[0].ifname')" = lo
test "$(ip -json route show default | jq 'length')" = 0
test ! -e .env
mkdir -p storage
export NODE_ENV=production ANYTHING_LLM_RUNTIME=docker SERVER_PORT=3001 STORAGE_DIR="$root/storage"
export CHECKPOINT_DISABLE=1 PRISMA_HIDE_UPDATE_MESSAGE=true DISABLE_TELEMETRY=true
export LLM_PROVIDER=ollama OLLAMA_BASE_PATH=http://127.0.0.1:9
export EMBEDDING_ENGINE=ollama EMBEDDING_BASE_PATH=http://127.0.0.1:9 EMBEDDING_MODEL_PREF=nomic-embed-text VECTOR_DB=lancedb
export SIG_KEY="$(openssl rand -hex 32)" SIG_SALT="$(openssl rand -hex 32)" JWT_SECRET="$(openssl rand -hex 32)"
node - <<'JS'
const assert=require("node:assert/strict"),{createRequire}=require("node:module"),fs=require("node:fs");
const bp=require.resolve("body-parser/package.json"),r=createRequire(bp);
const b=JSON.parse(fs.readFileSync(bp)),q=r("qs/package.json");
assert.equal(b.version,"1.20.4");
assert.match(q.version,/^6\.14\./);
assert.equal(require("yaml/package.json").version,"2.8.3");
console.log(JSON.stringify({parser_base:b.version,parser_qs:q.version,local_source_transplant:false,publisher_release:false,yaml_publisher:require("yaml/package.json").version}));
JS
# Upstream docker entrypoint uses these exact Prisma commands before index.js.
# Logs stay private: test-generated credentials must not become public artifacts.
if ! node_modules/.bin/prisma generate --schema=./prisma/schema.prisma > "$private/prisma-generate" 2>&1; then
  echo "Original Prisma client generation failed in disconnected namespace" >&2; exit 1
fi
if ! node_modules/.bin/prisma migrate deploy --schema=./prisma/schema.prisma > "$private/prisma-migrate" 2>&1; then
  echo "Original Prisma migration failed in disconnected namespace" >&2; exit 1
fi
echo "Original Prisma generate and migrate deploy passed"
node index.js > "$private/server.log" 2>&1 & pid=$!
ready=false
for attempt in $(seq 1 60); do
  if ! kill -0 "$pid" 2>/dev/null; then
    echo "Original server process exited before health gate" >&2
    # Print only a bounded error class, never raw environment or log lines.
    python3 - "$private/server.log" <<'PY'
import re,sys
s=open(sys.argv[1],errors="replace").read()
print("Observed runtime error classes:",sorted(set(re.findall(r"\b(?:MODULE_NOT_FOUND|ERR_[A-Z_]+|TypeError|ReferenceError|SyntaxError|PrismaClientInitializationError|EACCES|ENOENT|ECONNREFUSED)\b",s))))
PY
    exit 1
  fi
  if curl --noproxy '*' -fsS --max-time 2 http://127.0.0.1:3001/api/ping 2>/dev/null | jq -e '.online==true' >/dev/null; then ready=true; break; fi
  sleep 1
done
test "$ready" = true
base=http://127.0.0.1:3001
code="$(curl --noproxy '*' -sS -o "$private/malformed" -w '%{http_code}' -H 'Content-Type: application/json' --data-binary '{' "$base/api/embed/r98-disposable")"
test "$code" = 400
jq -e '.error=="Malformed request body."' "$private/malformed" >/dev/null
python3 - "$private/oversize" <<'PY'
import sys
with open(sys.argv[1],"w") as f:f.write('{"x":"'+'a'*(1024*1024)+'"}')
PY
code="$(curl --noproxy '*' -sS -o "$private/oversize-response" -w '%{http_code}' -H 'Content-Type: application/json' --data-binary @"$private/oversize" "$base/api/embed/r98-disposable")"
test "$code" = 413
jq -e '.error=="Request payload too large."' "$private/oversize-response" >/dev/null
# Native API auth gate; no credentials are used or persisted.
code="$(curl --noproxy '*' -sS -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' --data-binary '{"name":"R98 denied fixture"}' "$base/api/v1/workspace/new")"
test "$code" = 403
kill -0 "$pid"
kill -TERM "$pid"; wait "$pid" || true; pid=
python3 - "$root/storage/anythingllm.db" <<'PY'
import pathlib,sqlite3,sys
p=pathlib.Path(sys.argv[1]);assert p.is_file() and p.stat().st_size>0
with sqlite3.connect("file:"+str(p)+"?mode=ro",uri=True) as db:
    assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
print("Actual original server SQLite integrity passed")
PY
printf '%s\n' '{"local_source_transplant":false,"yaml_publisher_version":"2.8.3","original_server_entrypoint":true,"disconnected_loopback":true,"prisma_generate":true,"prisma_migrate":true,"ping":true,"malformed_json_400":true,"embed_size_413":true,"unauthorized_workspace_403":true,"sqlite_integrity":true,"frontend_collector_model_full_system_verified":false,"formal_repair":false,"production_clearance":false}' > "$out/original-server-verdict.json"
cat "$out/original-server-verdict.json"
