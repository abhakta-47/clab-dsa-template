#!/bin/bash

# Detect mode based on mount path or explicit flag
# For Client:
CONFIG="/home/.evaluationScripts/lab_config.yaml"
TESTS="/home/.evaluationScripts/tests"
SOURCE="/home/labDirectory"

# For Server (Different paths):
# CONFIG="/clabTAWorkSpace/serverEvalScripts/lab_config.yaml"
# TESTS="/clabTAWorkSpace/serverEvalScripts/tests"

# Call the Universal Runner
python3 /clab/core/runner.py "$CONFIG" "$SOURCE" "$TESTS"
