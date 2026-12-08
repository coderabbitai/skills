"""Keep individual skills self-contained using shared canonical references."""

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('skills/coderabbit-review/references')
COPIES = {
    'coderabbit-autofix': ('fixes.md', 'pr-feedback.md', 'gitlab-mr-feedback.md',
                         'cli-workflows.md', 'auth-recovery.md',
                         'antigravity-sandbox.md'),
    'coderabbit-config': ('auth-recovery.md', 'antigravity-sandbox.md'),
}


def sync(root, check=False):
    stale = []
    for skill, names in COPIES.items():
        for name in names:
            content = (root / SOURCE / name).read_bytes()
            target = root / 'skills' / skill / 'references' / name
            if not target.is_file() or target.read_bytes() != content:
                stale.append(str(target.relative_to(root)))
                if not check:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(content)
    return stale


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail on missing or stale copies without writing')
    args = parser.parse_args()
    stale = sync(ROOT, args.check)
    if args.check and stale:
        parser.exit(1, 'Run python3 .github/scripts/sync_skill_references.py:\n' + '\n'.join(stale) + '\n')
    print('Shared skill references are current' if args.check else f'Synchronized {len(stale)} reference files')


if __name__ == '__main__':
    main()
