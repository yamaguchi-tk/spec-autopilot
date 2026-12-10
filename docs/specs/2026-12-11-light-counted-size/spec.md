# 軽量フローの大きさの門を、申告と数えた大きさの大きい方で判定する

- ADR: docs/adr/2026-12-11-light-counted-size.md

## 目的
PR #441（大きさで止めない）で、既存の repo の lint は、申告の大きさが数えた大きさより小さくても、初回の合意の申告 S のほかは NOTE で通すようになった。軽量フロー（人の合意を省く流れ。S と M だけを受ける）の門は申告の大きさだけを見ているので、数えると L になる変更でも `- 大きさ: M` と書けば入れ、block の後に申告を S に書き換えれば M のときに人へ戻す 2 行の判定を飛ばせる。#441 の前は lint がこれを ERROR で止めていた。軽量フローの門が守っていた範囲（小さい変更だけを人の合意なしで回す）を、#441 の前と同じに戻す。

人の発言は「寝るので自律で進めて」「マージもして」「判断が出来なかったら止めて」。この穴は、#441 の後の文書の PR の独立レビューが見つけた（approval-path、high）。

## 要件
- R1: 既存の repo で、数えた大きさが L の spec を `- 大きさ: M`（または S）と申告して `light.py approve` にかけたとき、light.py approve は ERROR で断り、合意ありで進めるよう言う。数えられないとき（git が失敗したなど）も L として断る。
- R2: 軽量フローの run が block した後、数えた大きさが M の spec の申告を S に書き換えて `autopilot.py approve --by-advisor` にかけたとき、approve は M の門（人に戻す 2 行）を当てる。
- R3: 軽量フローの run が block した後、数えた大きさが L の spec を申告 M か S で `autopilot.py approve --by-advisor` にかけたとき、approve は人の返事を求める。数えられないときも L として扱う。

## 非目標
- 新しく作る repo の軽量フローの門（大きさを数えないので、申告だけで決める今の形のまま）
- 合意ありの run の lint の大きさの扱い（#441 のまま。L は NOTE、申告が小さいときは NOTE）
- 手順の文書の直し（#441 に合わせる文書の PR で別に直す）
- 入口（light.py approve）の申告 S・数えた M（lint が phase discovery の申告 S を既に ERROR にしている。autopilot.py:479-480）
- 軽量フローの run を #441 の「大きさで止めない」の対象にすること。軽量フローは人の合意を省くので、#441 の前と同じく S・M に限る（人の「MからLに変わったりすると承認し直しになったりした」は合意ありの run の話で、入口で L と分かった spec は合意ありで進めれば相談役 2 段で承認でき、夜に止まらない。軽量フローの run が自走中に L に育って block したときは、#441 の前と同じく人の返事が要り、夜はそこで止まる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/light_rules.py:104-114（size_errors）
  - メモ: 既存の repo では申告と数えた大きさ（autopilot.counted_size）の大きい方で判定する。数えられないときは L
- 変える: plugins/spec-autopilot/scripts/light_rules.py:156-161（reapproval_errors）
- 変える: plugins/spec-autopilot/scripts/light.py:40-70（m_errors、cmd_approve）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1066-1088（reply_needed、advisor_gate_errors、cmd_approve）
  - メモ: light_rules は autopilot を import できない層なので、数えた大きさは呼び出し側（autopilot.py・light.py）で counted_size から取って渡す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1178
- 別の実装: なし
- 同じ入力: 大きさ
- 手本: plugins/spec-autopilot/tests/test_light.py:286
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- 新しく作る repo の申告 M の軽量フローは、申告だけで M の門を当てる: plugins/spec-autopilot/tests/test_light.py

## 前提
- 目的に届く: 軽量フローの入口と、軽量フローの run の相談役だけの承認し直しは、数えた大きさで門を当てるようになる。新しく作る repo は数えないので、申告を小さく書く穴は残る（#441 の前も同じ）
- 運用: 軽量フローを使う agent が `light.py approve` を回し、断られたら合意ありで進める。block の後の承認し直しで断られたら、block・status の案内（reply_needed）が人の返事を求める
  - path: plugins/spec-autopilot/references/stages/light.md:5
  - path: plugins/spec-autopilot/scripts/autopilot.py:1178
- 前提: light_rules は stages・deploy のほかを import しない層で、counted_size は autopilot.py にある
  - path: plugins/spec-autopilot/tests/test_import_layers.py:268-274
- 前提: reply_needed は block・status の案内からも呼ばれる。そこで数えられない（git が失敗した、影響範囲の ERROR がある）ときも例外で落とさず L として扱う
  - path: plugins/spec-autopilot/scripts/autopilot.py:1066-1068
  - path: plugins/spec-autopilot/scripts/autopilot.py:1178
- 前提: 軽量フローの門は申告の大きさだけを見る
  - path: plugins/spec-autopilot/scripts/light_rules.py:104-111
  - path: plugins/spec-autopilot/scripts/light.py:67-71
- 前提: 既存の repo の lint は、申告が数えた大きさより小さくても、phase が discovery の申告 S のほかは ERROR にしない
  - path: plugins/spec-autopilot/scripts/autopilot.py:475-488
- 前提: 数えた大きさは counted_size で取れ、git が失敗すると RuntimeError を投げる
  - path: plugins/spec-autopilot/scripts/autopilot.py:425-436
- 前提: 入口では、申告 M・数えた L の spec は lint の L の NOTE だけで通り、申告 M の門（m_errors）に進む
  - path: plugins/spec-autopilot/scripts/light.py:60
  - path: plugins/spec-autopilot/scripts/light.py:67-71
  - path: plugins/spec-autopilot/scripts/autopilot.py:479-482
- 普通のやり方: 門の判定は、利用者が書いた申告ではなく、機械が数えた値を正本にする（この repo の lint の大きさの数え方と同じ）
- 過去: #441 の前は、申告が数えた大きさより小さいと lint が ERROR にしていたので、軽量フローの門は申告だけで足りていた（plugins/spec-autopilot/tests/autopilot_before.py:28-36）

## 作り方
軽量フローの大きさの門（light_rules.size_errors）に、既存の repo では申告と数えた大きさの大きい方を渡す。入口（light.py approve）と承認し直し（reapproval_errors）が同じ関数を使うので、両方が同じ判定になる（docs/adr/2026-12-11-light-counted-size.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | light.py approve の大きさの判定に、既存の repo では申告と数えた大きさの大きい方を使う。数えられないときは L | 全部 |
| R2 | reapproval_errors に同じ大きい方の大きさを渡し、M なら M の 2 行を当てる | 全部 |
| R3 | reapproval_errors に同じ大きい方の大きさを渡し、L なら人の返事を求める。数えられないときは L | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で、変えるファイル 6 つ以上の spec を申告 M で、相談役 2 段の記録を先に作ってから `light.py approve` にかける。base と tip で比べる | base は approved（軽量フロー）、tip は ERROR で断る |
| R2 | 手元で実物 | 軽量フローの run を block させ、数えた大きさ M の spec の申告を S に書き換え、QA の書き込み先を書いて `approve --by-advisor` にかける | base は通り、tip は M の 2 行で人の返事を求める |
| R3 | 手元で実物 | 軽量フローの run を block させ、数えた大きさ L の spec を申告 M で `approve --by-advisor` にかける | base は通り、tip は人の返事を求める |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- 夜に進める: 人は夜に進めることを必須とした。この spec で増える止まりは、軽量フローで数えた大きさが L のとき（合意ありで相談役 2 段の承認に進めるので、人は要らない）と、軽量フローの run の block の後の承認し直しで数えた大きさが L か、M で 2 行に当たるとき（ここは人の返事が要り、夜は止まる。#441 の前と同じ）だけ
- 想定する脅威: 事故だけ（agent が申告を小さく書いて軽量フローに入る・人への戻りを飛ばす）。敵対的な入力は想定しない
- 手戻り元: 2026-12-10-one-spec-no-size-stop
- playbook: bug-fix

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
