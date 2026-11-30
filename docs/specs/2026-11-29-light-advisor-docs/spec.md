# 軽量フローの M の道を、手順と README に書く

- ADR: docs/adr/2026-11-29-light-advisor-docs.md

## 目的
人の発言:「もっとスコープを広げて どの場合に確認を求める必要があるのかを整理して できるだけ自走する範囲を広げたい どうすれば広げられるかを検討して」「最適なフローを検討して」「草案を作って」「OK」（目的の spec 2026-11-29-approval-by-content の承認）。親の R10 を受け持つ。

観測: commands/autopilot.md の L と plugins/spec-autopilot/README.md の軽量フローの節は、軽量フローを小さい修正（S）だけのものと書き、block の後の承認し直しの節は、軽量フローの spec を相談役の承認し直しから外すと書いている。前の子で light.py が M を相談役 2 段で受けるようになっても、main が手順を読んで M の道を選べない。

できあがったら、main は手順どおりに、依頼で要件と完了が決まる M を相談役 2 段で軽量フローに入れ、通らなければ人に示す。

## 要件
- R1: commands/autopilot.md の L は、L の 5 の「`- 大きさ:` が S でない spec は断る」と、冒頭（10 行目）の「小さい修正」を、S と、相談役 2 段が通した M を受ける文に直し、M の道（照合役 → fable-advisor → advice-checker → `light.py approve`。通らなければ B の 4 で人に示す）と、M で `- QA の書き込み先:` が埋まっているか `  - 未確認:` の前提があれば approve が断ることを書く。
- R2: commands/autopilot.md の B の 3 が挙げる SessionStart の相談役の規則の場面の数を、前の子の規則と同じ 5 つにする。
- R3: commands/autopilot.md の block の後の承認し直しの節から、軽量フローの spec をその手順から外す文を消す。
- R4: plugins/spec-autopilot/README.md の軽量フローの節は、M を相談役 2 段で受けることを書き、相談役の節が挙げる 1 段目の相談役の場面（「4 つだけ」）を 5 つに直し、agent の表の fable-advisor の行の場面にも足す。
- R5: opus-advisor の description の場面の並びに、軽量フローの M の承認を足す（前の子が直す fable-advisor の description と同じ並びにする）。

## 非目標
- light.py・SessionStart の規則と、agent の定義のうち R5 の opus-advisor の description を除く部分を変えること（前の子が扱う）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: 10・17 の小さい修正、80 の B の 3、137-147 の L（147 の S でない spec を断る文を含む）、159 の block の後の承認し直し。ほかのセッションの spec もこのファイルを変えるので、着手の前に main を取り込む
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 18-20 の軽量フローの節と、42 の相談役の場面の数、46 の agent の表
- 変える: plugins/spec-autopilot/agents/opus-advisor.md（全体）
  - メモ: 8 行目の description の場面の並び
- 呼び出し元: なし
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_autopilot.py -q -n auto
  - メモ: 文書とコードを突き合わせるテスト。全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 手順に書けば main が M の道を選べる。通る率は前の子の見込みのとおり一部
- 運用: main が /autopilot の L を読んで選ぶ
- 普通のやり方: なし（この plugin の手順書）
- 過去: なし（軽量フローの手順を M に広げた PR は無い）
- 前提: L は軽量フローを小さい修正だけのものと書き、block の後の承認し直しの節は軽量フローの spec をその手順から外す
  - path: plugins/spec-autopilot/commands/autopilot.md:10（小さい修正で A・B を省く）、plugins/spec-autopilot/commands/autopilot.md:159（軽量フローの light.py approve で承認した spec は飛ばす）
- 前提: B の 3 は SessionStart の相談役の規則の場面を 4 つと書く
  - path: plugins/spec-autopilot/commands/autopilot.md:80（4 つの場面）
- 前提: README の軽量フローの節は小さい修正と書き、相談役の節は 1 段目の場面を 4 つと書く
  - path: plugins/spec-autopilot/README.md:20（小さい修正は）、plugins/spec-autopilot/README.md:42（4 つだけ）
- 前提: opus-advisor と fable-advisor の description は同じ場面の並びを持つ
  - path: plugins/spec-autopilot/agents/opus-advisor.md:8、plugins/spec-autopilot/agents/fable-advisor.md:8
- 前提: 今の light.py は S でない spec を断るので、M の道の文は前の子の light.py の直しが入った後でだけ成り立つ
  - path: plugins/spec-autopilot/scripts/light.py:47（S でなければ ERROR）

## 作り方
この spec の ADR のとおり、L の 1・2 に M の道と止まる条件を足し、B の 3 の場面の数と承認し直しの節の文を直し、README の節に 1 文足す。ほかの文は変えない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 差分を読み、light.py の M の門（前の子）の断る条件と突き合わせる | M の道の順と断る 2 つの条件が light.py と同じ |
| R2 | 手元で実物 | 差分を読み、SessionStart の hook の出力と突き合わせる | 場面の数が同じ |
| R3 | 手元で実物 | 差分を読む | 軽量フローを外す文が無い |
| R4 | 手元で実物 | 差分を読み、SessionStart の hook の出力と突き合わせる | M を相談役 2 段で受けると書いてあり、場面の数が hook と同じ |
| R5 | 手元で実物 | opus-advisor.md と fable-advisor.md の description を並べて読む | 場面の並びが同じ |

- 目的の確かめ: R1

## 制約
- 予算: 30 分
- 大きさ: M
- playbook: なし（手順書の文の直しだけ）
- 親 spec: 2026-11-29-approval-by-content
- 親の要件: R9、R10
- 依る spec: 2026-11-29-light-advisor-m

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
- 合意した要件を満たす方法が無いと分かったとき（park に積む。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
- commands/autopilot.md をほかのセッションの PR が先に変えて、取り込みで食い違いが出たとき（当たる要件を park に積み、ほかを進める）
