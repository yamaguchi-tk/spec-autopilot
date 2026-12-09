# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: dispatch の行に model と effort が残ることを、落ちるテストにして先に commit する [R1, R2, R3]
  - メモ: 入口（`overnight.py dispatch` の CLI）から回し、state.json の最後の dispatch の行を読む。期待値は agents/<agent>.md の frontmatter から読む（値を書き写さない）。R2 は同じプロセスで overnight の main を呼び、`monkeypatch.setattr(overnight, "AGENTS", tmp_path)` で定義が無いとき・UTF-8 として読めないとき・frontmatter に effort の行が無いときを作り、dispatch が断らずに null で書くことを確かめる（先例: tests/test_small_fixes.py:61・67。impl_name が定義の無い agent で先に止まらないかを先に確かめる）。R3 は直す前と後で dispatch の行のキーの集まりを比べ、差が model と effort だけであることを確かめる（試作の行も）。commit のメッセージで fix・closes などの直後に Issue の番号を置かない
  - メモ: R3 の例外（定義のファイルが UTF-8 として読めないとき、handoff が traceback の代わりに「定義は None」で断る）も、handoff の入口から確かめるテストを 1 本足す
- [ ] T2: cmd_dispatch の dict に defined(name) の model と effort を足す [R1, R2, R3]
  - メモ: `model, effort = defined(name)` を dict の手前で 1 回読み、`"model": model, "effort": effort` を足すだけにする（関数の並べ替えや抽出はしない）。defined の `except OSError:` を `except (OSError, ValueError):` にする
