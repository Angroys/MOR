# Rules for agents

## Every ported library is its own repository (must)

This holds for every library ported to Blood, without exception, from the first published version on:

1. The port gets its own public repository, `<name>-blood`, in lower case. If that name is taken by a fuller version, use
   `<name>-port-blood`.
2. The repository stands alone: Blood code, `port.py`, `suite.py`, `run.py`, `mor_ffi.py`, results, license and README. It must build
   and pass its tests from its own folder. [base58-blood](../../../base58-blood) is the model.
3. It has a clear title, honest questions and answers in the README, an about text, topics and the website link.
4. It is linked in this repository as a git submodule, `libraries/<name>-blood`, and has a row on its page in
   `libraries/topics/`. The website, `docs/`, lists it too.
5. Port code is never committed to this repository. A port is not done until steps 1 to 4 are done.

Run `scripts/guard.sh` before every commit. It blocks secrets and personal data. Do not bypass it.
