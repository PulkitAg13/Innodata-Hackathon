#!/bin/bash
set -u

cd /app
mkdir -p /logs/verifier
cp /tests/test_feature.py /app/tests/test_feature.py

if pytest /app/tests/test_feature.py tests/test_utils/test_echo.py tests/test_utils/test_sentinel.py tests/test_utils/test_KeepOpenFile.py tests/test_utils/test_LazyFile.py tests/test_utils/test__detect_program_name.py -rA; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
