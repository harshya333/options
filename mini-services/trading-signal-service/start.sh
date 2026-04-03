#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
exec python3 -u main.py
