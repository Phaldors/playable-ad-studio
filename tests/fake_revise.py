"""Fake revision command (for tests): does not call the real model. Usage: fake_revise.py runs/<run> [--model m]"""
import sys
print("revizyon 1 istek", flush=True)
print("[revizyon v00] ok -> v09", flush=True)
sys.exit(0)
