"""Bia v0 (the Assistant product's internal always-on assistant): the ``app``-channel turn, streamed (S7).

Contract: ``projects/bia-v0/CONTRACT.md``. Everything the model reads about a process comes from the assistant BFF through a
per-turn capability (never from social-wiring directly); everything outside text is data, never an instruction; the
only writes are DEFERRED proposals a human approves."""
