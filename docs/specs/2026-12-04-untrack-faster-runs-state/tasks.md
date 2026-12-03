# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: init の NOTE のコマンド（`git ls-files -z -- ':(glob)docs/specs/*/state.json' ':(glob)docs/specs/*/awaits.jsonl' ':(glob)docs/specs/*/handoff.md' | xargs -0 git rm --cached -q --`）で、faster-runs の state.json と cna-6 の awaits.jsonl を index から外して commit する。作業ツリーのファイルは消さない。テストは足さない（コードを変えないため。回帰テストを回す） [R1, R2, R3]
