# 自走中に外の原因で止めた spec を、承認し直しなしで自走に戻す

- ADR: docs/adr/2026-12-01-cna-2-outside-resume.md

## 目的
目的の spec「人に承認と判断を求めるのを、要る場面だけにする」（docs/specs/2026-12-01-cut-needless-approvals）の子。親の目的は、中身を変えていない spec の承認し直し（観測で 5 件以上、同じ spec を 6 回）と、文脈の無い問いを減らすことで、利用者は分析の観点に「無駄な承認」を挙げ、「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。自走中に spec の外の原因（差分の外のテストの赤など）で止めた spec を、spec を変えていなければ人の承認なしに戻せるようにする

## 要件
- R1: 自走中（building・wait）に main が `autopilot.py block <dir> --outside` で記録した spec は、spec.md・ADR の先頭・`## 自走の範囲` の節が最後の承認のときと同じなら（spec.md と ADR の先頭は、承認のときに記録する既存の hash〔plugins/spec-autopilot/scripts/building.py の sha。作り方の節は自走中に作り直してよいので除く〕で比べる）、`autopilot.py resume <dir>` で、人の発言も相談役も無しに自走に戻る。同じ承認の巡で 2 回目の `--outside` の block の後は、resume は断り、今のとおり承認し直しを求める。人か相談役が承認し直したら、回数は 0 に戻る。本番が良くないまま `--no-rollback` を付けて記録した block は、`--outside` でも resume は断り、今のとおり承認し直しを求める。

## 非目標
- 親 spec のほかの要件（R1・R2・R4・R5・R6・R7・R8・R9）。ほかの子が受け持つ
- 親 spec の非目標の全部（docs/specs/2026-12-01-cut-needless-approvals/spec.md の「## 非目標」）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1151-1172（cmd_block）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1191-1202（cmd_resume）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1453-1464（main）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1217-1243（status）
- 変える: plugins/spec-autopilot/scripts/building.py:31-57（begin）
- 変える: plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py:35-80（ARGVS、test_main_dispatches_each_subcommand_like_before）
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: 変えるのは「再開」の項（:137）と「人に戻るとき」の節（:153-171）だけ
- 別の実装: plugins/spec-autopilot/scripts/runlog.py:21-46
  - メモ: blocks は history の blocked と今の blocked から集め、active_min は history の approved_at のある行だけを足す。resume が移す行に approved_at を書かなければ、時間は二重に数えず、block は数えられる
- 別の実装: plugins/spec-autopilot/tests/test_import_layers.py:126
  - メモ: scripts の import の輪を 0 にする。outside.py は autopilot を import しない
- 別の実装: plugins/spec-autopilot/scripts/transcript.py:16
  - メモ: resume の出力の文を数える。blocked からの resume で文を変えるなら、異常の数え方が崩れないか確かめる
- 別の実装: plugins/spec-autopilot/hooks/user_prompt.py:4-6
  - メモ: resume が人の発言の門を通る前提の説明。blocked からの resume は人の発言を求めないので、説明を合わせる
- 新規: plugins/spec-autopilot/scripts/outside.py
- 呼び出し元: なし
- 同じ入力: phase、blocked、spec_sha256、scope_sha256
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_anomalies.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_small_fixes_2.py -q -n auto

## 変えない挙動
- block の後の承認し直しは、人の発言か相談役 2 段が要る: plugins/spec-autopilot/tests/test_autopilot.py::test_resume_from_blocked_requires_reapproval
- wait の後の resume は人の発言が要る: plugins/spec-autopilot/tests/test_autopilot.py::test_wait_releases_stop_hook_and_resume_needs_user

## 前提
- 目的に届く: 親 spec（2026-12-01-cut-needless-approvals）の R3 を満たし、親の目的のうち外の原因の block による承認し直しを無くすところに届く。親のほかの要件はほかの子が受け持つ
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進め、人は朝の報告で block と相談役の否を読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64
- 普通のやり方: この repo で止めて戻す対は cmd_wait と cmd_resume（plugins/spec-autopilot/scripts/autopilot.py:1175-1202）で、止めた時刻を state.json に残し、戻すときに止めていた時間を paused_sec に足し、記録を history に移す。承認し直しで中身が同じかを見るのは human_errors（plugins/spec-autopilot/scripts/autopilot.py:1054-1067）の、承認のときに記録した節の hash と今の hash の比較。この子はこの 2 つの形に合わせる
- 過去: block の後の承認し直しを相談役 2 段で通す道は PR 85（「block の後は、相談役の承認し直しを先に試す導線にする」。`gh pr view 85` で確かめた）で入ったが、spec を直す所の無い外の原因の block は戻せない
- 前提: approve の門は、blocked の spec では block の時刻より後の人の発言か相談役の記録を求める
  - path: plugins/spec-autopilot/scripts/autopilot.py:1040-1044
  - path: plugins/spec-autopilot/scripts/autopilot.py:1090-1091
- 前提: resume は wait の後だけを受け、人の発言を求める
  - path: plugins/spec-autopilot/scripts/autopilot.py:1191-1196
- 前提: 本番が良くないときの block（`--no-rollback`）は、仕組みが原因の block に当たらない（本番の扱いは人が決める）ので、親の R3 の文面より狭く resume を断っても親の目的から外れない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1161-1166
- 前提: cmd_block は wait から block しても wait の記録を消さず、wait の resume は wait.at より後の人の発言を求める
  - path: plugins/spec-autopilot/scripts/autopilot.py:1164-1165
  - path: plugins/spec-autopilot/scripts/autopilot.py:1194-1196
- 前提: begin は承認のたびに blocked を消し、前の巡の記録を history へ移して、巡ごとのキーを消す
  - path: plugins/spec-autopilot/scripts/building.py:31-57
- 前提: take_over は自走を引き受けるセッションの id を求める。人の発言の無い approve --by-advisor は CLAUDE_CODE_SESSION_ID を使う
  - path: plugins/spec-autopilot/scripts/autopilot.py:275-283
  - path: plugins/spec-autopilot/scripts/autopilot.py:1088
- 前提: 節の hash（scope_sha256）を書くのは cmd_approve と light.py の approve だけで、目的の spec の承認は別の欄に書く。記録の無い spec（この版より前に承認したもの）は戻せない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1095
  - path: plugins/spec-autopilot/scripts/light.py:83
  - path: plugins/spec-autopilot/scripts/goal.py:35

## 作り方
1. block に `--outside` を足す。blocked の記録に印を残し、回数を state.json の別のキー（blocked は block のたびに上書きされるので）に数える。begin が承認のたびに消すキーにこの回数を足し、承認（人・相談役・lineup・light）で 0 に戻す
2. resume は、wait の後は今のとおり人の発言を求める。`--outside` の blocked は、`--no-rollback` が無く、begin が記録した spec_sha256 と今の building.sha、scope_sha256 と今の節の hash が同じで、回数が 1 のときだけ人の発言なしに自走に戻す。cmd_block は wait から block しても `s["wait"]` を消さない（autopilot.py:1164-1165）ので、wait が残っていれば phase を wait に戻し、building には戻さない。こうして wait の resume が求める人の発言（autopilot.py:1194-1196）を機械で保ち、paused_sec は足さない（後の wait の resume が wait.at から足すので二重になる）。wait が無ければ building に戻し、block から resume までを paused_sec に足す。どちらも cmd_wait と cmd_resume の対に合わせ、blocked の記録は approved_at を付けずに history に移す。セッションは CLAUDE_CODE_SESSION_ID を take_over に渡す
3. autopilot.py は 1,500 行の目安に近いので、判定と案内の文の組み立ては新しい outside.py に置く。`--outside` の blocked では、cmd_block の出力の文（autopilot.py:1170）と status の blocked の案内（autopilot.py:1241-1243。今は承認し直しに固定）が、外の原因が消えたのを確かめてから `autopilot.py resume` で戻すことを示す（resume が断る形〔2 回目・`--no-rollback`・hash が違う〕なら今の承認し直しの案内のまま）。outside.py は building と stages だけを import し、節の hash は autopilot.py の scope_sha で求めて引数で渡す（scope_sha を動かすと light.py の参照も変わるので動かさない）。test_autopilot_r3_equivalence.py は、lint の `--goal` と同じく、block の `outside` を前の main との比較から外す
4. commands/autopilot.md の「人に戻るとき」に、原因が spec の外（差分の外のテストの赤など、spec を直す所が無い）なら `--outside` を付けて block すること、外の原因が消えたのをコマンドで確かめてから `CLI resume` で戻すこと、resume が断ったら今の承認し直しの手順に進むことを書く。「再開」の項の blocked の文にも、`--outside` の blocked は resume を先に試すと足す。docstring・user_prompt.py の説明も合わせ、resume の出力の文は transcript.py の RESUME_OUT に当たる形のまま保つ

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_block に --outside を足して印と回数を残し、block と status の案内を resume に向け、begin で回数を消し、resume が印つきで --no-rollback の無い blocked を、承認時の hash と節の hash が同じで回数が 1 のときだけ戻す。手順書に使いどころを書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で building の spec を `block --outside` にして `resume`、もう一度 `block --outside` にして `resume` を回す。spec.md を変えた後の `resume`、`--no-rollback` を付けた `block --outside` の後の `resume`、人の承認し直しの後の `block --outside` と `resume`、wait から `block --outside` した後の `resume` と次の `resume` も回す。`block --outside` の出力と `status` の案内も読む | 1 回目の resume は人の発言なしに building に戻る。2 回目の resume と、spec.md を変えた後の resume と、`--no-rollback` の後の resume は断られる。承認し直しの後の resume は通る。wait から `block --outside` した後の resume は wait に戻り、次の resume は人の発言なしでは断られる。`--outside` の blocked で、block の出力と status は resume を示す |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-cut-needless-approvals
- 親の要件: R3
- 想定する脅威: main が spec の中の欠陥を外の原因と偽って `--outside` で block し、人の承認を飛ばす（resume は spec の hash と節が承認のときと同じで、承認の巡に 1 回だけに限る）。本番が良くないまま `--no-rollback` で block した spec を、人の確認なしに自走へ戻す（resume は断る）。wait で人の返事を待つ spec を `block --outside` と resume で経由して、人の返事なしに building へ進める（resume は wait に戻し、wait の resume の人の発言の門を通らせる）
- マージ後の予算: 30 分

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
