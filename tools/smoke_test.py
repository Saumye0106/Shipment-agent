#!/usr/bin/env python3
"""Live-weather smoke test: starts the server with SHIPMENT_LIVE=1, runs one real lane,
and confirms the trace reports Open-Meteo as the weather source.

Requires a real internet connection. NOT run in CI.
Usage:  python tools/smoke_test.py
     or: make smoke
"""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 18500
DB   = ROOT / 'data' / 'smoke_test.db'


def wait_for_server(url, retries=30, delay=0.5):
    for _ in range(retries):
        try:
            urllib.request.urlopen(url, timeout=1)
            return True
        except Exception:
            time.sleep(delay)
    return False


def main():
    env = {
        **os.environ,
        'SHIPMENT_LIVE': '1',
        'PORT': str(PORT),
        'SHIPMENT_DB': str(DB),
    }
    print(f'Starting server on port {PORT} with SHIPMENT_LIVE=1 ...')
    proc = subprocess.Popen(
        [sys.executable, '-m', 'backend.server'],
        cwd=ROOT, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    try:
        health_url = f'http://127.0.0.1:{PORT}/api/health'
        if not wait_for_server(health_url):
            out = proc.stdout.read().decode()
            print(f'FAIL: server did not start.\nOutput:\n{out}')
            sys.exit(1)
        print('Server up. Running Shanghai → Los Angeles ...')

        payload = json.dumps({
            'origin': 'shanghai',
            'destination': 'los angeles',
            'weight_kg': 1000,
            'budget_usd': 500000,
            'deadline_days': 40,
            'save': False,
        }).encode()
        req = urllib.request.Request(
            f'http://127.0.0.1:{PORT}/api/ship',
            data=payload,
            headers={'Content-Type': 'application/json'},
        )
        result = json.load(urllib.request.urlopen(req, timeout=20))

        sources = result.get('data_sources', [])
        live_confirmed = any('Open-Meteo' in s and 'offline' not in s.lower() for s in sources)

        # Print weather trace steps regardless of outcome
        print('\nWeather trace steps:')
        for step in result.get('agent_trace', []):
            if 'weather' in step['action'].lower():
                print(f"  [{step['action']}] {step['observation']}")

        print(f'\nData sources: {sources}')

        if live_confirmed:
            print('\n✓ Open-Meteo live 7-day forecast confirmed.')
            print('Smoke test passed.')
        else:
            print('\n✗ Live weather not confirmed.')
            print('  Is the network reachable? Try:')
            print('  curl "https://api.open-meteo.com/v1/forecast?latitude=31.23&longitude=121.47&daily=wind_gusts_10m_max&timezone=auto&forecast_days=1"')
            sys.exit(1)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        # Clean up test DB
        if DB.exists():
            DB.unlink()


if __name__ == '__main__':
    main()
