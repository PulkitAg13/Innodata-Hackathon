#!/bin/bash
set -u

cd /app
mkdir -p /logs/verifier
cp /tests/test_feature.py /app/tests/test_feature.py

if pytest /app/tests/test_feature.py tests/test_testing.py tests/test_options.py tests/test_stream_lifecycle.py -rA; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
