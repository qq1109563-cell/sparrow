#!/usr/bin/env bash
set -Eeuo pipefail

REPO_URL="${SPARROW_REPO_URL:-https://github.com/qq1109563-cell/sparrow.git}"
ROOT="${SPARROW_ROOT:-$PWD/sparrow-validation}"
DATA="${SPARROW_DATA_DIR:-$PWD/sparrow-validation-data}"
HOST="${SPARROW_HOST:-127.0.0.1}"
PORT="${SPARROW_PORT:-22122}"
PYTHON_BIN="${SPARROW_PYTHON:-python3}"
LOG="$DATA/validate-server.log"

step() { printf "\n==> %s\n" "$*"; }
die() { printf "ERROR: %s\n" "$*" >&2; exit 1; }
on_error() { printf "FAILED at line %s. See %s\n" "$1" "$LOG" >&2; }
trap 'on_error $LINENO' ERR

command -v git >/dev/null || die "git is required"
command -v curl >/dev/null || die "curl is required"
command -v "$PYTHON_BIN" >/dev/null || die "$PYTHON_BIN is required"

step "Clone or reuse repository"
if [[ -e "$ROOT/.git" ]]; then
  git -C "$ROOT" rev-parse --verify HEAD >/dev/null || die "invalid checkout: $ROOT"
elif [[ -e "$ROOT" ]]; then
  die "$ROOT exists but is not a git checkout"
else
  printf "Cloning private repository. Git will prompt for credentials if needed.\n"
  git clone "$REPO_URL" "$ROOT"
fi
cd "$ROOT"

step "Create venv and install dependencies"
if [[ ! -x venv/bin/python ]]; then "$PYTHON_BIN" -m venv venv; fi
venv/bin/python -m pip install --upgrade pip
venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt tzdata

step "Prepare isolated repository-external configuration"
mkdir -p "$DATA" && chmod 700 "$DATA"
export ANTHROPIC_PROXY_DATA_DIR="$DATA"
export ANTHROPIC_PROXY_CONFIG="$DATA/config.json"
export SPARROW_VALIDATE_ROOT="$ROOT"
export SPARROW_VALIDATE_PORT="$PORT"
venv/bin/python - <<'PY'
import json, os
from pathlib import Path
root = Path(os.environ["SPARROW_VALIDATE_ROOT"])
data = Path(os.environ["ANTHROPIC_PROXY_DATA_DIR"])
cfg = json.loads((root / "config.example.json").read_text(encoding="utf-8"))
cfg["listen"] = {"host": "127.0.0.1", "port": int(os.environ["SPARROW_VALIDATE_PORT"])}
cfg["channels"] = []
cfg["oauthAccounts"] = []
cfg["apiKeys"] = {}
cfg.pop("management", None)
cfg["stateDbPath"] = str(data / "state.db")
cfg["runtimeStatePath"] = str(data / "runtime-cache.json")
cfg["durableStatePath"] = str(data / "durable-state.json")
cfg["logDir"] = str(data / "logs")
cfg["openai"] = {"store": {"enabled": False, "dbPath": str(data / "openai_response_store.db")}}
cfg["pricing"] = {**(cfg.get("pricing") or {}), "autoUpdate": False}
cfg["updateChecker"] = {"enabled": False, "autoUpdate": False, "silentUpdate": False, "ignoredVersions": []}
cfg["statusMonitor"] = {"enabled": False}
cfg["network"] = {**(cfg.get("network") or {}), "monitor": {"enabled": False}}
target = Path(os.environ["ANTHROPIC_PROXY_CONFIG"])
target.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
target.chmod(0o600)
print(target)
PY

step "Run isolated pytest"
venv/bin/python src/tests/isolated_pytest.py -q

step "Start local service"
rm -f "$LOG"
venv/bin/python server.py >"$LOG" 2>&1 &
SERVER_PID=$!
cleanup() { if kill -0 "$SERVER_PID" 2>/dev/null; then kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true; fi; }
trap cleanup EXIT
BASE="http://$HOST:$PORT"
for _ in {1..60}; do
  if curl --silent --show-error --fail "$BASE/ui/" >/dev/null 2>&1; then break; fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then cat "$LOG" >&2; die "server exited before ready"; fi
  sleep 1
done
curl --silent --show-error --fail "$BASE/ui/" >/dev/null || { cat "$LOG" >&2; die "service did not become ready"; }

step "Read generated managementKey and create session"
MGMT_KEY=$(venv/bin/python - <<'PY'
import json, os
from pathlib import Path
cfg = json.loads(Path(os.environ["ANTHROPIC_PROXY_CONFIG"]).read_text(encoding="utf-8"))
key = (cfg.get("management") or {}).get("managementKey")
if not isinstance(key, str) or len(key.encode()) < 48: raise SystemExit("management key was not generated")
print(key)
PY
)
BODY=$(venv/bin/python -c 'import json,sys; print(json.dumps({"grantType":"managementKey","managementKey":sys.argv[1]}))' "$MGMT_KEY")
SESSION_JSON=$(curl --silent --show-error --fail -H 'Content-Type: application/json' -d "$BODY" "$BASE/api/management/v1/auth/sessions")
SESSION=$(printf "%s" "$SESSION_JSON" | venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["data"]["credential"])')
[[ -n "$SESSION" ]] || die "empty session credential"
AUTH=(-H "Authorization: Bearer $SESSION")

step "Check management API endpoints"
for path in auth/session meta capabilities overview runtime/status channels; do
  curl --silent --show-error --fail "${AUTH[@]}" "$BASE/api/management/v1/$path" >/dev/null
done

step "Check Web UI index and static asset"
INDEX=$(curl --silent --show-error --fail "$BASE/ui/")
ASSET=$(printf "%s" "$INDEX" | sed -nE 's#.*src="(/ui/assets/[^"]+)".*#\1#p' | head -n1)
[[ -n "$ASSET" ]] || die "no asset reference in /ui/"
curl --silent --show-error --fail "$BASE$ASSET" >/dev/null

step "Run local OpenAI and WorkBuddy routing checks"
venv/bin/python - <<'PY'
from src.openai.channel.registration import register_factories
from src.channel.registry import _channel_factories
from src.openai.channel.api_channel import OpenAIApiChannel
from src.channel.workbuddy_oauth_channel import WorkBuddyOAuthChannel
register_factories()
assert "openai-chat" in _channel_factories and "openai-responses" in _channel_factories
openai = OpenAIApiChannel({"name":"local-openai", "baseUrl":"http://127.0.0.1:9/v1", "protocol":"openai-chat", "models":[{"real":"gpt-local", "alias":"gpt-local"}], "enabled":True})
assert openai.supports_model("gpt-local") == "gpt-local"
workbuddy = WorkBuddyOAuthChannel({"provider":"workbuddy", "uid":"local-workbuddy", "email":"local@example.invalid", "realm":"cn", "domain":"copilot.tencent.com", "models":["gpt-local"], "enabled":True})
assert workbuddy.protocol == "openai-chat" and workbuddy.provider == "workbuddy"
assert workbuddy.supports_model("gpt-local") == "gpt-local"
print("LOCAL_CHANNEL_ROUTING_OK")
print("NO_UPSTREAM_REQUESTS_SENT")
PY
printf "\nVALIDATION PASSED\ncheckout=%s\ndata=%s\nserver_log=%s\n" "$ROOT" "$DATA" "$LOG"

