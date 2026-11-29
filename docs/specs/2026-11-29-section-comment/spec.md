# spec の節を、HTML のコメントの中の見出しで切らずに読む

- ADR: docs/adr/2026-11-29-section-comment.md

## 目的
人の発言:「low2件を修正して」。そのうちの 1 件で、PR #147 の評価役が出した low:「## 作り方」の中で開いた `<!--` が「## 要件と作り方」の見出しと表ごと包む spec を、lint は通す。

観測した事実: 節を切り出す stages.py の section は、`^## <名前>` の行を、HTML のコメントの中でも見出しとして読む。GFM では、行頭の `<!--` から `-->` のある行までがコメントのブロックで、その中の見出しと表は人に見えない。そのため、人が承認のときに見ていない表を lint が検査して通し、逆に、コメントに残した写しを 2 つ目の節として止める。承認のハッシュ（building.sha）も section で「## 作り方」の節を外すので、コメントの中の「## 作り方」を本物の節と取り違える。

できあがったら、lint と承認のハッシュは、人が GFM で読むのと同じ節だけを節として読む。

## 要件
- R1: 「## 作り方」の中で行頭から開いた `<!--` が、「## 要件と作り方」の見出しと表を包み、次の節の見出しの後の行で閉じる spec に `CLI lint` を回したとき、lint は「## 要件と作り方」の節が無いという ERROR を出し、rc=1 で終わる。
- R2: 本物の「## 要件と作り方」の節の前に、行頭の `<!--` で始まるコメントの中に同じ見出しと古い表の写しを置いた spec に `CLI lint` を回したとき、lint は写しを読まず、本物の表だけを検査する（節が 2 つあるという ERROR と、写しの行の ERROR を出さない）。
- R3: 「## 目的」の中に、行頭の `<!--` で始まるコメントで `## 作り方` の見出しの写しを置いた spec を承認した後に、本物の「## 作り方」の節の本文だけを直したとき、承認のハッシュ（building.sha）は承認のときと同じ値を返す。

## 非目標
- 行の途中から始まるコメント（段落の中のインラインの HTML）を見分けること（GFM でも、行頭の見出しは段落を切って見出しになる）
- コードブロック（```）の中の見出しを見分けること（今の spec の書き方では出ていない）
- `## 自走の範囲` の見出しの数え方（light_rules.py:108）を変えること（コメントの中に引いた見出しも節として数えて断る、止める側の限界だと commands/autopilot.md の L の 5 が書いている）
- 先頭の `\n## ` で spec の頭を切る箇所（building.py:14、consent.py:34・54、rootcause.py:60、autopilot.py:1207）を変えること（頭は最初の見出しより前で、節の読み方とは別）
- 版数を上げること（repo の CLAUDE.md の決まりどおり、マージの後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/stages.py:67-69（section）
- 変える: plugins/spec-autopilot/scripts/stages.py:191-197（method_table）
  - メモ: 節の数を数える正規表現も、コメントの外の見出しだけを数える
- 呼び出し元: plugins/spec-autopilot/scripts/building.py:16
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:458
  - メモ: section を通るほかの呼び出し元（autopilot.py の lint・scope_sha〔:910〕、deploy.py:46・129、goal.py:62・74、after.py:15、light.py:48、light_rules.py:101、overnight.py:221、stages.py の requirement_lines など）も、読み方だけが変わる（コメントの中の見出しで節を切らない）。呼び出しの形は変えない
- 変える: plugins/spec-autopilot/tests/test_stages.py:205（SECTION_LINES）
  - メモ: `heading-in-a-comment` は、今はコメントの中の `## x` で節が切れることに依って「コメントが節の中で閉じていない」を期待する。直した後はコメントが閉じて読まれ、後ろの R9 の行が要件に無い ERROR になるので、期待をそれに直す
- 同じ入力: なし
- 別の実装: plugins/spec-autopilot/scripts/light_rules.py:108
  - メモ: `## 自走の範囲` の見出しを、コメントの中も含めて数える。止める側に倒した既知の限界（非目標）なので変えない
- 手本: plugins/spec-autopilot/scripts/stages.py:32（COMMENT_OPEN）
  - メモ: GFM のコメントのブロックの始まり（行頭から 3 つまでの空白と `<!--`）。method_lines が同じ読み方をしている
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_main_progress.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_goal.py -q -n auto

## 変えない挙動
- 「## 要件と作り方」の節の中で閉じないコメントを ERROR にする（SECTION_LINES の `unclosed-comment`）: plugins/spec-autopilot/tests/test_stages.py::test_lint_rejects_a_line_in_the_method_section_that_is_not_the_table_or_a_relaxed_proposal
- 承認の後に要件を変えると check が落ちる: plugins/spec-autopilot/tests/test_main_progress.py

## 前提
- 目的に届く: 節の読み方は section に集まっているので、ここを直せば lint・check・承認のハッシュがそろって人の見る節を読む。コードブロックの中の見出しと、行の途中から始まるコメントは見分けない（非目標）
- 運用: なし（lint と check の中の読み方の直しで、使う人の手順は変わらない）
- 普通のやり方: CommonMark では、行頭（3 つまでの空白）の `<!--` で始まる行から `-->` を含む行までが HTML のブロック（種類 2）で、その中の行は見出しにならない。閉じなければ文書の終わりまで続く。出典: https://spec.commonmark.org/0.31.2/#html-blocks
- 過去: PR #147 で method_lines を GFM の読み方（COMMENT_OPEN）に合わせたが、節の切り出し（section）は前からの正規表現のままで、評価役が low として残した（docs/specs/2026-11-28-req-method-table の PR 本文）
- 前提: section は `^## <名前>\s*$` の最初の行から次の `^## ` の行までを返し、コメントを見分けない
  - path: plugins/spec-autopilot/scripts/stages.py:67-69
  - コマンド: `python3 repro.py <worktree>` → 作り方で開いたコメントが次の節の見出しの後で閉じる spec は lint: OK で rc=0
  - コマンド: `python3 repro.py <worktree>` → 本物の節の前にコメントで写しを置いた spec は、節が 2 つある ERROR と写しの行の ERROR で rc=1
- 前提: 承認のハッシュは、最初の `\n## ` より後の本文から、section で切り出した「## 作り方」の節を外して作る
  - path: plugins/spec-autopilot/scripts/building.py:12-28

## 作り方
stages.py に、文書の中の HTML のコメントのブロック（行頭の COMMENT_OPEN から `-->` を含む行まで。閉じなければ文書の終わりまで）の範囲を返す小さい関数を足す。section は `^## <名前>\s*$` の当たりのうち、その範囲の外にある最初の行から、範囲の外にある次の `^## ` の行までを返す。method_table の節の数も、範囲の外の見出しだけを数える。返す本文は今のまま（コメントの行も含む）で、呼び出し元は変えない。退けた案と理由はこの spec の ADR。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | section がコメントのブロックの中の見出しを読まないので、包まれた節は無いとみなされ、method_table が節の無い ERROR を出す | 全部 |
| R2 | section が範囲の外の最初の見出しを選び、method_table の数え方も範囲の外だけにする | 全部 |
| R3 | building が呼ぶ section が本物の「## 作り方」を選ぶので、外す範囲が本物の節になる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で CLI init し、作り方で開いたコメントが次の節の見出しの後で閉じる spec に CLI lint を回す | base で rc=0、tip で「## 要件と作り方」の節が無い ERROR と rc=1 |
| R2 | 手元で実物 | 一時 repo で、本物の節の前にコメントで写しを置いた spec に CLI lint を回す | base で節が 2 つある ERROR、tip で「## 要件と作り方」の ERROR が無く lint: OK |
| R3 | 手元で実物 | 一時 repo で、目的にコメントの写しの `## 作り方` を置いた spec を承認し、本物の作り方の節だけを直して CLI check を回す | base で「承認の後に変わった」の ERROR、tip でその ERROR が無い |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（人が見ていない表を lint が通す・写しを本物と取り違える）。敵対的に作った spec は想定しない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時 repo
- QA の書き込み先: 手元の一時 repo と spec のディレクトリの evidence だけ
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
