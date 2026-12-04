# 実装の済んだ spec を、承認し直しの後に新しい commit なしで評価役に確かめ直させて閉じる

- ADR: docs/adr/2026-12-05-reapproval-recheck.md

## 目的
別の repo で、実装もマージ・デプロイも済んだ spec が、記録の形のずれで blocked になり、spec を直して承認し直しても閉じられない。承認し直しは前の巡の dispatch と handoff を history に移し、ほかの spec のマージで HEAD が進んでいると持ち越さない（approve の出力は「dispatch を引き継がなかった: 最後の handoff の後に、spec の置き場の外のファイルが変わったか、git で比べられない」）。すると、`autopilot.py check` は「最後のレビューが記録されていない」と求め、評価役の起動は hook が「最後の dispatch を、今の HEAD で overnight.py handoff が閉じていない」と止め、`overnight.py handoff` は「dispatch の記録が無い」と返す。dispatch を打てば handoff は commit が増えたことを求めるが、実装の済んだ spec に足す commit は無い。中身の無い commit を作るのは記録のごまかしなので、利用者はそうしない。

できあがると、実装の済んだ spec は、承認し直しの後に評価役から始め、新しい commit なしで review の記録・check・done まで届く。実装役のごまかし（commit したと言って commit していない）と、main が実装役を通さずに書いたコードを止める今の守りはそのまま残る。

## 要件
- R1: 前の phase が blocked の承認し直しで、前の巡の最後の dispatch を handoff が閉じていて、dispatch を持ち越さず、tasks.md のタスクが 1 つ以上あり全部 [x] のとき、approve は `確かめ直しの巡: ` で始まる 1 行（dispatch を打たずに評価役を起動する案内）を出し、承認の時点の HEAD を確かめ直しの巡の起点として残す。どれか 1 つでも欠けるときは、その行を出さず起点を残さない。
- R2: R1 で起点を残した spec で、この巡に dispatch が無く、承認の時点の HEAD と今の HEAD の間で spec の置き場の外が同じで、commit していないコードが無いとき、評価役の起動（hooks/agent_gate.py）と `autopilot.py review` は通り、review は今の HEAD を sha に記録する。続けて、新しい commit を作らずに、自走中の `overnight.py merged`（今の HEAD を含む PR）・`autopilot.py check`・`autopilot.py done` まで通る。
- R3: R1 で起点を残した spec でも、承認の後に spec の置き場の外のファイルを変えた commit があるときと、この巡に dispatch を打った後は、評価役の起動と `autopilot.py review` は今までどおり handoff を求めて止まる。承認の後に外が変わったときの文は、確かめ直しの巡が閉じたことと、dispatch から進むことを言う。実装役の起動の判定は変えない。

## 非目標
- blocked の間（承認し直しの前）に main が spec の置き場の外に書いた commit を見分けること（評価役が今の HEAD の全体を確かめる。観測した失敗が無い）
- 最初の承認（前の phase が discovery・queued）と、done の後の承認し直し（確かめ直しの巡を開かない）
- dispatch・handoff の持ち越し（docs/adr/2026-11-28-reapproval-carry-dispatch.md）の条件を変えること
- 評価役の証拠の頭の `- commit:` の検査を変えること（評価役を今の HEAD で回し直せば、今の検査で通る）
- 版数を上げること（マージの後に別の PR で上げる）
- done の後の `overnight.py merged`（範囲が「PR まで」の spec が done の後にマージを記録する道）。評価役の tip の handoff が記録した files で PR を見分けるので、確かめ直しの巡では今までどおり「見分けられない」で断る（別の repo の 4 本は自走中にマージを記録済み）
- 確かめ直しの巡の中で、dispatch を打たずに再び block した spec の承認し直し（前の巡に handoff が無いので起点を残さない。観測した失敗が無い）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/building.py:31-57（begin）
  - メモ: 前の巡の記録を移す前に条件を見て、`recheck` を残し、`確かめ直しの巡: ` の行を出す
- 変える: plugins/spec-autopilot/scripts/review_rules.py:175-185（review_gate）
  - メモ: この巡に dispatch が無く、`recheck` の HEAD と spec の置き場の外が同じなら、handoff なしで受ける。比べるのは stages.same_outside_as（review_rules は stages と deploy だけを import する層のまま）
- 変える: plugins/spec-autopilot/scripts/deploy.py:21-22（ROUND_KEYS）
  - メモ: `recheck` を巡の記録に足す（次の承認し直しで history に移し、数え直す）
- 変える: plugins/spec-autopilot/references/stages/c-build.md（全体）
  - メモ: `CLI review` が記録を拒む条件の文に、確かめ直しの巡を足す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1105
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:179
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:83
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1371
- 呼び出し元: plugins/spec-autopilot/hooks/agent_gate.py:126
- 別の実装: plugins/spec-autopilot/scripts/carry.py:56-71
  - メモ: dispatch_plan（持ち越し）。変えない
- 別の実装: plugins/spec-autopilot/scripts/overnight.py:638-649
  - メモ: pr_file_verdict（done の後の merged が handoff の files を読む）。変えない
- 手本: plugins/spec-autopilot/tests/test_carry.py:192-201
  - メモ: 外のファイルを変えてから承認し直し、dispatch を持ち越さない準備
- 同じ入力: なし
  - メモ: 新しく作る state.json の鍵 recheck だけを読む
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_after_done.py -q -n auto

## 変えない挙動
- 外のファイルが変わった承認し直しは dispatch を持ち越さず、dispatch の無い handoff を拒む: plugins/spec-autopilot/tests/test_carry.py::test_reapproval_does_not_carry_the_dispatch_when_a_file_outside_the_spec_changed_and_handoff_is_refused_without_a_dispatch
- 文だけを直した承認し直しは dispatch を持ち越し、handoff から review まで進む: plugins/spec-autopilot/tests/test_carry.py::test_reapproval_after_a_words_only_fix_carries_the_closed_dispatch_and_handoff_and_review_passes_without_a_new_dispatch
- dispatch の無い spec の評価役の起動は止まり、dispatch は開ける: plugins/spec-autopilot/tests/test_agent_gate.py::test_reviewer_launch_in_a_spec_without_dispatch_is_denied_and_dispatch_still_opens
- dispatch を打たない実装役の起動は止まる: plugins/spec-autopilot/tests/test_agent_gate.py::test_gate_denies_an_implementer_when_no_dispatch_was_made

## 前提
- 目的に届く: 別の repo の blocked の spec のうち、前の巡に handoff で閉じた dispatch があり、tasks.md が全部 [x] のものは、承認し直し → 評価役 → review → check → done に届く。前の巡に handoff の無い spec と、[ ] のタスクが残る spec は届かない（dispatch から進む）
- 運用: /autopilot の main が、approve の出力の `確かめ直しの巡: ` の行を読み、dispatch を打たずに評価役を起動する
  - path: plugins/spec-autopilot/scripts/building.py:55-56（持ち越しの案内も approve の出力の 1 行で main に伝えている）
- 普通のやり方: なし（この plugin に固有の記録の仕組み）
- 過去: 2026-11-27 にマージ、2026-11-28 に dispatch・handoff の持ち越しを足した。どちらも、判定は spec の置き場の外が同じかを git の pathspec で決め、決められないときは持ち越さない（docs/adr/2026-11-27-reapproval-carry-merge.md、docs/adr/2026-11-28-reapproval-carry-dispatch.md）
- 前提: 承認し直しは、前の巡の dispatches と handoffs を history に移して state から外す（持ち越すときを除く）
  - path: plugins/spec-autopilot/scripts/building.py:38-47
- 前提: review の記録と評価役の起動は、最後の dispatch を今の HEAD で閉じた handoff を求める
  - path: plugins/spec-autopilot/scripts/review_rules.py:152-182
- 前提: 外のファイルが変わった後に承認し直すと、review は rc 1 で止まり、check は最後のレビューが無いと止める
  - コマンド: `test_carry.py の blocked_after_handoff・fix_the_words・spoil_code・reapprove の後に autopilot.py review --high none と check` → review rc 1「最後の dispatch を、今の HEAD（…）で overnight.py handoff が閉じていない」、check rc 1「最後のレビューが記録されていない」
- 前提: done の後の merged は、評価役の tip と同じ tip の handoffs の行の files で PR を見分け、無ければ断る。自走中の merged はこれを読まない
  - path: plugins/spec-autopilot/scripts/overnight.py:638-649、plugins/spec-autopilot/scripts/overnight.py:674-690
- 前提: review_rules は scripts のうち stages と deploy だけを import する
  - path: plugins/spec-autopilot/tests/test_import_layers.py:369-371
- 前提: 別の repo の blocked の 4 本は、この巡に dispatch・handoff が無く、前の巡の history に handoff があり、マージは今の HEAD で記録済み
  - 未確認: 別の repo の state.json を手元で読んだ（git に載らない記録で、repo の中の path では示せない）

## 作り方
`building.begin` で、前の巡の記録を移す前に、前の phase が blocked・最後の dispatch を handoff が閉じている・dispatch を持ち越さない・tasks.md のタスクが 1 つ以上で全部 [x] の 4 つを見て、満たせば `recheck: {"tip": <今の HEAD>, "at": <時刻>}` を残し、`確かめ直しの巡: ` の行を出す。`recheck` は `deploy.ROUND_KEYS` に足し、次の承認し直しで history に移す。`review_rules.review_gate` は、handoff が閉じていなくても、この巡に dispatch が無く、`stages.same_outside_as(root, recheck.tip, 今の HEAD)` が真なら受ける（git の timeout は受けない側に倒す）（commit していないコードの検査はそのまま）。`recheck` があり dispatch が無いのに外が変わったときは、確かめ直しの巡が閉じたと言う文にする。agent_gate は review_gate を正本にしているので変えない（docs/adr/2026-12-05-reapproval-recheck.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | begin が前の巡の記録を移す前に 4 つの条件を見て、recheck を残し 1 行を出す | 全部 |
| R2 | review_gate が、dispatch の無い巡で recheck の tip と外が同じなら受ける。agent_gate は review_gate を読むので同じく通る | 全部 |
| R3 | 外が変わると same_outside が偽、dispatch を打つと dispatches が空でなくなり、今までの handoff の要求に戻る | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で、handoff まで進めて block し、外のファイルを変えてから承認し直す。条件を 1 つずつ欠いた形も回す | base で行も recheck も無く、tip で 4 つを満たす形だけ行と recheck が出る |
| R2 | 代役 | R1 の spec で、agent_gate に評価役の起動を渡し、review・merged・check・done を新しい commit なしで回す（merged が読む gh は PATH の偽物が答える） | base で review が rc 1、tip で全部 rc 0 |
| R3 | 手元で実物 | R1 の spec で、外のファイルを変える commit をしてから、または dispatch を打ってから、評価役の起動と review を回す | tip で deny と rc 1、文が確かめ直しの巡が閉じたことを言う |

- 代役の理由: R2（merged が読む PR は一時の repo に無いので、gh を既存のテストと同じく PATH の偽物で答えさせる。gh 以外は本物の CLI と hook と git）
- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故（main が実装役を通さずに書いたコードを、確かめ直しの巡で評価役に渡す）だけ。state.json を書き換える形は想定しない

## モデル

## 自走の範囲
- 範囲: PR まで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
