#!/usr/bin/env bash
# End-to-end quality gate for the running Docker Compose stack.
# Exercises UI -> nginx -> PHP -> Flask model -> SQLite exactly as a browser would.
# Usage: [ORIGIN=<browser origin>] tests/e2e/e2e.sh [UI_URL] [API_URL]
#   defaults: http://localhost:4200 http://localhost:8080, ORIGIN=http://localhost:4200
#   against EC2:  ORIGIN=http://<ip> tests/e2e/e2e.sh http://<ip> http://<ip>
set -uo pipefail

UI="${1:-http://localhost:4200}"
API="${2:-http://localhost:8080}"
ORIGIN="${ORIGIN:-http://localhost:4200}"
EMAIL="e2e-$(date +%s)-$RANDOM@example.com"
PASS="Password-123"
FAILS=0
CHECKS=0

check() { # check "description" "expected" "actual"
  CHECKS=$((CHECKS + 1))
  if [ "$2" == "$3" ]; then echo "PASS  $1"; else echo "FAIL  $1 (expected '$2', got '$3')"; FAILS=$((FAILS + 1)); fi
}
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
json() { curl -s -H 'Content-Type: application/json' "$@"; }

echo "== Tier health =="
check "PHP API health"                       "ok"  "$(json "$API/api/health" | jq -r .status)"
check "ML model reachable through PHP schema" "season_year" "$(json "$API/api/schema" | jq -r '.fields[0].name')"
check "Frontend serves the UI"               "200" "$(code "$UI/")"
check "UI page contains the app root"        "yes" "$(curl -s "$UI/" | grep -q '<app-root' && echo yes || echo no)"
check "nginx proxies /api to PHP"            "php-backend" "$(json "$UI/api/health" | jq -r .service)"

echo "== CORS across container boundary =="
PRE=$(curl -s -i -X OPTIONS "$API/api/predict" -H "Origin: $ORIGIN" \
  -H 'Access-Control-Request-Method: POST' -H 'Access-Control-Request-Headers: authorization,content-type')
check "preflight returns 204"                "204" "$(echo "$PRE" | head -1 | awk '{print $2}')"
check "allowed origin is echoed"             "yes" "$(echo "$PRE" | grep -qi "^access-control-allow-origin: $ORIGIN" && echo yes || echo no)"
check "authorization header is allowed"      "yes" "$(echo "$PRE" | grep -i '^access-control-allow-headers' | grep -qi authorization && echo yes || echo no)"
check "unknown origin gets no CORS header"   "no"  "$(curl -s -i "$API/api/health" -H 'Origin: http://evil.example' | grep -qi '^access-control-allow-origin' && echo yes || echo no)"

echo "== User registration and login =="
REG=$(jq -nc --arg e "$EMAIL" --arg p "$PASS" '{name:"E2E",email:$e,password:$p}')
LOGIN=$(jq -nc --arg e "$EMAIL" --arg p "$PASS" '{email:$e,password:$p}')
BADLOGIN=$(jq -nc --arg e "$EMAIL" '{email:$e,password:"nope-nope"}')
WEAK='{"name":"x","email":"x@y.co","password":"short"}'
BADINPUT='{"over":99}'
check "register -> 201"                      "201" "$(code -X POST "$API/api/auth/register" -H 'Content-Type: application/json' -d "$REG")"
check "duplicate register -> 409"            "409" "$(code -X POST "$API/api/auth/register" -H 'Content-Type: application/json' -d "$REG")"
check "weak password -> 422"                 "422" "$(code -X POST "$API/api/auth/register" -H 'Content-Type: application/json' -d "$WEAK")"
check "wrong password -> 401"                "401" "$(code -X POST "$API/api/auth/login" -H 'Content-Type: application/json' -d "$BADLOGIN")"
TOKEN=$(json -X POST "$API/api/auth/login" -d "$LOGIN" | jq -r .token)
check "login returns a 64-char token"        "64" "${#TOKEN}"
check "me returns the account"               "$EMAIL" "$(json "$API/api/auth/me" -H "Authorization: Bearer $TOKEN" | jq -r .user.email)"
check "protected route without token -> 401" "401" "$(code "$API/api/predictions")"

echo "== Catalog listing and details =="
check "catalog total is 240"                 "240" "$(json "$API/api/matches?per_page=5" | jq -r .total)"
check "catalog page size respected"          "5"   "$(json "$API/api/matches?per_page=5" | jq -r '.items | length')"
check "outcome filter works"                 "true" "$(json "$API/api/matches?outcome=1&per_page=50" | jq -r '[.items[].actual_outcome] | all(. == 1)')"
check "details return model input"           "12"  "$(json "$API/api/matches/7" | jq -r '.input | length')"
check "unknown scenario -> 404"              "404" "$(code "$API/api/matches/9999")"
check "catalog is reachable through the UI proxy" "240" "$(json "$UI/api/matches" | jq -r .total)"

echo "== Research inference flow =="
SCENARIO=$(json "$API/api/matches/7")
BODY=$(echo "$SCENARIO" | jq -c '.input + {scenario_id: 7}')
PRED=$(json -X POST "$API/api/predict" -H "Authorization: Bearer $TOKEN" -d "$BODY")
check "prediction -> probability in [0,1]"   "true" "$(echo "$PRED" | jq -r '.win_probability >= 0 and .win_probability <= 1')"
check "model name is reported"               "Random Forest" "$(echo "$PRED" | jq -r .model)"
check "probabilities sum to 1"               "true" "$(echo "$PRED" | jq -r '((.win_probability + .lose_probability) - 1 | fabs) < 0.001')"
check "real outcome of the scenario returned" "$(echo "$SCENARIO" | jq -r .actual_outcome)" "$(echo "$PRED" | jq -r .scenario_actual_outcome)"
PID=$(echo "$PRED" | jq -r .id)
check "prediction was stored"                "true" "$(echo "$PRED" | jq -r .saved)"
check "invalid input -> 422"                 "422" "$(code -X POST "$API/api/predict" -H 'Content-Type: application/json' -H "Authorization: Bearer $TOKEN" -d "$BADINPUT")"
check "unauthenticated predict -> 401"       "401" "$(code -X POST "$API/api/predict" -H 'Content-Type: application/json' -d "$BODY")"

echo "== Result submission verified =="
check "history lists the stored prediction"  "$PID" "$(json "$API/api/predictions" -H "Authorization: Bearer $TOKEN" | jq -r '.items[0].id')"
check "prediction detail readable"           "200" "$(code "$API/api/predictions/$PID" -H "Authorization: Bearer $TOKEN")"
check "logout -> 200"                        "200" "$(code -X POST "$API/api/auth/logout" -H "Authorization: Bearer $TOKEN")"
check "token rejected after logout"          "401" "$(code "$API/api/auth/me" -H "Authorization: Bearer $TOKEN")"

echo
echo "E2E summary: $((CHECKS - FAILS))/$CHECKS checks passed"
[ "$FAILS" -eq 0 ]
