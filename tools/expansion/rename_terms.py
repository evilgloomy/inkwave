"""One-shot rename of Splatoon-adjacent terms (see RENAMES.md). Idempotent."""
import re, subprocess, sys
files = subprocess.run(['git', 'ls-files', 'src', 'docs', 'styles', 'server/src', 'tools/botlab', 'electron'], capture_output=True, text=True).stdout.split()
EMOTE_FIX = [  # the lobby emote id 'booyah' -> 'cheer' (before the global id rename)
    ('src/ui/menus.js', "{ id: 'booyah', label: 'CHEER!', icon: 'booyah',", "{ id: 'cheer', label: 'CHEER!', icon: 'cheerorb',"),
    ('src/game/showcase.js', "  booyah: { dance: 'victory'", "  cheer: { dance: 'victory'"),
    ('src/net/mock.js', "const EMOTES = ['booyah',", "const EMOTES = ['cheer',"),
    ('docs/NET.md', "// 'booyah' | 'wave'", "// 'cheer' | 'wave'"),
]
SUBS = [
    (r'Splat Bomb Barrage', 'Bark Bomb Barrage'), (r'Splat Bombs', 'Bark Bombs'), (r'Splat Bomb', 'Bark Bomb'),
    (r'Bubble Blower', 'Foam Globes'), (r'Ink Jet', 'Hover Pack'), (r'Crab Rig', 'Shell Walker'),
    (r'BOOYAH', 'CHEER'), (r'Booyah', 'Cheer Orb'), (r'booyah', 'cheerorb'),
    (r'Splatoon-style', 'arena-style'), (r'Splatoon sticker kit', 'sticker kit'),
]
changed = 0
for path, a, b in EMOTE_FIX:
    s = open(path).read()
    if a in s: open(path, 'w').write(s.replace(a, b)); changed += 1
for f in files:
    if f.endswith(('.png', '.jpg', '.webp', '.glb', '.ogg', '.mp3', '.woff2', '.bin')): continue
    try: s = open(f, encoding='utf8').read()
    except Exception: continue
    t = s
    for a, b in SUBS: t = re.sub(a, b, t)
    if t != s: open(f, 'w', encoding='utf8').write(t); changed += 1; print('  ', f)
print('files changed', changed)
