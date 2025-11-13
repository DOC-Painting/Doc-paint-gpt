#!/bin/bash
# Master Script: Build Sandbox + Start Full System
# Prioritizes getting Chrome DevTools (9222) ready first

set -e

cd "$(dirname "$0")"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Manus AI - Complete Build & Start"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Step 1: Clean rebuild of unified sandbox
echo "📦 Step 1: Building Unified Sandbox..."
cd OpenManus
./build_unified_sandbox.sh
cd ..
echo ""

# Step 2: Clean up old processes and containers
echo "🧹 Step 2: Cleaning up old processes..."
chmod +x restart_clean.sh
./restart_clean.sh
echo ""

# Step 3: Start the system
echo "🎬 Step 3: Starting Manus AI System..."
echo "   Priority: Chrome DevTools (port 9222) ready FIRST"
./start_manus_ui.sh
