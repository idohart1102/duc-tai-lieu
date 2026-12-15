#!/usr/bin/env python3
"""Điểm vào: python3 forge.py <lệnh> ... (xem python3 forge.py -h)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge.cli import main
main()
