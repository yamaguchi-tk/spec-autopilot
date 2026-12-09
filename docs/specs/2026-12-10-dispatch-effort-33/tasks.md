# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: dispatch の行に model と effort が残ることを、落ちるテストにして先に commit する [R1, R2, R3]
  - メモ: 入口（`overnight.py dispatch` の CLI）から回し、state.json の最後の dispatch の行を読む。期待値は agents/<agent>.md の frontmatter から読む（値を書き写さない）。R2 は AGENTS を一時の空のディレクトリに向けて、dispatch が断らずに null で書くことを確かめる。commit のメッセージで fix・closes などの直後に Issue の番号を置かない
- [ ] T2: cmd_dispatch の dict に defined(name) の model と effort を足す [R1, R2, R3]
