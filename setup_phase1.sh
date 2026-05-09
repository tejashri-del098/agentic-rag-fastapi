#!/usr/bin/env bash

# Phase 1 – Project Initialization & Environment
# This script automates the remaining setup steps.

# 1. Initialize a Git repository (only if not already a repo)
if [ ! -d ".git" ]; then
  echo "Initializing Git repository..."
  git init
  git add .
  git commit -m "Initial commit – project skeleton"
else
  echo "Git repository already initialized."
fi

# 2. Create a virtual environment named .venv (if it doesn't exist)
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
else
  echo "Virtual environment already exists."
fi

# 3. Activate the virtual environment and install dependencies
source .venv/bin/activate

# Upgrade pip first
pip install --upgrade pip

# Install required packages from requirements.txt
if [ -f "requirements.txt" ]; then
  echo "Installing dependencies from requirements.txt..."
  pip install -r requirements.txt
else
  echo "requirements.txt not found – skipping pip install."
fi

# 4. Create .env file from template if missing
if [ ! -f ".env" ]; then
  echo "Creating .env template..."
  cp .env.example .env 2>/dev/null || cp .env.template .env 2>/dev/null || echo "# Add your GEMINI_API_KEY below" > .env
fi

echo "Setup complete. Activate the environment with: source .venv/bin/activate"
