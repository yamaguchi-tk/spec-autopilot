# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: autopilot.py は recorded_specs を使わなくなるので、test_import_layers.py の LOWER の session の組は recorded_specs を新しい関数名に入れ替え、autopilot.py の import から recorded_specs を外し、stop.py の recorded は session から直接読む（相談役の注意 1）
  - メモ: ERROR の 1 行に記録のパスと次の手を書く（注意 2）。元の型名は session.py の中の小さい関数で取り出し、断る関数と release の NOTE で使う（注意 3）。包み方は load_state と同じで、JSONDecodeError・UnicodeDecodeError は包まない（注意 4）
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4]
  - メモ: session_file の使い手 autopilot.py:131・goal.py:83・watch.py:55・stop.py:556 を確かめる（注意 5）
  - メモ: 確かめた結果。autopilot.py:131・goal.py:83・watch.py:55 は session_file から隣の別ファイル（.prompt.json・.goals.json・.host.json）の場所を引くだけで、セッションの記録 s1.json は読まない。stop.py:556 は f.exists() だけ。どれも recorded_specs を通らず、今回の直しは当てない（goals.json・prompt の RecursionError は別の記録で、#399 の範囲の外）
