#!/bin/bash
set -u

cd /app
mkdir -p /logs/verifier
cp /tests/test_feature.py /app/tests/test_feature.py

if pytest /app/tests/test_feature.py tests/test_termui.py tests/test_utils/test_echo.py -rA; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
