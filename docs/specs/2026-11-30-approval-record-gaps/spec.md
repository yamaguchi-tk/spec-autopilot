# 承認の門が人の発言と承認の中身を確かめそこねる 3 つの形を直す

- ADR: docs/adr/2026-11-30-approval-record-gaps.md

## 目的
人の発言:「まとめて対応できるものはまとめて対応して」「優先度が高いものを先に」。Issue 102・93（同じ不具合）、121、120、124 を直す。

観測: (1) セッションの途中で EnterWorktree で別の worktree に移ると、Claude Code は transcript を移った先の project のディレクトリへ移すが、UserPromptSubmit hook の記録の transcript_path は古いまま残る。approve はそのパスを開いて FileNotFoundError で止まり、人の返事は済んでいるのにもう 1 往復求める。(2) `CLI lint` は目的の spec（`approve --goal`）と同じ判定で回せないので、大きさ L の目的の spec では L の ERROR が必ず残り、承認の中身を記録しない。そのため連番だけの直しでも人の OK を求め直す。(3) spec のディレクトリを読めないと、lint が通った後の記録で PermissionError の traceback になり rc=1 で終わる。(4) 目的の spec の手順の文書は、申告を L に上げると書いていないので、申告 M のまま人に示すと `approve --goal` が「大きさ M は数えた大きさ L より小さい」で止まる。

できあがったら、人の返事が済んだ承認は、worktree を移っても、目的の spec でも、往復を増やさずに通る。

## 要件
- R1: 人の発言の記録の transcript_path にファイルが無く、同じ session id の transcript が Claude の設定の置き場にちょうど 1 つあるとき、approve はその transcript で人の発言を確かめ、承認の起点より後に人の発言があれば通す。
- R2: 記録の transcript_path にファイルが無く、同じ session id の transcript が 0 か 2 つ以上のとき、approve は今と同じ文で止まり、ほかの session id の transcript は読まない。
- R3: `CLI lint <dir> --goal` を打つとき、lint は `approve --goal` と同じ判定で ERROR を数え、ERROR が無ければ承認の中身を記録する。
- R4: spec のディレクトリを読めない（読み取り権が無い）とき、`CLI lint` は「記録は残さない」の NOTE を出して rc=0 で終わり、traceback を出さない。
- R5: 目的の spec の手順を読むとき、文書は、目的の spec の承認の前に `CLI lint <dir> --goal` を通すことと、目的の spec の申告を `- 大きさ: L` にすることを書く。

## 非目標
- 記録の transcript_path を hook の側で書き直すこと（hook は人の発言のたびにしか動かない）
- `approve --goal` の判定を変えること（申告の小ささの ERROR は残す）
- `--goal` の無い lint の判定を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:215-243（require_user_after）
  - メモ: 記録のパスにファイルが無いとき、同じ session id の transcript を設定の置き場から 1 つだけ引く
- 変える: plugins/spec-autopilot/scripts/autopilot.py:955-961（cmd_lint）
  - メモ: `--goal` を受けて lint に渡す。main の lint の parser に `--goal` を足す
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1428-1443（main）
- 変える: plugins/spec-autopilot/scripts/consent.py:83-122（record）
  - メモ: ディレクトリを開けないときも NOTE を返す
- 変える: plugins/spec-autopilot/commands/autopilot.md:61（全体）
  - メモ: 目的の spec の lint を `--goal` にし、申告を L にすると書く
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/scripts/advisor_approval.py:58（設定の置き場を CLAUDE_CONFIG_DIR か ~/.claude で引く）
- 手本: plugins/spec-autopilot/tests/test_consent.py:339（ディレクトリの権限を変えて記録を確かめるテスト）
- 手本: plugins/spec-autopilot/tests/test_goal.py:19（large_goal）
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:1395-1402
  - メモ: session_transcript（done の異常の数え上げが読む）。同じ引き直しを当てる
- 別の実装: plugins/spec-autopilot/scripts/said.py:66-72
  - メモ: 照合役に渡す人の発言の書き出し。同じ引き直しを当てる
- 同じ入力: transcript_path、CLAUDE_CONFIG_DIR
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_autopilot.py -q -n auto
  - メモ: 全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- 人の発言の門（transcript の origin が human の行で確かめる）: plugins/spec-autopilot/tests/test_autopilot.py
- 承認の中身の記録（lint が通ったときだけ、同じハッシュでは書き換えない）: plugins/spec-autopilot/tests/test_consent.py
- 目的の spec の承認: plugins/spec-autopilot/tests/test_goal.py

## 前提
- 目的に届く: 3 つの形の往復は無くなる。transcript を同じ session id で 2 つ以上見つけたとき（設定の置き場を手で写した場合など）は、今のとおり止まる
- 運用: main が commands/autopilot.md の B の 3〜5 のとおり lint と approve を打つ
  - path: plugins/spec-autopilot/commands/autopilot.md:84
- 普通のやり方: 動いたファイルは、変わらない鍵（ここでは session id）で探し直す。この repo でも、subagent の記録は設定の置き場の projects の下を glob で引いている
- 前提: subagent の記録は、設定の置き場（CLAUDE_CONFIG_DIR か ~/.claude）の projects の下を session id で引く
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:56-58
- 前提: Claude Code は transcript を設定の置き場の `projects/<cwd を符号にした名前>/<session id>.jsonl` に置き、ファイル名は session id のまま変わらない（移るのはディレクトリだけ）
  - コマンド: `ls ~/.claude/projects/*/<このセッションの session id>.jsonl` → 1 件（このセッションの worktree の名前のディレクトリの下）
  - 未確認: EnterWorktree で移った後もファイル名が同じことは、Issue 102・93 の観測（移った先の project のディレクトリへ移した）だけで、手元では移して確かめていない
- 過去: 承認の起点を中身のハッシュで決める変更（PR 156）で、git switch で mtime だけが変わっても起点が動かなくなった（Issue 146 は直っている）。目的の spec の lint は、その変更でも `goal` を渡していない
- 前提: 承認の起点は中身のハッシュの記録で決まり、mtime だけの変化では動かない
  - path: plugins/spec-autopilot/scripts/consent.py:8-9
- 前提: approve は、記録の transcript_path をそのまま開き、ファイルが無いと「人の発言を transcript で確かめられない（FileNotFoundError）」で止まる
  - path: plugins/spec-autopilot/scripts/autopilot.py:227-235
- 前提: cmd_lint は lint に goal を渡さず、ERROR があると consent.record を呼ばない
  - path: plugins/spec-autopilot/scripts/autopilot.py:955-961
- 前提: approve の lint は `goal=a.goal` で回り、goal のときは first_agreement が偽なので L で止めない
  - path: plugins/spec-autopilot/scripts/autopilot.py:601
- 前提: consent.record は、ディレクトリを開く os.open を try の外で呼ぶ
  - path: plugins/spec-autopilot/scripts/consent.py:94-95
- 前提: 目的の spec の手順は、`CLI lint <dir>` を通して L の ERROR だけを残すと書き、申告を L に上げるとは書いていない
  - path: plugins/spec-autopilot/commands/autopilot.md:61

## 作り方
この spec の ADR のとおり、require_user_after（と、同じ記録を読む session_transcript・said.py）は、記録の transcript_path にファイルが無いとき、設定の置き場（CLAUDE_CONFIG_DIR か ~/.claude）の `projects/*/<session id>.jsonl` を glob で引き、ちょうど 1 つならそのパスで人の発言を確かめる。0 か 2 つ以上なら今と同じ文で止める。lint の CLI に `--goal` を足して lint に渡し、ERROR が無ければ今のとおり記録する。consent.record は、ディレクトリを開く os.open も OSError を NOTE にして返す。commands/autopilot.md の目的の spec の項に、`CLI lint <dir> --goal` と、申告を `- 大きさ: L` にすることを書く。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 記録のパスが無いとき、同じ session id の transcript を設定の置き場から 1 つだけ引いて読む | 全部 |
| R2 | 見つけた数が 1 でなければ今の文で止め、glob は記録の session id の名前だけを引く | 全部 |
| R3 | lint の CLI に `--goal` を足し、lint の goal に渡す | 全部 |
| R4 | os.open の OSError を NOTE にして返す | 全部 |
| R5 | 目的の spec の項に lint の `--goal` と申告の L を書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の CLAUDE_CONFIG_DIR の projects の下に、人の発言の行を持つ transcript を置き、hook の記録の transcript_path を消えたパスにして approve を打つ | base で FileNotFoundError の文で止まり、tip で通る |
| R2 | 手元で実物 | 同じ手順で、同じ session id の transcript を 0 個と 2 個、別の session id の transcript を 1 個置いて approve を打つ | tip で、どの形も今と同じ文で止まる |
| R3 | 手元で実物 | large_goal の spec で `lint <dir> --goal` を打ち、state.json の consent を読む | base で lint が `--goal` を受けず、tip で rc=0 と consent の記録が残る |
| R4 | 手元で実物 | lint の通る spec のディレクトリを chmod 0o311 にして lint を打つ | base で traceback、tip で NOTE と rc=0 |
| R5 | 手元で実物 | commands/autopilot.md の目的の spec の項を読む | `lint <dir> --goal` と `- 大きさ: L` が書いてある |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 依る spec: 2026-11-30-light-reapproval-gate
- 直す順: 5 件を同じ PR で直すので、要件の間の順は問わない（Issue の間の優先度は spec の並び〔Issue 181 の spec の後〕で決めた）
- 想定する脅威: 事故（人の返事が済んだ承認を往復させること、別のセッションの transcript で人の発言を数えること）。設定の置き場の transcript の偽造は守らない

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
