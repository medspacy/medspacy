import pickle
import subprocess
import sys
import textwrap

import medspacy  # noqa: F401  (registers the extensions)
from spacy.tokens.underscore import Underscore


def test_extensions_pickle():
    # spaCy pickles every registered extension for nlp.pipe(n_process > 1) under spawn
    # and forkserver, so a lambda getter breaks every pipeline in the process.
    pickle.dumps(Underscore.get_state())


def test_pipe_n_process_with_spawn():
    # Runs in a fresh interpreter with spawn forced, so this also covers Linux CI.
    code = textwrap.dedent(
        """
        import multiprocessing as mp
        import medspacy
        if __name__ == "__main__":
            mp.set_start_method("spawn", force=True)
            nlp = medspacy.load()
            texts = ["Patient denies chest pain. History of diabetes."] * 8
            serial = [[(s.start, s.end) for s in d.sents] for d in nlp.pipe(texts)]
            parallel = [[(s.start, s.end) for s in d.sents] for d in nlp.pipe(texts, n_process=2, batch_size=2)]
            assert serial == parallel
            print("ok")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=300
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip().endswith("ok")
