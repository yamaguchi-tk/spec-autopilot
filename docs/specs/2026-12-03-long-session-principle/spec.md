# 同じセッションで続けて回す原則を足す

- ADR: docs/adr/2026-12-03-long-session-principle.md

## 目的
人の発言:「複数プロセスに渡る作業になる際に、mainセッションで作業をするパターンと子セッションに分割するパターンで　どうするかをルール化したい／問題なのはロングセッションでコンテキストの圧縮が多発するのと、コストとコンテキスト圧縮による実装の長時間化と品質の劣化」。記録で測った結果を受けて「では同じセッションで高速で回す方向で良い／新しいセッションを立てた方が良い場合も整理したい」「autopilotの原則なりにして欲しい」。

記録では、圧縮が品質を落とす証拠は無く、同じセッションの後の spec ほど速く終わった（この spec の ADR）。それでも main は、圧縮や本数を理由にセッションを分けたくなる。できあがったら、main はセッションを分けるかを決める前に原則を読み、分けるのは決まった場合だけになる。

## 要件
- R1: plugin の `references/principles/` に原則のファイル `sessions.md` があるとき、その本文は、複数の spec・作業を同じセッションで続けて回すこと、圧縮の回数・spec の本数・稼働時間を理由に分けないこと、新しいセッションにするのは次の 5 つの場合だけであること（別の repo・別の worktree の作業、前の作業と文脈を共有しない新しい依頼、同時に並べて走らせる独立した作業、人が別に見たい・止めたい作業、アカウントや予算の切り替え）、今の作業の一部（調べもの・レビュー・確かめ）は subagent に渡すことを書く。
- R2: main が /autopilot の手順の中でセッションを分けるかを決めるとき、main は決める前に R1 の原則に当たる。
- R3: 全量のテストを回すとき、テストは原則のファイルを足した後も通る。

## 非目標
- セッションを分けたかを機械で検査すること（hook・lint を足さない）
- Claude Desktop のセッションの提案の仕組みを変えること
- 版数を上げること
- ほかの原則のファイルの文を変えること

## 影響範囲
- 新規: plugins/spec-autopilot/references/principles/sessions.md
- 変える: plugins/spec-autopilot/references/principles/index.md（全体）
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: 32 行目の、原則の索引を読む場面の 1 行だけを変える
- 変える: plugins/spec-autopilot/tests/test_handbook_router.py:54（test_principles_index_points_at_five_existing_targets）
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
- 呼び出し元: なし
- 同じ入力: なし
- 手本: plugins/spec-autopilot/references/principles/rules-as-code.md:1
  - メモ: 原則のファイルの頭の 1 行と見出しの形
- 手本: plugins/spec-autopilot/tests/test_context_budget.py:46（test_every_document_is_within_its_limit）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_handbook_router.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_command.py -q

## 変えない挙動
- 振り分け役の行数と大きさの上限: plugins/spec-autopilot/tests/test_handbook_router.py::test_router_stays_within_150_lines_and_16000_bytes
- 段と原則のファイルが名指しされること: plugins/spec-autopilot/tests/test_handbook_router.py::test_every_stage_and_principle_file_is_named_by_the_router_or_the_index
- commands の参照が実在すること: plugins/spec-autopilot/tests/test_spec_command.py

## 前提
- 目的に届く: 原則は散文なので、main が読まずに分けることは止められない。読む場面を振り分け役の 1 行に足して、読む機会を作るところまで
- 運用: /autopilot を回す main が、セッションを分ける前に原則の索引から読む。この repo の CI が全量のテストを回す
  - 人の発言: 「autopilotの原則なりにして欲しい」
  - path: .github/workflows/test.yml:37（全量のテストを回す）
- 普通のやり方: Claude Code の文書は、文脈が長くなったら /clear や subagent で文脈を分けるよう勧める。ここでは記録で圧縮の害が見えなかったので、分けるのを決まった場合に絞る（https://code.claude.com/docs/en/best-practices）
- 過去: 原則のファイルは handbook-router の spec で手順書から分けた（`git log -- plugins/spec-autopilot/references/principles`）。セッションの分け方の原則は今まで無い。gh pr list --state all --search "セッション" で同じ直しの PR は無かった
- 前提: 振り分け役は、人に問う・示す・待つ・規則を足す前に原則の索引を読ませる
  - path: plugins/spec-autopilot/commands/autopilot.md:32
- 前提: 原則の索引の名指しは、テストが固定の集まりで確かめる
  - path: plugins/spec-autopilot/tests/test_handbook_router.py:54-60
- 前提: plugin の下の .md は、字数の上限の JSON に上限が無いとテストが落ちる
  - path: plugins/spec-autopilot/tests/test_context_budget.py:51-53

## 作り方
原則のファイル `sessions.md` を 1 つ足し、原則の索引に 1 行、振り分け役の索引を読む場面に「セッションを分ける」を足す。根拠の数字は ADR に置き、原則のファイルには書かない。原則の索引のテストの固定の集まりに `sessions` を足し、字数の上限の JSON に新しいファイルの上限を足して、振り分け役と索引の上限を直した後の字数に上げる。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | sessions.md に、続けて回す原則・分けない理由・分ける 5 つの場合・subagent の使い分けを書く | 全部 |
| R2 | 振り分け役の 32 行目の、原則の索引を読む場面にセッションを分ける前を足し、索引に sessions.md を名指す 1 行を足す | 全部 |
| R3 | 索引のテストの固定の集まりに sessions を足し、上限の JSON に sessions.md を足して振り分け役と索引の上限を上げる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | sessions.md を読み、R1 の項目と突き合わせる | 続けて回す・分けない理由・5 つの場合・subagent がすべて書いてある |
| R2 | 手元で実物 | 振り分け役の索引を読む行と索引を読む | 読む場面にセッションを分ける前があり、索引が sessions.md を名指す |
| R3 | 手元で実物 | 回帰テストを回し、索引から sessions.md の行を消して回し、戻して回す | 通る。消すと落ちる。戻すと通る |

- 目的の確かめ: R2

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: なし（文書の原則を足すだけで、機能・不具合・IaC・外部サービス・リファクタのどれでもない）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: なし
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
