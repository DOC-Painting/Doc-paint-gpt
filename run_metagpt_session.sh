#!/bin/bash
# This script lives INSIDE the container (or is mounted)
# It handles the environment setup and execution of the MetaGPT session

# 1. Activate the virtual environment
if [ -f "/opt/metagpt-venv/bin/activate" ]; then
    source /opt/metagpt-venv/bin/activate
elif [ -f "/usr/local/bin/activate" ]; then
    source /usr/local/bin/activate
else
    echo "⚠️  Warning: Could not find venv activation script. Running with system python."
fi

# 2. Arguments
SESSION_ID="$1"
WORKSPACE_DIR="$2"

if [ -z "$WORKSPACE_DIR" ]; then
    echo "❌ Error: No workspace directory provided."
    echo "Usage: $0 <session_id> <workspace_dir>"
    exit 1
fi

# 3. Navigate to the workspace directory
cd "$WORKSPACE_DIR" || { echo "❌ Error: Could not cd to $WORKSPACE_DIR"; exit 1; }

# 4. Execute the Python script
# Execute the MetaGPT runner module
# We add the current directory to PYTHONPATH so python can find the openmanus module
export PYTHONPATH=$PYTHONPATH:$(pwd)
python3 -m openmanus.metagpt_runner --session-id "$SESSION_ID" --workspace "$WORKSPACE_DIR"
