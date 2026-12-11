# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: scripts/ruler.py を新しく作り、物差しの節の読み取りと lint の ERROR、`autopilot.py lock` を足す。lint に通す既存のテストの fixture に物差しの節を足す [R1, R2, R3, R4]
  - メモ: テストは spec の「## 物差し」のテストの名前のとおり plugins/spec-autopilot/tests/test_ruler.py に書く。autopilot.py には呼び出しの数行だけを足す（1500 行の目安）。test_import_layers.py の import の数を直す
- [x] T2: handoff と check に、守るファイルの差分・lock の有無・受入テストの実行と green・逃げ道の形を足し、節の無い spec は今のまま通す [R5, R6, R7, R8, R9, R10]
  - メモ: 前提: lock は今の spec.md の節を読めばよく、承認との照合は check に任せられる → 崩れた（ruler.py:196 の `prev and` で最初の lock が承認していない節を記録し、戻した後に抜けられない。評価役の再現 test_R5_first_lock_of_unapproved_section）
  - メモ: 作り直し: lock は最初の lock でも spec.md が承認の時点と違えば断る（docs/adr/2026-12-12-ruler-lock-approved-only.md）。test_lock_refuses_passing_command は節を変えた後に承認し直す手順を足し、期待する ERROR は変えない。autopilot.py:50 の import の注記に building を足す（low）
- [x] T3: templates/spec.md・references/stages/c-build.md・references/stages/light.md・実装役の 4 つの定義・評価役の 3 つの定義を直し、tests/context-budget.json の上限を合わせる [R11, R12]
