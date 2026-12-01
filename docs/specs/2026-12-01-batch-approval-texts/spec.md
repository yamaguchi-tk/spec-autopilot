# 承認・lint・作り直しの案内と承認し直しの門の食い違いを直す

- ADR: docs/adr/2026-12-01-batch-approval-texts.md

## 目的
人の発言:「目的の spec でまとめて」「OK、承認」（目的の spec 2026-12-01-open-issues-batch の承認）。親の R5・R7・R8・R9（#62・#154 の 2 と 4・#24）を受け持つ。

承認と lint と作り直しの部品が、承認の後に初めて夜通しの注意を出す、満たすかを `一部` に下げた承認し直しを人に示さずに通す、直してはいけない節を区別せずに案内する、park のコマンドを出しそびれる。できあがったら、承認の前に人が見るべきものが承認の前に見え、agent が案内どおりに直して 1 巡むだにすることが無くなる。

## 要件
- R1: `CLI lint <dir> --queue` を打ったとき、lint は `approve --queue` と同じく、このセッションで前に並ぶ spec の予算とマージ後の予算を足して夜通しの前提（keep-awake・バッテリー・macOS の更新・見回り役の NOTE と、SSO の NOTE・ERROR）を見る。`--queue` の無い lint は今のまま。commands/autopilot.md の B は、まとめて承認する spec の lint に `--queue` を付けるよう書く。
- R2: `approve --by-advisor`（block の後の相談役の承認し直し）は、「## 要件と作り方」の満たすかの列が、最後の承認のときより `全部` から `一部（…）` に動いた要件があるか、最後の承認のときの列が分からない（この版より前の承認）とき、ERROR にして人の返事を求め、動いた要件の番号を出す。
- R3: `autopilot.py rework` の出力と、承認の後に spec.md が変わったときの check の ERROR の文は、直してよい節を「「## 作り方」の節」と書き、「「## 要件と作り方」の節は直さない」を含める。
- R4: `autopilot.py rework` の ADR に、足りない退けた行と、要件の文で退けた行の両方があるとき、rework は今までどおり exit 1 で記録せず、足りない行に続けて、要件の文で退けた行ごとの `overnight.py park ... --req R<n>` のコマンドを出す。

## 非目標
- 満たすかの列が `一部` から `全部` に動いた承認し直しを人に戻すこと
- 前の版で承認した spec に満たすかの列の控えを後から足すこと
- 照合の ERROR の文の起点の言い方（#84。別の子 2026-12-01-batch-origin-wording が受け持つ）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:969-1000（cmd_lint、queue_lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:723-736（check）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1070-1102（cmd_approve）
  - メモ: 承認のときの満たすかの列を残し、--by-advisor では新しい比べ方の関数も呼ぶ（R2）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1160-1172（cmd_block）
  - メモ: block の案内が、満たすかの列の動きでも「相談役で承認し直せない」を出す（R2。出さないと 1 巡むだにする）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1238-1245（status）
  - メモ: status の案内も block と同じ
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py（全体）
  - メモ: 満たすかの列を取り出して控えと比べる関数を新しく足す（R2）。human_errors・since_of・scope_sha・COMMENT_BLOCK はここに置かない（test_autopilot_r3_equivalence.py:179-181）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1386-1410（cmd_rework）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1437-1490（main）
  - メモ: lint の引数に `--queue`（R1）。autopilot.py は 1493 行。1500 行を超えないよう、変える関数を下の層に移すのは挙動を変えない別の commit にする
- 変える: plugins/spec-autopilot/scripts/rootcause.py:72-85（refuse_if_unfit）
- 変える: plugins/spec-autopilot/scripts/light.py:75-90（cmd_approve）
  - メモ: 軽量フローの承認も scope_sha256 と同じく満たすかの列を控える（R2。控えないと軽量フローの spec の承認し直しが常に ERROR になる）
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: B の 3・4 の lint の付け方（R1）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
- 変える: plugins/spec-autopilot/tests/test_autopilot_equivalence.py（全体）
- 変える: plugins/spec-autopilot/tests/autopilot_before.py（全体）
  - メモ: 160-162 行の check の文の写しを R3 にそろえる（同値のテストの case no_merge_recorded_in_a_merge_scope）
- 変える: plugins/spec-autopilot/tests/test_light.py（全体）
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py（全体）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1083
  - メモ: approve --by-advisor が human_errors を呼ぶ。human_errors は変えない（同値のテスト test_autopilot_r3_equivalence.py が前の写しと突き合わせる）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1405
  - メモ: cmd_rework が rootcause.refuse_if_unfit を呼ぶ
- 手本: plugins/spec-autopilot/scripts/autopilot.py:1063-1066（scope_sha256 の控えと比べ方。R2）
- 同じ入力: scope_sha256、REQ_REJECT
  - メモ: state.json の欄と、ADR の段の行
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_rootcause.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: 全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 範囲の節を変えた承認し直しは人に戻す: plugins/spec-autopilot/tests/test_advisor_approval.py
- 要件の文で退けた行だけの ADR で park のコマンドを出す: plugins/spec-autopilot/tests/test_rootcause.py
- 目的の spec の lint の夜の NOTE: plugins/spec-autopilot/tests/test_goal.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 4 つの Issue の形は消える。前の版で承認した spec は相談役で承認し直せなくなり、人の返事が要る
- 運用: main が B の手順で lint を回して人に示し、承認し直しと rework の出力に従って進める
  - 人の発言: 「目的の spec でまとめて」
- 普通のやり方: なし（spec-autopilot に固有の承認の門と文の直しで、外に同じ種類のものが無い）
- 過去: #62 のうち `--goal` は lint がもう受けていて、残りは前に並ぶ spec の分だけ。#154 の 1 と 3 は PR 203 が直した
  - メモ: 親の spec の `- 過去:` と `- 前提:` の行
- 前提: `CLI lint` は `--goal` を受けるが、前に並ぶ spec の分（ahead）を渡さない。approve --queue の lint は queued と building の spec だけを前に並ぶ分に数える
  - path: plugins/spec-autopilot/scripts/autopilot.py:971、plugins/spec-autopilot/scripts/autopilot.py:991-1000（queue_lint が ahead を足す）
- 前提: 相談役の承認し直しの門は、自走の範囲の節のハッシュだけを見て、「## 要件と作り方」の満たすかの列を見ない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1059-1067
- 前提: rework の出力と check の文は「作り方の節」とだけ書く
  - path: plugins/spec-autopilot/scripts/autopilot.py:1409、plugins/spec-autopilot/scripts/autopilot.py:734
- 前提: rework は足りない行があると、park のコマンドを出さずに終える
  - path: plugins/spec-autopilot/scripts/rootcause.py:81-85
- 前提: 軽量フローの承認も scope_sha256 を控え、block の後に `approve --by-advisor` で承認し直せる
  - path: plugins/spec-autopilot/scripts/light.py:83
- 前提: autopilot.py は 1493 行で、1500 行の目安まで 7 行しかない
  - コマンド: `wc -l plugins/spec-autopilot/scripts/autopilot.py` → 1493

## 作り方
この spec の ADR のとおり、各関数の中で直す。満たすかの列の比べ方は advisor_approval.py に新しい関数として置き、human_errors は変えない。autopilot.py が 1500 行を超えるときは、cmd_rework を rootcause.py に移す（挙動を変えない別の commit）。

- R1: lint の CLI に `--queue` を足し、queue_lint と同じ前に並ぶ分（ahead）を lint に渡す。B の文に付け方を書く
- R2: approve（合意ありと軽量フロー）で満たすかの列を state.json に控える。advisor_approval.py に、spec の本文と控えから `全部` から `一部` に動いた要件（控えが無ければ「分からない」）を返す関数を足し、approve --by-advisor（ERROR）と block・status の案内（相談役で承認し直せない）の 3 か所から呼ぶ
- R3: rework と check の文を直す
- R4: refuse_if_unfit の足りない行の分岐で、park のコマンドも続けて出す

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | lint の CLI に `--queue` を足し、queue_lint と同じ ahead を lint に渡す。B の文に付け方を書く | 全部 |
| R2 | approve で満たすかの列を state.json に控え、advisor_approval.py の新しい関数で控えと今の列を比べ、approve --by-advisor と block・status の案内から呼ぶ | 全部 |
| R3 | rework と check の文を直す | 全部 |
| R4 | refuse_if_unfit の足りない行の分岐で、park のコマンドも続けて出す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 予算 30 分の spec 3 本のうち 1・2 本目を `approve --queue` で queued にしてから、3 本目に `lint --queue` を打つテスト（tests/test_lineup.py の前に並ぶ分の組み立て）と、commands/autopilot.md の B の差分を読む | 3 本目の lint で夜の NOTE が出る。`--queue` の無い lint では出ない。B にまとめて承認する spec の lint に `--queue` を付ける文がある |
| R2 | 手元で実物 | 承認した spec を block し、満たすかを `全部` から `一部（…）` に変えて `approve --by-advisor` と block・status の出力を見るテスト。変えない形と、控えの無い state.json も | 動いた形と控えの無い形は approve が ERROR で番号を出し、block・status は相談役で承認し直せないと案内する。変えない形は通る |
| R3 | 手元で実物 | rework を打つテストと、承認の後に spec.md を変えて check を打つテスト | 両方の文に「## 作り方」と「## 要件と作り方」は直さないの語がある |
| R4 | 手元で実物 | 足りない退けた行と要件の文で退けた行の両方を持つ ADR で rework を打つテスト | exit 1 で記録されず、足りない行と park のコマンドの両方が出る |

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-open-issues-batch
- 親の要件: R5、R7、R8、R9
- 着手の順: 2026-12-01-batch-wait-readers → 2026-12-01-batch-approval-texts → 2026-12-01-batch-origin-wording → 2026-12-01-batch-anomaly-counts → 2026-12-01-batch-after-done-docs（親の子 1 → 子 2 → 子 3 の順を、分けた子に広げたもの。lineup.py next が承認した順に着手する）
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
