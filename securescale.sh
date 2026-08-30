#!/usr/bin/env bash
# SecureScale Bash Helper Script

if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo "Error: Python 3 is required to run SecureScale."
        exit 1
    else
        PYTHON_BIN="python"
    fi
else
    PYTHON_BIN="python3"
fi

$PYTHON_BIN securescale.py "$@"
