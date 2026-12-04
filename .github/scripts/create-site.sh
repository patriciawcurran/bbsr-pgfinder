#!/bin/bash
set -e
API="https://api.netlify.com/api/v1/sites"
SITES=$(curl -fsSG "$API" -H "Authorization: Bearer $NETLIFY_AUTH_TOKEN" --data-urlencode "name=bbsr-pgfinder")
ID=$(echo "$SITES" | jq -r '.[0].id // empty')
if [ -z "$ID" ]; then
  SITE=$(curl -fsS -X POST "$API" -H "Authorization: Bearer $NETLIFY_AUTH_TOKEN" -H "Content-Type: application/json" -d '{"name":"bbsr-pgfinder"}')
  ID=$(echo "$SITE" | jq -r '.id // empty')
fi
[ -n "$ID" ] || { echo "Netlify site creation failed"; exit 1; }
echo "NETLIFY_SITE_ID=$ID" >> "$GITHUB_ENV"
echo "Netlify Site ready: bbsr-pgfinder"
