"""Check only the named public candidate tree. Never print matched secret values."""
import re
import sys
from pathlib import Path

FILES = {
    ".gitignore", "CHANGELOG.md", "LICENSE", "README.md", "SKILL.md", "agents/openai.yaml",
    "adapters/chatgpt.md", "adapters/claude.md", "adapters/codex.md", "adapters/gemini.md",
    "adapters/universal.md", "references/data.md", "references/routine.md", "references/sources.md",
    "references/teaching.md", "references/word.md", "templates/project.md", "scripts/ledger.py",
    "scripts/word.py", "tests/mixed_slides.mjs", "tests/test_revision.py", "tests/release_check.py",
    "reports/acceptance.md", "reports/release.md",
}
PATTERNS = {
    "credential": r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----)",
    "assigned credential": r"""(?im)^\s*(?:api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*["']?[^\s"']{6,}""",
    "private path": r"(?i)(?:[a-z]:[/\\]users[/\\][^/\s\\]+|/(?:Users|home)/[^/\s]+/)",
    "email": r"[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}",
}


def scan(root):
    issues = []
    found = set()
    entries = [entry for entry in root.iterdir() if entry.name != ".git"]
    while entries:
        entry = entries.pop()
        rel = entry.relative_to(root).as_posix()
        if entry.is_symlink() or ".git" in entry.relative_to(root).parts:
            issues.append((rel,"link or Git metadata"))
            continue
        if entry.is_dir():
            entries.extend(entry.iterdir())
            continue
        if not entry.is_file():
            continue
        found.add(rel)
        if rel not in FILES:
            issues.append((rel,"outside manifest"))
            continue
        body = entry.read_text(encoding="utf-8")
        issues.extend((rel, label) for label, regex in PATTERNS.items() if re.search(regex, body))
        if entry.suffix == ".md":
            for target in re.findall(r"\[[^]\n]+\]\(([^)\s]+)\)",body):
                if "://" not in target and not (entry.parent / target.split("#")[0]).exists():
                    issues.append((rel,f"missing link {target}"))
    issues.extend((rel,"missing file") for rel in sorted(FILES-found))
    return issues


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/"SKILL.md").write_text("practice\n" + "ghp_" + "Z"*25, encoding="utf-8")
        (p/"student.db").touch()
        trial = scan(p)
        assert ("SKILL.md","credential") in trial and ("student.db","outside manifest") in trial
    issues = scan(Path(sys.argv[1]).resolve())
    for path, reason in issues:
        print(f"{path}: {reason}")
    if issues:
        raise SystemExit(1)
    print(f"{len(FILES)} manifest files checked; no findings; synthetic controls detected.")
