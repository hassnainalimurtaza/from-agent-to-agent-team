"""Repair a median bug with scripted model replies; no GPU, network or API key."""
from pathlib import Path
import argparse
import json
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'starter'))


def main():
    from pa4.agent import run_agent
    from pa4.llm import ScriptedLLM, reply
    from pa4.tasks import fresh_copy

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--show-messages', action='store_true')
    args = parser.parse_args()
    old = '    if n % 2 == 0:\n        return s[mid]'
    new = '    if n % 2 == 0:\n        return (s[mid - 1] + s[mid]) / 2'
    model = ScriptedLLM([
        reply(tool_calls=[('view_file', {'path': 'src/stats.py'})]),
        reply(tool_calls=[('edit_file', {'path': 'src/stats.py', 'old_str': old, 'new_str': new})]),
        reply(tool_calls=[('run_tests', {})]),
        reply('Fixed median for even-length lists.'),
    ])
    with tempfile.TemporaryDirectory(prefix='agent_team_demo_') as temp:
        task = fresh_copy(ROOT / 'starter/tests/fixtures', 'median', Path(temp) / 'median')
        result = run_agent(task, model)
    print('SCRIPTED DEMONSTRATION — model replies are predetermined, not generated.')
    print(json.dumps({k: result[k] for k in ('solved', 'stop', 'steps', 'tool_calls')}, indent=2))
    if args.show_messages:
        print(json.dumps(result['messages'], indent=2))
    return 0 if result['solved'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
