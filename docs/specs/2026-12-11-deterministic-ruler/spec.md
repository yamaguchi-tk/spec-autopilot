# 物差し（受入テストと守るファイル）を決定論で守る

- ADR: docs/adr/2026-12-11-deterministic-ruler.md

## 目的
人の発言は「案 A で進める」。案 A は、ハーネスの調査（Anthropic・OpenAI のハーネスの記事、pstack、meta-lang、TanStack Oracles、価格.com の DODAI）から、出口の物差しを作る者の外に置き、決定論で守り、工程を減らす方向に寄せる案である。今の autopilot は、受入テストが実装の前に落ちることと、テストを弱めないこと（期待値の書き換え・skip・lint の抑止）を、実装役と評価役（LLM）への指示でしか守っていない。check はテストを回さず、評価役の後にテストだけを変えても評価し直さずに通る（plugins/spec-autopilot/scripts/stages.py の only_tests_and_docs）。できあがると、承認で決めた要件ごとの受入テストと守るファイルが、実装役に書き換えられず、check が自分で回した結果だけで通るかが決まる。あわせて、物差しが決定論で代わる評価役（LLM）の作業（テストを弱めた跡を diff から探すことと、受入テストを回し直すこと）を外し、実行中の LLM の工程を減らす（人の発言「足して承認」）。物差しでは置き換わらない工程（評価役がテストの中身を要件に照らして読むこと、評価役の梯子、人に出す返事の前の反証探し役、照合役）は、外す根拠が別に要るので、この spec では外さない。

## 要件
- R1: spec.md に `## 物差し` の節が無いか、要件の節の R<n> に対応する `- R<n>:` の行が節に無いか、コマンドの行があるのに `- 守る:` の glob が 1 つも無いとき、`autopilot.py lint` は ERROR を出して rc 1 で終わる。
- R2: building の spec で `autopilot.py lock <dir>` を打ち、`（前から通る）` の印の無い受入テストのコマンドのどれかが HEAD で終了コード 0 を返したとき、どれかのコマンドが起動できないか 540 秒で終わらないとき、または `- 守る:` の glob のどれかに当たるファイルが 1 つも無いとき、lock は要件の番号とコマンド（または glob）と理由を ERROR に出して rc 1 で終わり、何も記録しない。
- R3: building の spec で `autopilot.py lock <dir>` を打ち、印の無いコマンドが全部起動して 540 秒の中で 0 以外の終了コードで終わり、どの glob にもファイルが当たり、`- 守る:` の glob に当たるファイルに commit していない変更が無いとき、lock は rc 0 で終わり、その時点の守るファイルの中身とコマンドを、後の handoff と check が突き合わせられる形で記録する。
- R4: lock の後、承認し直しを挟まずにもう一度 `autopilot.py lock <dir>` を打ったとき、lock は「物差しを変えるには spec を直して承認し直す」と ERROR を出して rc 1 で終わり、記録を変えない。最後の lock の後に承認し直した spec の lock は、前の lock に無かったコマンドだけを HEAD で落ちるか確かめ、守るファイルの中身とコマンドを記録し直す（受入テストの誤りは、承認し直しの後の lock で直せる）。
- R5: lock の後に `- 守る:` の glob に当たるファイルが変わる・増える・消えたとき、`overnight.py handoff` は、そのパスと戻し方（`git checkout <lock の sha> -- <path>` か `git rm`）を ERROR に出して rc 1 で終わり、`autopilot.py check` は物差しの ERROR だけを返して、ほかの合否を出さない。
- R6: `autopilot.py check <dir>` か `autopilot.py done <dir>` を打ったとき、autopilot.py は受入テストのコマンドを全部 HEAD で回し、0 以外で終わったコマンドごとに要件の番号・コマンド・終了コード・出力の最後の 20 行を ERROR に出し、起動できないか 540 秒で終わらないコマンドはその理由を ERROR に出す。回す前後で HEAD か commit していない tracked の変更が違えば、通ったことを記録しない。全部 0 で終わったら、その HEAD で通ったことを記録する。
- R7: Stop hook と `overnight.py ready` が check を呼ぶとき、check は受入テストを回さず、今の HEAD で全部が通った記録が無ければ「`autopilot.py check <dir>` を打つ」と ERROR に出す。
- R8: 受入テストのコマンドがある spec で `ruler` が無いまま check を打ったとき、check は「受入テストを commit してから `autopilot.py lock <dir>` を打つ」と ERROR に出す。
- R9: この spec が変えたファイル（docs/specs・docs/adr の下と、取り込んだ既定のブランチだけが変えたファイルを除く）のどれかで、次の文字列の件数が init の時点の commit より増え、そのファイルが `- 逃げ道の許可:` の glob に当たらないとき、check はパス・増えた文字列・その行の番号・直し方（外すか、spec の `- 逃げ道の許可:` に書いて承認を受ける）を ERROR に出す。文字列: `pytest.mark.skip`・`pytest.mark.xfail`・`pytest.skip(`・`unittest.skip`・`.skip(`・`.only(`・`xit(`・`xdescribe(`・`@ts-ignore`・`@ts-expect-error`・`@ts-nocheck`・`eslint-disable`・`# type: ignore`・`# noqa`・`#[allow(`・`//nolint`。
- R10: `## 物差し` の節が無い spec（この版より前に承認した spec）の check・handoff を打ったとき、autopilot.py と overnight.py は R5〜R9 の検査をせず、今と同じ結果を返す。
- R12: 物差しの節がある spec を評価役（agents/autopilot-reviewer.md・autopilot-reviewer-xhigh.md・autopilot-reviewer-fable.md）が確かめるとき、評価役は受入テストのコマンドがある要件のそのコマンドを回し直さず（check が回した結果を使う）、差分からテストを弱めた跡（assert の削除・緩和、skip の追加）を探す作業をしない。受入テストの中身が要件の値と境界を確かめているかを読むことと、コマンドの無い要件の確かめは今のまま行う。物差しの節の無い spec では今のまま行う。
- R11: plugin の雛形と手順を読むとき、templates/spec.md に `## 物差し` の節の書き方と、守る glob が受入テストのファイルを覆うことを承認で読む旨と、`# noqa` などを足す見込みのファイルを `- 逃げ道の許可:` に先に書く旨があり、references/stages/c-build.md と references/stages/light.md に、受入テストのコマンドがある spec では T1 を受入テストだけのタスクにし、handoff の後に main が `autopilot.py lock` を打ってから次のタスクを dispatch する手順があり、agents/autopilot-implementer*.md に、受入テストのタスクでは実装を書かずにテストだけを commit する文がある。

## 非目標
- 物差しでは置き換わらない工程（評価役がテストの中身を読むこと・評価役の梯子・反証探し役・照合役・相談役 2 段・手順の md）を外すこと（外す根拠が別に要る）
- tier（被害の大きさで必須の検査を切り替える段）。重さは spec ごとの受入テストの中身で変わるので、今は段を作らない
- PreToolUse の hook で、実装役による守るファイルの編集をその場で止めること（handoff と check が毎回止める。hook の入力で実装役を見分けることに頼らない）
- 独立したモデルとの比較・生成した入力・mutation・形式検証（TanStack Oracles・Quint・Lean の手法）
- state.json・spec.md を agent が意図して書き換えることへの対策

## 影響範囲
- 新規: plugins/spec-autopilot/scripts/ruler.py
- 新規: plugins/spec-autopilot/tests/test_ruler.py
- 変える: plugins/spec-autopilot/scripts/autopilot.py:560-597（lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:682-704（check）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1103-1108（cmd_check）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1111-1114（cmd_done）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1408-1460（main）
- 変える: plugins/spec-autopilot/scripts/overnight.py:572-609（cmd_handoff）
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
- 変える: plugins/spec-autopilot/references/stages/c-build.md（全体）
- 変える: plugins/spec-autopilot/references/stages/light.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-implementer.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-implementer-opus.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-implementer-opus-xhigh.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-implementer-fable.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-xhigh.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-fable.md（全体）
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:168-169（test_autopilot_imports_twenty_two_scripts_modules）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
- 変える: plugins/spec-autopilot/tests/test_overnight.py（全体）
- 変える: plugins/spec-autopilot/tests/test_light.py（全体）
- 変える: plugins/spec-autopilot/tests/test_rollback.py（全体）
  - メモ: lint に通す fixture の spec に物差しの節を足す。ほかに lint で落ちる fixture があれば同じく足す
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:118
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:728
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1226
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:59
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:174
- 別の実装: なし
- 手本: plugins/spec-autopilot/scripts/regression.py:53-72（execute。shlex で分けて shell を通さず、上限の時間で止める）
- 同じ入力: なし
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_qa_evidence.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_init_models.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_ruler.py -q -n auto`

## 変えない挙動
- 物差しの節が無い spec の check と handoff の結果: plugins/spec-autopilot/tests/test_autopilot.py と plugins/spec-autopilot/tests/test_overnight.py の既存のテスト
- handoff が spec の `- 回帰テスト:` を回して記録だけを残すこと: plugins/spec-autopilot/tests/test_overnight.py の regression のテスト
- spec.md が承認の後に変わったら check が止めること: plugins/spec-autopilot/tests/test_autopilot.py の spec_sha256 のテスト

## 前提
- 目的に届く: 受入テストを先に落ちる形で固め、実装役が書き換えず、check が自分で回して通すことまでは決定論で守る。承認の時点ではテストはまだ無く、承認が読めるのはコマンドの名前と守る glob だけになる。受入テストの中身が要件を正しく確かめているかは、T1 を書く実装役と、それを読む評価役（LLM）に残る。state.json の書き換えは防がない
- 運用: 版を上げた後、main が /autopilot の C の段で T1 の受入テストのタスクと lock を回す。人は spec の承認で物差しの節を読む
  - 人の発言: 「案 A で進める」
- 普通のやり方: meta-lang は守るファイルを glob で書き、SHA-256 で固定し、変わったらほかの検査を回さずに失敗させ、追加行だけの抑止の形を禁じる。TanStack Oracles は期待値を変える前に診断を求め、人が規則の変更を承認する（出典: https://github.com/karamage/meta-lang 、https://tanstack.com/oracles/latest/docs/overview ）
- 過去: 評価役がテストを弱めた跡を見る規則と、bug-fix の playbook の「落ちる再現を先に commit する」は指示としてある（agents/autopilot-reviewer.md と references/playbooks/bug-fix.md を読んで確かめた）。check はテストを回さず、handoff の回帰テストは記録だけ（docs/adr/2026-12-02-faster-runs-regression-record.md）
- 前提: check はテストを回さず、証拠のファイルにテストの名前があるかだけを見る
  - path: plugins/spec-autopilot/scripts/autopilot.py:682-704（check）
  - path: plugins/spec-autopilot/scripts/autopilot.py:798（evidence_problem）
- 前提: handoff の回帰テストは記録するだけで、判定と終了コードを変えない
  - path: plugins/spec-autopilot/scripts/regression.py:4
- 前提: マージの前の ready は、評価役の後にテスト・文書だけが変わった PR を評価し直さずに通し、そのあと check を stage pr で呼ぶ
  - path: plugins/spec-autopilot/scripts/overnight.py:714-728（cmd_ready）
- 前提: lint は approve・軽量フローの approve・lineup.py next から呼ばれ、ERROR なら承認と着手を止める。R1 の後は、承認の前と queued の spec はどれも物差しの節が要り、承認済みの spec は R10 で今のまま通る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1064（cmd_approve）
  - path: plugins/spec-autopilot/scripts/light.py:59
  - path: plugins/spec-autopilot/scripts/lineup.py:174
- 前提: この spec は手元の 0.1.54 が回すので、この spec の物差しの節は読まれず、lock も新しい check も当たらない。節は要件と受入テストの名前の対応として書く
  - path: plugins/spec-autopilot/.claude-plugin/plugin.json:3
- 前提: Stop hook は turn の終わりごとに check を呼ぶので、check がテストを回すと turn の終わりが遅くなる
  - path: plugins/spec-autopilot/hooks/stop.py:118

## 作り方
物差しの読み書きと検査を新しい scripts/ruler.py にまとめ、autopilot.py と overnight.py からは数行で呼ぶ（autopilot.py は 1460 行で、1 ファイル 1500 行の目安に近い）。spec.md に `## 物差し` の節を足し、`- R<n>: \`<コマンド>\``（`（前から通る）` の印を付けられる）か `- R<n>: なし（<理由>）`、`- 守る: <glob>、<glob>`、`- 逃げ道の許可: なし` か `<glob>（<理由>）` を書く。lock は、受入テストのタスクの handoff の後に main が打ち、HEAD でコマンドを回して落ちることを確かめ、守るファイルの sha256 を state.json の `ruler` に書く。コマンドは regression.py の execute で、shlex で分けて shell を通さずに repo の root で 1 本ずつ回す（1 本の上限は 540 秒。execute が終了コード None を返したら、起動できないか時間切れとして扱う）。回す前後の HEAD と tracked の変更を regression.snapshot で比べ、違えば green を書かない。check と done は全コマンドを直列で回すので、main は Bash の timeout を 600000 ms にし、コマンドの数が多い spec では受入テストを 1 本のコマンドにまとめる。lock は、守る glob に当たるファイルに commit していない変更か未追跡のファイルがあれば断り、sha256 は HEAD の blob から取る。lock し直しは、前の lock から中身が変わった守るファイルのパスを出し、前の記録を `ruler` の history に残す。check・done は、spec の置き場の外に commit していない tracked の変更があれば、受入テストを回さず「commit してから打つ」と ERROR にする。受入テストの誤りは、block → 承認し直し → テストを commit → lock → handoff の順で直す（c-build.md に書く）。物差しの節の無い spec の分岐は「節が None か」の 1 か所にし、autopilot.py には呼び出しの数行だけを足す。逃げ道の形の起点は state.json の `start`（handoff と同じ）、変えたファイルは overnight.changed_files で引き、行の番号は HEAD でその文字列を含み起点に無い行にする。逃げ道の形は、変えたファイルごとに init の時点の commit の中身と HEAD の中身で文字列の件数を数えて比べ、取り込んだ既定のブランチだけが変えたファイルは autopilot.main_only で除く。check は、守るファイルの差分 → lock の有無 → 受入テストの結果（CLI の check・done だけ回し、ほかは `green` を読む）→ 逃げ道の形、の順に見る。節の無い spec は今のまま通す。lock は state.json の `ruler` に、HEAD の sha・物差しの節のハッシュ・コマンド・守るファイルごとの sha256 を書く。もう一度の lock は、最後の lock の時刻の後に承認し直しの記録（approved_at）が無ければ断る。lock は、最初の lock でも打ち直しでも、spec.md が承認の時点（state の spec_sha256）と違えば断る（R5 の作り直し。docs/adr/2026-12-12-ruler-lock-approved-only.md）。check の CLI が回して全部通った結果は `ruler` の `green` に HEAD の sha と一緒に残し、Stop hook と ready の check はこの sha と結果だけを読む。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | ruler.py が物差しの節を読み、lint が ERROR を足す。lint に通す既存のテストの fixture に節を足す | 全部 |
| R2 | lock が印の無いコマンドを regression.execute で回し、0・None・当たらない glob なら ERROR で ruler を書かない | 全部 |
| R3 | lock が git ls-files と未追跡のファイルから glob に当たるファイルを集め、sha256 と HEAD を ruler に書く | 全部 |
| R4 | lock が ruler の時刻と approved_at を比べ、承認し直しが無ければ断り、あれば前に無いコマンドだけを回す | 全部 |
| R5 | handoff と check が守るファイルを集め直して ruler と比べ、違いを ERROR にし、check はそこで返す | 全部 |
| R6 | cmd_check と cmd_done が run を真にして check を呼び、コマンドを回して green に残す | 全部 |
| R7 | check の既定は run を偽にし、green の sha と結果だけを読む | 全部 |
| R8 | コマンドがあって ruler が無ければ check が ERROR を足す | 全部 |
| R9 | ruler.py が変えたファイルごとに init と HEAD の文字列の件数を比べる | 全部 |
| R10 | 物差しの節が無ければ ruler の検査を呼ばない | 全部 |
| R11 | 雛形・c-build.md・light.md・実装役の 4 つの定義の文を直す | 全部 |
| R12 | 評価役の 3 つの定義の 2 と 6 の文に、物差しの節がある spec の扱いを書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で、物差しの節を消した spec・行の欠けた spec・守るの無い spec に lint を打つ | どれも rc 1 で、欠けた点を名指しする ERROR |
| R2 | 手元で実物 | 一時の repo で、HEAD で通るコマンド・存在しないコマンド・どのファイルにも当たらない glob をそれぞれ書いた spec に lock を打つ | どれも rc 1 で要件の番号とコマンド（または glob）と理由を出し、state.json に ruler が無い |
| R3 | 手元で実物 | 落ちるテストだけを commit した一時の repo で lock を打つ | rc 0 で、ruler に sha・節のハッシュ・コマンド・ファイルの sha256 がある |
| R4 | 手元で実物 | lock の後にもう一度 lock を打ち、物差しの節に行を足して承認し直してから lock を打つ | 1 回目は rc 1 で ruler が同じ。2 回目は足した行のコマンドだけを回して ruler を書き直す |
| R5 | 手元で実物 | lock の後に守るテストの期待値を書き換えて commit し、handoff と check を打つ | どちらも rc 1 で、パスと戻し方を出し、check はほかの ERROR を出さない |
| R6 | 手元で実物 | 実装を足して commit し、1 本を落としたまま check を打ち、直して check を打つ | 落ちたときは要件の番号・コマンド・終了コード・出力の末尾を出し、直した後は受入テストの ERROR が無く green が HEAD |
| R7 | 手元で実物 | green の後に commit を足し、stop.py に payload を渡す | 受入テストを回さず、check を打つよう求める |
| R8 | 手元で実物 | lock を打たずに check を打つ | lock を打つよう求める ERROR |
| R9 | 手元で実物 | テストに `@pytest.mark.skip` を足して commit し check を打ち、逃げ道の許可にそのファイルを書いた spec でも打ち、init の時点から `# noqa` のある行を書き換えただけの commit でも打つ | 1 本目はパス・文字列・行・直し方の ERROR、2 本目と 3 本目は ERROR が無い |
| R10 | 手元で実物 | 物差しの節の無い承認済みの spec で check と handoff を打ち、この変更の前の版と出力を比べる | 同じ出力 |
| R11 | 手元で実物 | 雛形・c-build.md・light.md・実装役の定義を読む | 節の書き方・T1 と lock の手順・テストだけを commit する文がある |
| R12 | 手元で実物 | 評価役の 3 つの定義を読む | 物差しの節がある spec では受入テストを回し直さず、テストを弱めた跡を探さない文があり、テストの中身を読む文は残っている |

- 目的の確かめ: R5

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_lint_requires_ruler_section -q`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_lock_refuses_passing_command -q`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_lock_records_hashes -q`
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_relock_only_after_reapproval -q`
- R5: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_changed_ruler_stops_handoff_and_check -q`
- R6: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_check_runs_acceptance_commands -q`
- R7: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_stop_hook_reads_green_only -q`
- R8: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_check_requires_lock -q`
- R9: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_escape_hatches -q`
- R10: `python3 -m pytest plugins/spec-autopilot/tests/test_ruler.py::test_spec_without_ruler_unchanged -q`
- R11: なし（文書の文があるかを確かめるテストは書かない〔repo の CLAUDE.md〕。評価役が読んで確かめる）
- R12: なし（同じ）
- 守る: plugins/spec-autopilot/tests/test_ruler.py、.github/workflows/**
- 逃げ道の許可: plugins/spec-autopilot/scripts/autopilot.py（ruler の import の noqa）、plugins/spec-autopilot/scripts/overnight.py（同じ）、plugins/spec-autopilot/scripts/ruler.py（逃げ道の形の一覧を定義する）、plugins/spec-autopilot/tests/test_ruler.py（逃げ道の形を入力にする）

## 制約
- 予算: 240 分
- 大きさ: L
- playbook: feature
- 想定する脅威: 事故と手抜き（実装役が受入テストの期待値を書き換える・skip や lint の抑止を足す・テストを先に落とさずに実装する）。state.json・spec.md・lock を agent が意図して書き換える攻撃は考えない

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
