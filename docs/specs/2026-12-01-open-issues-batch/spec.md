# 開いている Issue 11 件（判定・案内の食い違い）をまとめて直す

- ADR: docs/adr/2026-12-01-open-issues-batch.md

## 目的
人の発言:「目的の spec でまとめて」。対象は、CLAUDE.md の 3 段目（hook・判定を変える、複数の部品にまたがる）に当たる開いた Issue（#199・#187・#165・#154・#84・#70・#62・#44・#42・#36・#24）。

どの Issue も、spec-autopilot の部品が、人か agent に、実際と違う案内（待つデプロイが無いのにデプロイを待たせる、行を消させる、起点の違う commit を名指しする）、違う件数（コメントの中の行を数える、数える時点で変わる件数）、要らない止まり（壊れた patch の印での block、CI の未報告を失敗とする）を返すものである。1 件ずつ spec にすると人の承認が 11 回要るので、1 回の承認で夜の間に全部を直す。

できあがったら、夜の自走がこの 11 の形で人を待たせたり誤った案内に従ったりしなくなり、承認の前に人が見る lint の NOTE が承認の後に初めて出ることもなくなる。#41 は PR 87 で直っているので、この spec では扱わない。

## 要件
- R1: qa.md の表の後の複数行のコメント（`<!--` から `-->` まで）の中に結果の行があるとき、deploy.stage_failures はコメントの中の行を読まず、コメントの外の行だけでデプロイ後の要件の失敗を決める。
- R2: `- デプロイの起動: なし（マージした commit で QA）` の spec で、段がデプロイ後の要件の証拠が足りないとき、check の ERROR の文は、マージの記録が無いなら「マージの記録が無い」、証拠がマージの記録より前なら「マージの前のもの」と言い、デプロイを待つよう案内しない。起動がそれ以外の spec の文は今のまま。
- R3: `overnight.py await <dir> --kind ci --pr <n>` で、CI がまだ何も報告していないとき（PR を作った直後）、await は CI の失敗にせず、run がまだ無いものとして上限の時間まで待ち続ける。上限を過ぎたら今までどおり timeout（exit 2）で返す。exit 0・1・2・3 の意味は変えない。
- R4: awaits.jsonl に読めない行があって Stop hook が止めるとき、止める文は、spec のディレクトリ名と、ファイル名と行番号（絶対パスを含めない）と、「行を消さずに `autopilot.py block` で人に戻す」を出し、「直して続ける」とは言わない。本番が良くないと `autopilot.py block` が断る形（マージの後）では、先に戻すか `--no-rollback` に戻せない理由を書く案内も含める。見回り役（watch.py）が読む判定も同じ文になる。awaits.jsonl 以外の読めないものの文は今のまま。
- R5: `CLI lint <dir> --queue` を打ったとき、lint は `approve --queue` と同じく、このセッションで前に並ぶ spec の予算とマージ後の予算を足して夜通しの前提（keep-awake・バッテリー・macOS の更新・見回り役の NOTE と、SSO の NOTE・ERROR）を見る。`--queue` の無い lint は今のまま。commands/autopilot.md の B は、まとめて承認する spec の lint に `--queue` を付けるよう書く。
- R6: 影響範囲と前提の照合の ERROR の文は、照合の起点の commit を「照合の起点の commit」と言い、依る spec の着手で起点が依る spec の先端に置き換わったときは、そう分かる語（依る spec の先端）を含める。起点が init の時点の commit のときの文も「init の時点」を含める。文言を突き合わせるテストと、同じ語を使う文書（README・commands/autopilot.md・references/existing-repo.md・templates/spec.md）もそろえる。
- R7: `approve --by-advisor`（block の後の相談役の承認し直し）は、「## 要件と作り方」の満たすかの列が、最後の承認のときより `全部` から `一部（…）` に動いた要件があるか、最後の承認のときの列が分からない（この版より前の承認）とき、ERROR にして人の返事を求め、動いた要件の番号を出す。
- R8: `autopilot.py rework` の出力と、承認の後に spec.md が変わったときの check の ERROR の文は、直してよい節を「「## 作り方」の節」と書き、「「## 要件と作り方」の節は直さない」を含める。
- R9: `autopilot.py rework` の ADR に、足りない退けた行と、要件の文で退けた行の両方があるとき、rework は今までどおり exit 1 で記録せず、足りない行に続けて、要件の文で退けた行ごとの `overnight.py park ... --req R<n>` のコマンドを出す。
- R10: 「承認後に人へ問い」の件数で、人の発言の時点で裏の agent が走っていたかの判定は、数える時点（Stop hook か done か）に依らず同じ transcript なら同じになる。Stop hook の時点で数えた発言でも、その発言の時点で走っていたと後から分かった（発言より後に agent が書いた）ものは、done の報告の件数に入れない。終わったと記録された agent の後の発言は数える。前の版の記録しか無い spec は、今までどおり記録と数え直しの大きいほうを出す。
- R11: commands/autopilot.md の C の 6 は、done の後の返事を、main が直前に出した文の種類で分ける。人が頼んだ直しの中で main が推奨つきの問いを 1 つ出したとき（直し方の選択、承認し直しの提示）は、「推奨で」「OK」をその問いへの答えとして推奨で進む。報告（問いの無い文）への「推奨で」「OK」は、今までどおり相づちとして作業しない。main は報告に頼まれていない作業の問いを付けない。
- R12: 評価役の定義 3 本（agents/autopilot-reviewer.md・autopilot-reviewer-fable.md・autopilot-reviewer-xhigh.md）の変異の手順は、`git apply --check <patch>` が通った後にだけ印 `.autopilot-qa/mut-R<n>-<k>.applied` を書き、通らなければ印を書かずに「patch が当たらない」として扱う。commands/autopilot.md の C の 3 は、`git apply -R --check` が通らない印のうち、patch の `+++ b/` の行が名指しするファイルがどれも `git diff --quiet HEAD --` を通るものを「当たっていない」として印を消し、その巡の結果を使わずに評価役を回し直す。差分のあるファイルを名指しする印と、名指しするファイルを読めない印は、今までどおり block する。

## 非目標
- #41（PR 87 で直っている。閉じるかは人が決める）
- #154 の 1 と 3（PR 203 で直っている）
- 読み手ごとに散った規則（qa.md のコメントの外し方、起点の言い方）を 1 つのモジュールに寄せること
- 終わりの知らせも meta.json の finished も残さずに消えた agent を見分けること（R10 では、発言より後の行が無く finished も無い agent は、行の時刻で決める）
- done の後の、人が頼んでいない作業の提案を「推奨で」で始めること
- 変異の patch そのものを直して当て直すこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/deploy.py:493-507（stage_failures）
- 変える: plugins/spec-autopilot/scripts/deploy.py:333-344（stage_errors）
- 変える: plugins/spec-autopilot/scripts/stages.py:435-476（_deployed_error、check）
- 変える: plugins/spec-autopilot/scripts/deploy.py:570-593（UnreadableAwaits、_awaits）
  - メモ: 例外の文に絶対パスが入っているだけなので、ファイル名と行番号を取り出せるようにする（R4）
- 変える: plugins/spec-autopilot/scripts/overnight.py:105-141（gh_json、poll）
- 変える: plugins/spec-autopilot/hooks/stop.py:60-72（judge）
- 変える: plugins/spec-autopilot/hooks/stop.py:427-452（anomaly_notice）
  - メモ: 数えた発言の時刻を state.json に控える（R10）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:969-1000（cmd_lint、queue_lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:285-325（_input_row、_changed_names、_path_row）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:723-736（check）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1059-1067（human_errors）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1070-1102（cmd_approve）
  - メモ: 承認のときの満たすかの列を残す（R7）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1437-1490（main）
  - メモ: lint の引数に `--queue`（R5）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1386-1410（cmd_rework）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1424-1434（done_anomalies）
  - メモ: autopilot.py は 1493 行。1500 行を超えないよう、変える関数を下の層に移すのは挙動を変えない別の commit にする
- 変える: plugins/spec-autopilot/scripts/premises.py:63-75（_path_errors）
- 変える: plugins/spec-autopilot/scripts/rootcause.py:72-85（refuse_if_unfit）
- 変える: plugins/spec-autopilot/scripts/transcript.py:193-228（_alive、_human）
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py（全体）
  - メモ: R7 の満たすかの列の控えと比べ方を置く先の候補
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: B の 3・4（R5）、C の 3 の変異の印（R12）、C の 6 と done の後の節（R11）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer.md（全体）
  - メモ: 本文の変異の手順だけ（frontmatter と出力の節は変えない）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-fable.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-xhigh.md（全体）
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 29 行目の lint の説明の「init の時点の commit」（R6）
- 変える: plugins/spec-autopilot/references/existing-repo.md（全体）
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
- 変える: plugins/spec-autopilot/tests/autopilot_before.py（全体）
  - メモ: 同値のテストが持つ前の実装の写し。R6 の文言をそろえる
- 変える: plugins/spec-autopilot/tests/premises_before.py（全体）
- 変える: plugins/spec-autopilot/tests/test_lower_modules_equivalence.py（全体）
  - メモ: 343・366・369・370 行が stages.check の今の文を固定している。起動が「なし」の入力の期待だけを直す（R2）
- 変える: plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py（全体）
- 変える: plugins/spec-autopilot/tests/autopilot_r3_before.py（全体）
  - メモ: human_errors を前の写しと突き合わせる。R7 で戻り値が変わる入力の扱いをそろえる
- 変える: plugins/spec-autopilot/tests/test_anomalies.py（全体）
  - メモ: 415 行の mtime の窓で決めるテストを、行の時刻で決める形に書き直す（R10）
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:479
  - メモ: stage_failures を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:164
  - メモ: stop.judge を書き込まずに呼ぶ（R4 の文が見回り役の報告にも出る）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1083
  - メモ: approve --by-advisor が human_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1137
  - メモ: done が done_anomalies を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1405
  - メモ: cmd_rework が rootcause.refuse_if_unfit を呼ぶ
- 手本: plugins/spec-autopilot/scripts/after.py:15（COMMENT_BLOCK で外してから読む。R1）
- 別の実装: plugins/spec-autopilot/hooks/stop.py:336-346
  - メモ: _running。meta.json の finished を読む手本（R10）
- 手本: plugins/spec-autopilot/scripts/deploy.py:250-255（qa_origins。起動が「なし」の見分け方。R2）
- 手本: plugins/spec-autopilot/scripts/autopilot.py:1063-1066（scope_sha256 の控えと比べ方。R7）
- 同じ入力: COMMENT_BLOCK、no_deploy、UnreadableAwaits、scope_sha256、anomalies、applied
  - メモ: qa.md・awaits.jsonl・state.json の欄と、評価役の印のファイル
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_rootcause.py plugins/spec-autopilot/tests/test_anomalies.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py plugins/spec-autopilot/tests/test_lower_modules_equivalence.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: 子ごとに、変えるファイルを読むテストに絞る。全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 読めない待ちの記録では止める側に倒れ、block --no-rollback で人に戻せる: plugins/spec-autopilot/tests/test_overnight.py:1276
- CI の失敗は exit 1 で返す: plugins/spec-autopilot/tests/test_overnight.py
- デプロイの起動が自動・コマンドの spec の check の文: plugins/spec-autopilot/tests/test_lower_modules_equivalence.py
  - メモ: 起動が「なし」でない入力の期待は変えない
- 範囲の節を変えた承認し直しは人に戻す: plugins/spec-autopilot/tests/test_advisor_approval.py
- 要件の文で退けた行だけの ADR で park のコマンドを出す: plugins/spec-autopilot/tests/test_rootcause.py
- 承認後に人へ問いの、本文の問いの後と待ちの間の数え方: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_counts_the_answer_to_a_question_asked_while_the_agent_runs
- 待ちの間の人の返事を数えない: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_does_not_count_the_human_reply_while_waiting
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 11 件の Issue が挙げた形は全部消える。R10 は、知らせも finished も残さずに消えた agent の間の発言を見分けない（非目標）ので、その形の数え違いは残る。#41 は直っていることを確かめただけで閉じない
- 運用: 夜の自走と人の承認の流れは変わらない。人は朝の報告で子ごとの承認者と goal の結果を読む
  - 人の発言: 「目的の spec でまとめて」
- 普通のやり方: なし（spec-autopilot に固有の判定と案内の直しで、外に同じ種類のものが無い）
- 過去: 12 件の Issue を `gh pr list --search` と spec の git grep で確かめ、同じ Issue を直す PR・spec は無かった。#154 は PR 203 が 1 と 3 だけを直した。#24 に当たった spec の行（2026-11-25-fix-order-park の `- 過去:`）は ADR のファイル名の日付で、別の作業と決めた。#41 は PR 87（commit 302acf3）が直していた
  - メモ: `gh pr list --state all --search 154 --limit 100` が PR 203（#154 の 1 と 3）を返した
- 前提: deploy.stage_failures は qa.md をコメントを外さずに行に割る
  - path: plugins/spec-autopilot/scripts/deploy.py:500
- 前提: デプロイの起動が「なし」の spec の QA の起点は最後のマージの記録で、stages._deployed_error の文はデプロイを前提にしている
  - path: plugins/spec-autopilot/scripts/deploy.py:250-255（qa_origins）、plugins/spec-autopilot/scripts/stages.py:439（デプロイを確かめた記録が無い）、plugins/spec-autopilot/scripts/stages.py:443（デプロイの前のもの）
- 前提: await の ci は gh pr checks の出力を JSON で読めないと RuntimeError を上げ、それを error として返し、run が 0 本なら待ち続ける
  - path: plugins/spec-autopilot/scripts/overnight.py:105-110（gh_json）、plugins/spec-autopilot/scripts/overnight.py:183-198（all_passed・await_round）
- 前提: Stop hook の judge は、読めないものをすべて「直して続ける」の 1 文で返す。UnreadableAwaits は属性を持たず、文の中に awaits.jsonl の絶対パスと行番号が入っているだけ
  - path: plugins/spec-autopilot/hooks/stop.py:72、plugins/spec-autopilot/scripts/deploy.py:570-593
- 前提: 本番が良くないとき、`autopilot.py block` は `--no-rollback` の理由が無いと断る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1162-1163
- 前提: `gh pr checks <n> --json name,bucket,link` は、PR の checks がまだ 1 本も報告されていないと、stderr に `no checks reported on the '<branch>' branch` を出して exit 1 で終わる
  - URL: https://github.com/yamaguchi-tk/spec-autopilot/issues/42
  - メモ: 夜の自走の中で実際に観測した出力。読み取りだけで再現できる checks の無い PR は手元に無い
- 前提: `CLI lint` は `--goal` を受けるが、前に並ぶ spec の分（ahead）を渡さない
  - path: plugins/spec-autopilot/scripts/autopilot.py:971、plugins/spec-autopilot/scripts/autopilot.py:991-1000（queue_lint が ahead を足す）
- 前提: 照合の ERROR の文は「init の時点の commit」と言い、同値のテストの写しも同じ文を持つ
  - path: plugins/spec-autopilot/scripts/autopilot.py:298、plugins/spec-autopilot/scripts/premises.py:73、plugins/spec-autopilot/tests/autopilot_before.py:36
- 前提: 相談役の承認し直しの門は、自走の範囲の節のハッシュだけを見て、「## 要件と作り方」の満たすかの列を見ない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1059-1067
- 前提: rework の出力と check の文は「作り方の節」とだけ書く
  - path: plugins/spec-autopilot/scripts/autopilot.py:1409、plugins/spec-autopilot/scripts/autopilot.py:734
- 前提: rework は足りない行があると、park のコマンドを出さずに終える
  - path: plugins/spec-autopilot/scripts/rootcause.py:81-85
- 前提: subagent の transcript の行の多くは時刻（timestamp）を持ち、meta.json は finished の欄を持つ
  - コマンド: `python3 -c "import json,sys; rows=[json.loads(l) for l in open(sys.argv[1]) if l.strip()]; print(len(rows), sum('timestamp' in r for r in rows))" <最新の subagent の jsonl>` → 215 174（meta.json の欄にも finished がある）
  - path: plugins/spec-autopilot/hooks/stop.py:336-346（finished を読む今の実装）
- 前提: 承認後に人へ問いの数え方は、agent が走っていたかを subagent の transcript の mtime で決め、done は記録と数え直しの大きいほうを出す
  - path: plugins/spec-autopilot/scripts/transcript.py:202、plugins/spec-autopilot/scripts/autopilot.py:1424-1434
- 前提: commands/autopilot.md の C の 6 は、done の後の「OK」「推奨で」を一律に相づちとして扱う
  - path: plugins/spec-autopilot/commands/autopilot.md:113
- 前提: 評価役は変異の印を `git apply` の前に書き、C の 3 は `-R --check` が通らない印を一律に block する
  - path: plugins/spec-autopilot/agents/autopilot-reviewer.md:21、plugins/spec-autopilot/commands/autopilot.md:104
- 前提: autopilot.py は 1493 行で、1500 行の目安まで 7 行しかない
  - コマンド: `wc -l plugins/spec-autopilot/scripts/autopilot.py` → 1493

## 作り方
この spec の ADR のとおり、各 Issue を、それが名指しした読み手（関数か文書の 1 節）の中だけで直す。共通の層は作らない。

R3 は、`gh pr checks` が `no checks reported` で終わったときに、run がまだ 0 本として返す。R7 は、承認のときに満たすかの列を state.json に控え、承認し直しで今の列と比べる。R10 は、走っていたかを subagent の transcript の行の時刻と meta.json の finished で決め、Stop hook が数えた発言の時刻を state.json に控え、done が読める transcript で控えを判定し直す。

承認の後に子 3 本へ分け、子 1 → 子 2 → 子 3 の順に 1 本ずつ回す（依る spec は持たず、前の子のマージの後に main から着手する）。順は、夜の自走を誤って止めるか誤った操作に導く Issue（CI の未報告の失敗扱い、読めない待ちの記録で行を消させる案内、デプロイを待たせる案内）を持つ子 1 を先にし、承認の前後の案内の子 2、件数と done の後の扱いの子 3 の順にする（人の発言「優先度が高いものを先に」）。

- 子 1（M）: R1〜R4。待ち・デプロイ・Stop hook の読み手（deploy.py・stages.py・overnight.py・hooks/stop.py の judge）とそのテスト
- 子 2（M）: R5〜R9。承認・lint・作り直しの文（autopilot.py・premises.py・rootcause.py・advisor_approval.py、同値のテストの写し、文言をそろえる文書、commands/autopilot.md の B）とそのテスト。autopilot.py の行が 1500 を超えないよう、先に変える関数を下の層に移す（挙動を変えない別の commit）
- 子 3（M）: R10〜R12。人の発言の数え方（transcript.py・hooks/stop.py の anomaly_notice・done_anomalies）と、commands/autopilot.md の C の 3・C の 6、評価役の定義 3 本

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | stage_failures で qa.md の本文に COMMENT_BLOCK.sub をかけてから行に割る | 全部 |
| R2 | stage_errors が no_deploy を stages.check に渡し、_deployed_error が起点の種類で文を分ける | 全部 |
| R3 | poll の ci で、gh の終了の文に `no checks reported` があれば空の一覧を返す | 全部 |
| R4 | judge の except で UnreadableAwaits を分け、ファイル名と行番号だけを文に入れる | 全部 |
| R5 | lint の CLI に `--queue` を足し、queue_lint と同じ ahead を lint に渡す。B の文に付け方を書く | 全部 |
| R6 | 照合の ERROR の文に起点の種類を渡し、写しと文書とテストの文言をそろえる | 全部 |
| R7 | approve で満たすかの列を state.json に控え、human_errors で控えと今の列を比べる | 全部 |
| R8 | rework と check の文を直す | 全部 |
| R9 | refuse_if_unfit の足りない行の分岐で、park のコマンドも続けて出す | 全部 |
| R10 | _alive を行の時刻と finished で決め、Stop hook が数えた発言の時刻を控え、done が控えを判定し直す | 全部 |
| R11 | C の 6 と done の後の節に、返事を直前の文の種類で分ける文を書く | 全部 |
| R12 | 評価役 3 本の印を書く順を `git apply --check` の後にし、C の 3 に当たっていない印の消し方を書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | qa.md の表に `\| R1 \| fail \|` とコメントの中の `\| R1 \| pass \|` を持つ spec で stage_failures を呼ぶテスト。コメントの中だけに fail がある形も | コメントの外の結果だけで決まる |
| R2 | 手元で実物 | 起動が「なし」の spec で、マージの記録の無い check と、マージの記録より前の証拠の check を打つテスト。起動が自動の spec も同じ形で | なしでは「マージ」の文で、「デプロイ」を待つ語を含まない。自動では今の文 |
| R3 | 代役 | 偽の gh が、Issue 42 で観測した `no checks reported` の stderr と exit 1 を返し、次に通る checks を返す形で await を回すテスト。ずっと未報告の形も | 前者は exit 0、後者は timeout の exit 2。CI の失敗は exit 1 のまま |
| R4 | 手元で実物 | awaits.jsonl に切れた行を足した building の spec で、マージの前と後に Stop hook と watch.py の判定を回すテスト | 文にファイル名と行番号と block の案内があり、マージの後は `--no-rollback` の案内もある。絶対パスと「直して続ける」が無い |
| R5 | 手元で実物 | 予算 30 分の spec 3 本のうち 1・2 本目を `approve --queue` で queued にしてから、3 本目に `lint --queue` を打つテスト（tests/test_lineup.py の前に並ぶ分の組み立て） | 3 本目の lint で夜の NOTE が出る。`--queue` の無い lint では出ない |
| R6 | 手元で実物 | 依る spec のある spec の着手で、依る spec の先端に無い名前を `- 変える:` に書いて lineup.py next を回すテストと、依る spec の無い spec の lint のテスト | 前者の block の理由が依る spec の先端を言い、後者が init の時点を言う。同値のテストが通る |
| R7 | 手元で実物 | 承認した spec を block し、満たすかを `全部` から `一部（…）` に変えて `approve --by-advisor` を打つテスト。変えない形と、控えの無い state.json も | 動いた形と控えの無い形は ERROR で番号を出し、変えない形は通る |
| R8 | 手元で実物 | rework を打つテストと、承認の後に spec.md を変えて check を打つテスト | 両方の文に「## 作り方」と「## 要件と作り方」は直さないの語がある |
| R9 | 手元で実物 | 足りない退けた行と要件の文で退けた行の両方を持つ ADR で rework を打つテスト | exit 1 で記録されず、足りない行と park のコマンドの両方が出る |
| R10 | 手元で実物 | 偽の transcript で、agent が 15 分を超えて書かない間の人の発言を、Stop の時点と、agent が発言の後に行を書いた後の done の時点で数えるテスト。finished を持つ meta.json の形と、控えの無い state.json の形も | Stop で控えた発言が done で外れ 0 になる。finished の後の発言は数える。控えの無い形は大きいほう |
| R11 | 手元で実物 | commands/autopilot.md の差分を読む | C の 6 に、問いへの答えと報告への相づちの分け方があり、頼まれていない作業を問わない文が残る |
| R12 | 手元で実物 | 評価役 3 本と commands/autopilot.md の差分を読み、Issue の壊れた patch の形を一時の repo で `git apply --check` に当てる | 印を書くのが --check の後で、C の 3 に差分の無い印を消して回し直す道と、差分のある印の block が残る。壊れた patch は --check で落ちる |

- 目的の確かめ: R4
- 代役の理由: R3（checks がまだ報告されていない PR は、PR を作った直後の数秒しか無く、読み取りだけでは作れない。gh の出力は Issue 42 の観測をそのまま使う）

## 制約
- 予算: 270 分
- 大きさ: L
- playbook: bug-fix
- 想定する脅威: 事故（部品が人か agent に誤った案内・件数・止まりを返し、夜の自走が要らない block や誤った操作をする）。state.json・transcript・awaits.jsonl の偽造は防がない

## モデル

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
- commands/autopilot.md をほかのセッションの PR が先に変えて、取り込みで食い違いが出たとき（当たる要件を park に積み、ほかを進める）
