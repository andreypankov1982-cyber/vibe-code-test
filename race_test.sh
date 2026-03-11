#!/usr/bin/env bash

set -e

BASE_URL="http://127.0.0.1:8000"
MASTER_ID=2
REQUEST_ID=2

echo "Race test for request_id=${REQUEST_ID}, master_id=${MASTER_ID}"
echo "Make sure this request is assigned to this master before running."
echo

curl -i -X POST "${BASE_URL}/master/${MASTER_ID}/take" \
  -d "request_id=${REQUEST_ID}" &
PID1=$!

curl -i -X POST "${BASE_URL}/master/${MASTER_ID}/take" \
  -d "request_id=${REQUEST_ID}" &
PID2=$!

wait $PID1 || true
wait $PID2 || true

echo
echo "Expected result:"
echo "- one request returns 303 See Other"
echo "- second request returns 409 Conflict"