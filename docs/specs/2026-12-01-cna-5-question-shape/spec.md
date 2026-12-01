# 人への問いの形を Stop hook で守らせる

- ADR: docs/adr/2026-12-01-cna-5-question-shape.md

## 目的
目的の spec「人に承認と判断を求めるのを、要る場面だけにする」（docs/specs/2026-12-01-cut-needless-approvals）の子。親の目的は、中身を変えていない spec の承認し直し（観測で 5 件以上、同じ spec を 6 回）と、文脈の無い問いを減らすことで、利用者は分析の観点に「無駄な承認」を挙げ、「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。引き継いだ直後のセッションが内部の呼び名だけで問う、問いが埋もれる、戻せる作業を何度も問う、という文脈の無い問いを減らす

## 要件
- R1: このセッションが spec-autopilot の spec を作った・承認した・引き受けた（init・approve・adopt・resume を実行した）後、assistant の最後の文が人への問い（`？` で終わる行）を含むとき、Stop hook は、その文が次の 4 つを満たさなければ turn を終えさせず、書き直すか問わずに進むよう求める。(1) `？` で終わる行がちょうど 1 つ。(2) `問いの種類:` の行が 1 つあり、値が「人しか知らない事実」「操作の許可」「目的を変える決定」のどれか。(3) `背景:` の行があり、問う理由になった出来事を、子の番号・要件の番号などの内部の呼び名だけで済ませずに書いている（内部の呼び名には、同じ行で何を指すかを添える）。(4) `推奨:` の行がある。求める文は、3 つの種類に当たらない問いなら問わずに進めると示す。

## 非目標
- 親 spec のほかの要件（R1・R2・R3・R4・R5・R6・R7・R9）。ほかの子が受け持つ
- 親 spec の非目標の全部（docs/specs/2026-12-01-cut-needless-approvals/spec.md の「## 非目標」）
- 戻せる作業の確認に `問いの種類: 操作の許可` と書いた問いを止めること。値が 3 つのどれかかだけを見て、問いの中身が種類に合うかは見ない（親の非目標「問いの中身の良し悪しを機械で判定すること」に当たる）
- 半角の `?` で終わる行を問いと数えること（親の R8 の文は全角の `？` だけを挙げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:902-931（cmd_init）
  - メモ: CLAUDE_CODE_SESSION_ID があれば、このセッションの記録のファイルを（無ければ空の並びで）作る。spec は記録に足さない
- 変える: plugins/spec-autopilot/hooks/stop.py:378-415（decide）
- 変える: plugins/spec-autopilot/scripts/transcript.py:121-126（_asks）
  - メモ: _asks の隣に、本文から問いの行（全角の `？` で終わる行。コードブロック・引用・表の行を除く）を返す関数を足す。押し返しを数える関数は、先に着手する兄弟 cna-3 が置いたものを使う
- 変える: plugins/spec-autopilot/hooks/session_start.py:27-62（全体）
  - メモ: 32 行の (c) の文に、spec の承認を求める問いが当たると足す（作り方 6）。2 段の相談の文に、相談役と検証役の prompt に `spec のディレクトリ:` の行で spec を渡すと足す（作り方 7）
- 変える: plugins/spec-autopilot/commands/spec.md:25-36（全体）
- 手本: plugins/spec-autopilot/scripts/transcript.py:121-126（_asks。本文が問いで終わるかを読む）
- 手本: plugins/spec-autopilot/scripts/transcript.py:215-227（_human。Stop hook の押し返しの行を見分ける）
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:156-175
  - メモ: reasons。記録の spec を読むだけなので、init が作る空の記録では何もしない
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:280-290
  - メモ: tick_one。起こす・報告するのは reasons が理由を返すときだけ
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:157-176
  - メモ: specs・startable。記録の spec を読むだけなので、空の記録では何もしない
- 同じ入力: CLAUDE_CONFIG_DIR、SPEC_AUTOPILOT_HOME、CLAUDE_CODE_SESSION_ID、sessions/<id>.json
  - メモ: sessions/<id>.json は watch.py・lineup.py も読む（上の呼び出し元）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_anomalies.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_small_fixes_2.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_ladder_setup.py -q -n auto

## 変えない挙動
- spec の無いセッションでは Stop hook は止めない: plugins/spec-autopilot/tests/test_autopilot.py::test_stop_hook_allows_without_specs
- 壁打ち中の spec だけのセッションでは、Stop hook は問いの形の検査のほかでは止めない: plugins/spec-autopilot/tests/test_autopilot.py::test_stop_hook_allows_in_discovery
- init は discovery の置き場を作る: plugins/spec-autopilot/tests/test_autopilot.py::test_init_creates_artifacts_in_discovery

## 前提
- 目的に届く: 親 spec（2026-12-01-cut-needless-approvals）の R8 を満たし、親の目的のうち文脈の無い問いを減らすところ（中身の良し悪しは見ない）に届く。spec を扱っていないセッション（記録のファイルの無いセッション）の問いは届かない。親のほかの要件はほかの子が受け持つ
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進め、人は朝の報告で block と相談役の否を読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64
- 普通のやり方: Claude Code の Stop hook は、`decision: "block"` と `reason` を返すと turn を終えさせず、reason を次の指示として渡す（同じ turn の続きの停止では payload の `stop_hook_active` が true になる）。repo の中の手本は、stop.py の decide（plugins/spec-autopilot/hooks/stop.py:378-414。block の理由を組む）と、transcript.py の _asks（plugins/spec-autopilot/scripts/transcript.py:121-126。本文が問いで終わるかを読む）で、この子はその 2 つに分岐を足す
- 過去: 問いの書き方は commands/spec.md の「## 問いの書き方」（2026-11-28 の壁打ちで人が「よくわからない」と返した事例から足した）と SessionStart の相談役の規則で文として決めてきたが、機械の検査は足していない。承認し直しの負担は PR 39・85・91・111 で減らしてきた（`gh pr list --state all --search "承認し直し"` で確かめた）
- 前提: Stop hook は payload の transcript_path で transcript を読める
  - path: plugins/spec-autopilot/hooks/stop.py:349-353
- 前提: 人に問うのを 3 つに限る規則と問いの書き方は、SessionStart の文と commands/spec.md の文で、機械の検査は無い。(c) の文は、目的を変える決定を要件・範囲・合格の条件・非目標が狭まるか広がるものと書き、spec の承認を求める問いを挙げていない
  - path: plugins/spec-autopilot/hooks/session_start.py:31-32
  - path: plugins/spec-autopilot/commands/spec.md:25-36
- 前提: payload の `stop_hook_active` は真偽 1 値で、続けて止めた回数は持たない。decide はこれを retry として読むだけで、hook 自身も連続 block を数えていない
  - path: plugins/spec-autopilot/hooks/stop.py:379
  - path: plugins/spec-autopilot/hooks/stop.py:11
- 前提: Stop hook の押し返しは、transcript に、本文が `Stop hook feedback:` の行と、その次の行からの block の reason の全文から成る user の行（isMeta）として残り、transcript.py はこれを人の発言と見分けている
  - コマンド: `<config>/projects/*spec-autopilot*/*.jsonl の user の行のうち、本文がこの plugin の CONTINUE の文を含む Stop hook feedback の行を python で読む` → 129 行のすべてが「Stop hook feedback:」の行の次の行から reason が続き、isMeta が true。最も長い 1,445 字の行も reason の最後の箇条書きの行まで残っていた。これより長い reason が切られないかは未確認
  - path: plugins/spec-autopilot/scripts/transcript.py:22
  - path: plugins/spec-autopilot/scripts/transcript.py:215-227
- 前提: 先に着手する兄弟 cna-3 が、transcript.py に、最後の人の発言より後の押し返しのうち渡した本文を含むものが続けて何回あるかを数える関数を入れる
  - 未確認: cna-3 はまだ着手していない。承認の順（cna-3 の後にこの子）で着手するので、この子の着手の時点では入っている
- 前提: 相談役と検証役の起動の prompt に、行の先頭が `spec のディレクトリ:` の行で承認する spec を渡す決めは、先に着手する兄弟 cna-3 が commands/autopilot.md の手順の文に入れる。この子の着手まで（cna-3・cna-7 の間）は、その手順の文だけで渡す
  - 未確認: cna-3 はまだ着手していない。承認の順（cna-3・cna-7 の後にこの子）で着手するので、この子の着手の時点では入っている
- 前提: セッションの記録は SPEC_AUTOPILOT_HOME の sessions/<id>.json にあり、done・block の後に release がその spec を外して、残りの並び（空でも）をファイルに書き戻す。ファイルは消さない
  - path: plugins/spec-autopilot/scripts/session.py:9-14
  - path: plugins/spec-autopilot/scripts/session.py:36-41
- 前提: cmd_init はいま記録のファイルを作らず、記録に spec を足すのは approve・adopt・resume（record_spec）だけである。record_spec は session の id が無ければ足さない
  - path: plugins/spec-autopilot/scripts/autopilot.py:259-282
  - path: plugins/spec-autopilot/scripts/autopilot.py:902-931
- 前提: 依る spec のある spec の承認は、依る spec がこのセッションの記録にあるかで「依る spec を先に承認した」と見る。init が discovery の spec を記録に足すと、この門が承認していない spec で通る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1001
  - path: plugins/spec-autopilot/scripts/autopilot.py:1031
- 前提: 記録の spec のディレクトリが消えると、Stop hook は読めない spec として止める。init が草案を記録に足すと、消した草案で Stop hook が止まる
  - path: plugins/spec-autopilot/scripts/session.py:43
  - path: plugins/spec-autopilot/hooks/stop.py:385-389
- 前提: 記録を読む watch.py と lineup.py は、記録の spec を読むだけで、空の記録では動かない
  - path: plugins/spec-autopilot/scripts/watch.py:156-175
  - path: plugins/spec-autopilot/scripts/lineup.py:160-170

## 作り方
1. 問いの行は、Stop hook が transcript の最後の assistant の文を行ごとに読み、行の末尾の空白・強調・閉じ括弧（transcript.py の _QUESTION_TAIL）を除いて全角の `？` で終わる行とする（親の R8 の文どおり）。コードブロック（```` ``` ```` で囲んだ行）の中の行、先頭の空白の後が `>` の引用の行、先頭の空白の後が `|` の表の行は読み飛ばす。この読み方の関数は transcript.py の _asks の隣に置く（_asks は本文の末尾だけを見るので手本の一部）
2. 問いの行があれば、問いの行の数と、`問いの種類:`・`背景:`・`推奨:` の行（行の先頭。前後の空白を除く）を見る。足りなければ、固定の見出しで始まる block の理由で書き直しを求める。理由の本文には、問いの行の原文を入れる。求める文は、3 つの種類に当たらない問いなら問わずに進めると示す
3. 同じ turn で 2 回続けて止めた後は放す。累計ではなく、進みの無い繰り返しで数える。先の兄弟 cna-3 が transcript.py に入れた関数に、今出そうとする理由の本文を渡し、最後の人の発言より後の `Stop hook feedback` の行のうち、その本文を含む行が続けて 2 以上なら止めない（問いの行を書き直せば本文が変わるので、また当てる）。transcript が読めない・時間の上限を過ぎた（transcript.Overdue）ときは止めない
4. 対象のセッションは、このセッションの記録のファイル（sessions/<id>.json）が在ることで決める。init は、CLAUDE_CODE_SESSION_ID があれば、記録のファイルが無いときに空の並びで作るだけで、spec は記録に足さない（無いときは作らず、init は止めない）。approve・adopt・resume は今のとおり記録に足す。release は空の並びでもファイルを残すので、block・done の後のセッションも対象に入る
5. stop.py の decide の中の順は、既存の止める理由（自走中の spec の判定と、行列の要求〔lineup_demand〕）→ cna-3 の目的の spec の残りの子の求め（goal_demand）→ cna-5 の問いの形の検査（ほかに止める理由が無いときだけ、最後に当てる）とする。
6. SessionStart の相談役の規則と commands/spec.md の問いの書き方に、この 3 行の形（`問いの種類:`・`背景:`・`推奨:`）と、問いの行は 1 つだけと書く。spec を承認するかの問い（草案・spec を示して OK を求める問い）は、目的と要件を決める・変える問いなので「目的を変える決定」に当たると書き、session_start.py:32 の (c) の文も、spec の承認を求める問いが (c) に当たると合わせて直す
7. SessionStart の相談役の規則（session_start.py の ADVISE）の 2 段の相談の文に、相談役と検証役の両方の起動の prompt に、行の先頭が `spec のディレクトリ: <承認する spec のディレクトリ>` の行を 1 本書く、と足す（先の兄弟 cna-3 が commands/autopilot.md に入れた文と同じ決め）

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | Stop hook が最後の文の問いの行と 3 つの行を数え、足りなければ書き直しを求める | 一部（背景が十分かは判定しない） |
- 緩めた案: R1（形の検査をやめ、規則の文だけにする。得るもの: Stop hook が増えず、問いのたびに止まる費用が無い。失うもの: 今と同じく文が守られず、文脈の無い問いと戻せる作業の確認が残る）

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時のセッションの記録と transcript で、最後の文が (1) 3 行つきの問い (2) 行の無い問い (3) `？` が 2 行 (4) 問いの無い報告 (5) コードブロック・`>` の引用・表の行にだけ `？` で終わる行がある報告 の 5 通りで Stop hook を回す。(2) は、同じ理由の押し返しの行を 0・1・2 行置いて回す。init だけをした壁打ち中のセッション、spec を block した後のセッション（記録の並びが空）、記録のファイルの無いセッションでも (2) を回す | (1)(4)(5) は止めない。(2)(3) は書き直しを求める文で止める。同じ理由の押し返しが続けて 2 行ある (2) は放す。壁打ち中のセッションと block の後のセッションの (2) は止める。記録のファイルの無いセッションの (2) は止めない |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-cut-needless-approvals
- 親の要件: R8
- 依る spec: 2026-12-01-cna-3-advisor-no-and-goal-stop
- 想定する脅威: Stop hook が問いの形で止め続け、turn が終わらず費用を使う（同じ理由の本文の押し返しが続けて 2 回になったら放す。transcript が読めないときも放す）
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
