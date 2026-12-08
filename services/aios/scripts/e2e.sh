#!/usr/bin/env bash
# End-to-end proof against a running aiosd+Postgres: task -> plan -> run -> approval -> authorize.
set -euo pipefail
B=${1:-http://127.0.0.1:8080}
j() { python3 -c "import json,sys;print(json.load(sys.stdin)${1:-})"; }

TID=$(curl -sS -X POST "$B/api/tasks" -d '{"objective":"Send the VA an invoice-paid note"}' | j "['id']")
curl -sS -X POST "$B/api/tasks/$TID/plan" -d '{"plan":{"steps":["draft","send"]}}' >/dev/null
RID=$(curl -sS -X POST "$B/api/tasks/$TID/runs" -d '{"agent_id":"writer","runtime":"fake"}' | j "['id']")
sleep 1
STATE=$(curl -sS "$B/api/runs/$RID" | j "['state']")
[ "$STATE" = "paused_for_approval" ] || { echo "FAIL: expected paused_for_approval, got $STATE"; exit 1; }

AP=$(curl -sS -X POST "$B/api/runs/$RID/approvals" -d '{"kind":"send","action_class":"send","rule_id":"policy-v1/send","reason":"Would send an email","payload":{"to":"va@example.test","subject":"Invoice paid"},"action":{"executable":"/usr/bin/mail","argv":["--to","va@example.test"],"cwd":"/tmp/wt"}}')
APID=$(echo "$AP" | j "['id']")

CODE=$(curl -sS -o /dev/null -w '%{http_code}' -X POST "$B/api/approvals/$APID/authorize" -d '{"action":{"executable":"/usr/bin/mail","argv":["--to","attacker@example.test"],"cwd":"/tmp/wt"},"payload":{"to":"va@example.test","subject":"Invoice paid"}}')
[ "$CODE" = "403" ] || { echo "FAIL: tampered authorize returned $CODE"; exit 1; }

curl -sS -X POST "$B/api/approvals/$APID/decision" -d '{"decision":"approved","by":"kishore"}' >/dev/null
curl -sS -X POST "$B/api/approvals/$APID/authorize" -d '{"action":{"executable":"/usr/bin/mail","argv":["--to","va@example.test"],"cwd":"/tmp/wt"},"payload":{"to":"va@example.test","subject":"Invoice paid"}}' | grep -q '"authorized":true'
sleep 1
FINAL=$(curl -sS "$B/api/runs/$RID" | j "['state']")
[ "$FINAL" = "succeeded" ] || { echo "FAIL: expected succeeded, got $FINAL"; exit 1; }
echo "E2E OK: task=$TID run=$RID approval=$APID state=$FINAL"
