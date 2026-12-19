# Gift FUSION

[![prova semanal](https://github.com/gazzire/fusion/actions/workflows/prova-semanal.yml/badge.svg)](https://github.com/gazzire/fusion/actions/workflows/prova-semanal.yml)

Gift FUSION links artificial intelligences in automatic divergent rounds: one builds, another attacks with executable proof, a third interpellates, and a deterministic judge decides. Work passes only with proof that anyone can rerun.

A seed planted by the owner states the idea, the invariants and the done criteria. Rounds run until two consecutive clean rounds with a clean hidden test set declare the work ready. Only the owner merges.

Gift FUSION is a gift: a free tool, MIT licensed, zero required dependencies, local first.

**Weekly proof:** every Monday GitHub runs the test suites of the main branch and the construction branch, proves the pinned Sentinela judge, reads the rounds state and publishes the dated result in [provas/ULTIMA.md](https://github.com/gazzire/fusion/blob/prova-semanal/provas/ULTIMA.md). If anything fails, the proof says FALHOU.
