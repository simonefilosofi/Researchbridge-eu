"""Pin one evidence snapshot per process; legacy files work before the first refresh."""
from pathlib import Path

RUNTIME = Path(__file__).resolve().parent.parent / 'runtime'


def evidence_directory(runtime=RUNTIME):
    runtime = Path(runtime)
    current = runtime / 'evidence_current'
    if current.is_symlink():
        resolved = current.resolve(strict=True)
        if resolved.parent != (runtime / 'evidence_snapshots').resolve() or not (resolved / 'manifest.json').is_file():
            raise ValueError('Invalid active evidence snapshot; inspect refresh state.')
        return resolved
    if current.exists():
        raise ValueError('Active evidence pointer must be a symlink.')
    return runtime


# Imports share this resolved directory even if publication occurs later.
ACTIVE = evidence_directory()
CATALOGUE = ACTIVE / 'researchbridge.db'
PILOT = ACTIVE / 'rag_pilot.db'
EMBEDDINGS = ACTIVE / 'rag_embeddings.db'
