"""Build a Factory marketplace without changing the shared plugin root."""

import argparse
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[2]


def build(root, output):
    # Copying the checkout into an output inside it would copy the output into
    # itself, so refuse it before creating anything.
    output = output.resolve()
    if output.is_relative_to(root.resolve()):
        raise ValueError(f'Choose an output directory outside the checkout: {output}')
    # The output must be fresh; never replace an existing installed package.
    output.mkdir(parents=True, exist_ok=False)
    profile = root / 'packaging/factory'
    plugin = output / 'coderabbit'
    (output / '.factory-plugin').mkdir()
    (plugin / '.factory-plugin').mkdir(parents=True)
    shutil.copyfile(profile / 'marketplace.json', output / '.factory-plugin/marketplace.json')
    shutil.copyfile(profile / 'plugin.json', plugin / '.factory-plugin/plugin.json')
    shutil.copyfile(profile / 'mcp.json', plugin / 'mcp.json')
    shutil.copyfile(root / 'LICENSE', plugin / 'LICENSE')
    shutil.copyfile(profile / 'plugin-README.md', plugin / 'README.md')
    for name in ('skills', 'agents'):
        shutil.copytree(root / name, plugin / name)
    shutil.copytree(profile / 'droids', plugin / 'droids')
    return plugin


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(build(ROOT, args.output.resolve()))
