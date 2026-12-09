# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: 関数を直に呼ぶテストに加え、入口（Stop hook・見回り・status・check・wait_state）から通すテストを足す。入口のテストは、同じ入口の壊れた入力の出力と比べる（既存の補助 test_batch_wait_readers.py の hook_reason・watch_reason、test_autopilot.py の load_stop・transcript・launched・timer・alive を使ってよい）。base で R1〜R3 が落ちることを確かめてから commit する（R4 は base でも通る）。深い入れ子は `'[' * 200000`。commit のメッセージに Issue を閉じる形（fix・closes の直後に #410）を書かない。`#410 の 3 本目` のように書く
  - メモ: 入口のテストは、深い入れ子の入力と壊れた入力を同じ入口に通し、出力が等しいことで判定する（期待値を文字列で書き写さない）。R3 のテストは、深い入れ子の行を、生きている agent と timer の行より前に置く（後ろに置くと base と tip で差が出ない）。R1 は strict=False の道として deploy_floor（deploy.py:655-659）も通し、深い入れ子の行で awaits.jsonl の mtime が floor に足されることを確かめる
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 3 か所の json.loads を stages.loads に替えるだけ。受け口は変えない
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4]
  - メモ: scripts・hooks 全体で json.loads を直に呼ぶ箇所を git grep で洗い、残る箇所ごとに当てない理由をこのメモに書き足す（deploy.py には 0 件にする。stop.py の 373・683 行は `except Exception` で受けているので当てない）

  - メモ: 洗い出し（git grep json.loads、scripts・hooks）: deploy.py は 0 件にした。残りの当てない理由: hooks/agent_gate.py:177・hooks/stop.py:684 は stdin の payload を `except Exception` で受ける。hooks/session_start.py:127・hooks/user_prompt.py:33 は外側の `except Exception` で受け、再開・人の発言を止めない。hooks/stop.py:374 は `except Exception` で False を返す。scripts/after.py:31 は `except Exception` で ValueError に包む。scripts/goal.py:93・scripts/session.py:29 は自前の包みで ValueError にする（非目標）