# 待ち・デプロイ・Stop hook の読み手が返す誤った件数・案内・失敗を直す

- ADR: docs/adr/2026-12-01-batch-wait-readers.md

## 目的
人の発言:「目的の spec でまとめて」「OK、承認」（目的の spec 2026-12-01-open-issues-batch の承認）。親の R1〜R4（#199・#44・#42・#70）を受け持つ。

夜の自走の待ち・デプロイ・Stop hook の読み手が、qa.md のコメントの中の行を数える、待つデプロイが無いのにデプロイを待たせる、CI の未報告を失敗にする、読めない待ちの記録の行を agent に消させる。できあがったら、この 4 つの形で夜の自走が誤って止まったり誤った操作に導かれたりしなくなる。

## 要件
- R1: qa.md の表の後の複数行のコメント（`<!--` から `-->` まで）の中に結果の行があるとき、デプロイ後の要件の失敗（作り直しが尽きたか、マージ後の予算を過ぎたか）の判定は、コメントの中の行を数えず、コメントの外の行だけで決める。
- R2: `- デプロイの起動: なし（マージした commit で QA）` の spec で、段がデプロイ後の要件の証拠が足りないとき、check の ERROR の文は、マージの記録が無いなら「マージの記録が無い」、証拠がマージの記録より前なら「マージの前のもの」と言い、デプロイを待つよう案内しない。起動がそれ以外の spec の文は今のまま。
- R3: `overnight.py await <dir> --kind ci --pr <n>` で、CI がまだ何も報告していないとき（PR を作った直後）、await は CI の失敗にせず、run がまだ無いものとして上限の時間まで待ち続ける。上限を過ぎたら今までどおり timeout（exit 2）で返す。exit 0・1・2・3 の意味は変えない。
- R4: awaits.jsonl に読めない行があって Stop hook が止めるとき、止める文は、spec のディレクトリ名と、ファイル名と行番号（絶対パスを含めない）と、「行を消さずに `autopilot.py block` で人に戻す」を出し、「直して続ける」とは言わない。`autopilot.py block` が本番の良くないことを理由に断る spec（範囲が「マージ・デプロイ・QA まで」でデプロイ後の要件がある spec。マージの前も含む）では、先に戻すか `--no-rollback` に戻せない理由を書く案内も含める。見回り役（watch.py）が読む判定も同じ文になる。awaits.jsonl 以外の読めないものの文は今のまま。

## 非目標
- 読み手ごとに散った規則（qa.md のコメントの外し方、起点の言い方）を 1 つのモジュールに寄せること
- awaits.jsonl の読めない行を自動で直すこと
- await に新しい結果と exit のコードを足すこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/deploy.py:493-507（stage_failures）
- 変える: plugins/spec-autopilot/scripts/deploy.py:333-344（stage_errors）
- 変える: plugins/spec-autopilot/scripts/deploy.py:570-593（UnreadableAwaits、_awaits）
  - メモ: 例外の文に絶対パスが入っているだけなので、ファイル名と行番号を属性で取り出せるようにする（R4）。str(e) の文は変えない（朝の報告と production_errors が読む）
- 変える: plugins/spec-autopilot/scripts/stages.py:435-476（_deployed_error、check）
- 変える: plugins/spec-autopilot/scripts/overnight.py:105-141（gh_json、poll）
- 変える: plugins/spec-autopilot/hooks/stop.py:60-72（judge）
- 変える: plugins/spec-autopilot/tests/test_lower_modules_equivalence.py（全体）
  - メモ: 343・366・369・370 行が stages.check の今の文を固定している。起動が「なし」の入力は無いので、新しい引数の既定値で今の期待が変わらないことを守る（足すなら「なし」の case を足す。R2）
- 変える: plugins/spec-autopilot/tests/test_overnight.py（全体）
  - メモ: 偽の gh（FAKE_GH）が stderr を出せるようにする（R3）
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:479
  - メモ: stage_failures を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:466
  - メモ: production_errors が UnreadableAwaits の str(e) を文に入れる
- 呼び出し元: plugins/spec-autopilot/scripts/morning.py:22
  - メモ: 朝の報告が UnreadableAwaits の str(e) を読む（179 行の通知も）
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:164
  - メモ: stop.judge を書き込まずに呼ぶ（R4 の文が見回り役の報告にも出る）
- 手本: plugins/spec-autopilot/scripts/after.py:15（COMMENT_BLOCK で外してから読む。R1）
- 手本: plugins/spec-autopilot/scripts/deploy.py:250-255（qa_origins。起動が「なし」の見分け方。R2）
- 同じ入力: COMMENT_BLOCK、no_deploy、UnreadableAwaits
  - メモ: qa.md・awaits.jsonl・gh pr checks の出力
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_lower_modules_equivalence.py plugins/spec-autopilot/tests/test_deploy_equivalence.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: 全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 読めない待ちの記録では止める側に倒れ、block --no-rollback で人に戻せる: plugins/spec-autopilot/tests/test_overnight.py:1276
- CI の失敗は exit 1 で返す: plugins/spec-autopilot/tests/test_overnight.py
- デプロイの起動が自動・コマンドの spec の check の文: plugins/spec-autopilot/tests/test_lower_modules_equivalence.py
  - メモ: 起動が「なし」でない入力の期待は変えない
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 4 つの Issue が挙げた形は消える。awaits.jsonl の読めない行そのものは、人が直すか消すまで残る
- 運用: 夜の自走で main が Stop hook・check・await の出力に従って進める。人は朝の報告で block の理由を読む
  - 人の発言: 「目的の spec でまとめて」
- 普通のやり方: なし（spec-autopilot に固有の読み手の直しで、外に同じ種類のものが無い）
- 過去: #199・#44・#42・#70 を直す PR・spec は無い（目的の spec の着手の前に gh と git grep で確かめた）
  - メモ: 親の spec の `- 過去:` の行
- 前提: deploy.stage_failures は qa.md をコメントを外さずに行に割る
  - path: plugins/spec-autopilot/scripts/deploy.py:500
- 前提: デプロイの起動が「なし」の spec の QA の起点は最後のマージの記録で、stages._deployed_error の文はデプロイを前提にしている
  - path: plugins/spec-autopilot/scripts/deploy.py:250-255（qa_origins）、plugins/spec-autopilot/scripts/stages.py:439（デプロイを確かめた記録が無い）、plugins/spec-autopilot/scripts/stages.py:443（デプロイの前のもの）
- 前提: await の ci は gh pr checks の出力を JSON で読めないと RuntimeError を上げ、それを error として返し、run が 0 本なら待ち続ける
  - path: plugins/spec-autopilot/scripts/overnight.py:105-110（gh_json）、plugins/spec-autopilot/scripts/overnight.py:183-198（all_passed・await_round）
- 前提: `gh pr checks <n> --json name,bucket,link` は、PR の checks がまだ 1 本も報告されていないと、stderr に `no checks reported on the '<branch>' branch` を出して exit 1 で終わる
  - URL: https://github.com/yamaguchi-tk/spec-autopilot/issues/42
  - メモ: 夜の自走の中で実際に観測した出力。読み取りだけで再現できる checks の無い PR は手元に無い
- 前提: Stop hook の judge は、読めないものをすべて「直して続ける」の 1 文で返す。UnreadableAwaits は属性を持たず、文の中に awaits.jsonl の絶対パスと行番号が入っているだけ
  - path: plugins/spec-autopilot/hooks/stop.py:72、plugins/spec-autopilot/scripts/deploy.py:570-593
- 前提: judge_building の先頭の budget_view が待ちの記録を読むので、読めない行があると、check（stop.py:90）や予算の 2 倍の枝（stop.py:80）より先に UnreadableAwaits が上がり、judge の except に届く。production_errors は自分で受けて文にする
  - path: plugins/spec-autopilot/hooks/stop.py:74-95、plugins/spec-autopilot/scripts/deploy.py:619-622、plugins/spec-autopilot/scripts/deploy.py:464-469
- 前提: 範囲が「マージ・デプロイ・QA まで」でデプロイ後の要件がある spec では、待ちの記録が読めないと production_errors が本番を良くないとし、マージの前でも block に `--no-rollback` を求める
  - path: plugins/spec-autopilot/scripts/deploy.py:424-441、plugins/spec-autopilot/scripts/deploy.py:464-469
- 前提: 偽の gh（FAKE_GH）は stdout と終了コードだけを返し、stderr を出せない
  - path: plugins/spec-autopilot/tests/test_overnight.py:19-36
- 前提: 本番が良くないとき、`autopilot.py block` は `--no-rollback` の理由が無いと断る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1162-1163

## 作り方
この spec の ADR のとおり、各 Issue をその読み手の中だけで直す。

- R1: stage_failures で qa.md の本文に COMMENT_BLOCK.sub をかけてから行に割る
- R2: stage_errors が no_deploy の真偽を stages.check に渡し、_deployed_error が起点の種類で文を分ける
- R3: poll の ci で、gh の終了の文に `no checks reported` があれば、run がまだ 0 本として空の一覧を返す（ほかの読めない出力は今までどおり error）
- R4: UnreadableAwaits にファイル名と行番号を持たせ、judge の except でそれを分けて文を作る。本番が良くないかは deploy.production_errors で見る。except の中の production_errors が別の例外を上げたときは、今までどおり止める文を返し、握りつぶして通さない

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | stage_failures で qa.md の本文に COMMENT_BLOCK.sub をかけてから行に割る | 全部 |
| R2 | stage_errors が no_deploy を stages.check に渡し、_deployed_error が起点の種類で文を分ける | 全部 |
| R3 | poll の ci で、gh の終了の文に `no checks reported` があれば空の一覧を返す | 全部 |
| R4 | UnreadableAwaits にファイル名と行番号を持たせ、judge の except で分けて文を作る | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | qa.md の表に `\| R1 \| fail \|` とコメントの中の `\| R1 \| pass \|` を持つ spec で stage_failures を呼ぶテスト。コメントの中だけに fail がある形も | コメントの外の結果だけで決まる |
| R2 | 手元で実物 | 起動が「なし」の spec で、マージの記録の無い check と、マージの記録より前の証拠の check を打つテスト。起動が自動の spec も同じ形で | なしでは「マージ」の文で、「デプロイ」を待つ語を含まない。自動では今の文 |
| R3 | 代役 | stderr を出せるようにした偽の gh が、Issue 42 で観測した `no checks reported` の stderr と exit 1 を返し、次に通る checks を返す形で await を回すテスト。ずっと未報告の形も | 前者は exit 0、後者は timeout の exit 2。CI の失敗は exit 1 のまま |
| R4 | 手元で実物 | awaits.jsonl に切れた行を足した building の spec で、範囲が「マージまで」の spec と、「マージ・デプロイ・QA まで」でデプロイ後の要件がある spec のマージの前とマージの後の 3 つに、Stop hook と watch.py の判定を回すテスト | 文にファイル名と行番号と block の案内があり、後の 2 つは `--no-rollback` の案内（マージの後は先にロールバックする案内も）がある。絶対パスと「直して続ける」が無い |

- 目的の確かめ: R4
- 代役の理由: R3（checks がまだ報告されていない PR は、PR を作った直後の数秒しか無く、読み取りだけでは作れない。gh の出力は Issue 42 の観測をそのまま使う）

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-open-issues-batch
- 親の要件: R1、R2、R3、R4
- 着手の順: 親の spec が決める（人の発言「優先度が高いものを先に」。夜の自走を誤って止めるこの子を最初にする）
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
