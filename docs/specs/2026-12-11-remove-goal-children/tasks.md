# タスク

- [x] T1: 変える前の行数（goal.py・goal 専用テスト・scripts と hooks の goal の参照の件数）を wc と grep で測り、記録する [R6]
  - メモ: 前提の「約 2,700 行」と合うかを確かめる
  - 測定（変える前。`.claude/.../scratchpad` の measure.sh と同じ wc -l と grep -i goal）: goal.py 426 行、goal 専用テスト（test_goal*.py・test_handoff_memo.py）2,114 行、scripts と hooks の goal を含む行 103、それ以外のテストの goal を含む行 106。goal.py + 専用テスト = 2,540 行で、前提の約 2,700 行（ほかの本体の変更を含む）と同じ桁
- [x] T2: test_goal.py の依る spec の --queue の門のテストを test_consent.py に移し、通ることを確かめる [R6]
- [x] T3: goal.py・goal 専用テストを消し、autopilot.py・stop.py・lineup.py・light.py・consent.py・preflight.py・advisor_approval.py・state.py・outside.py・protected-paths から goal・子の経路を外し、goal の補助関数を import するテストを直す。R1〜R5 を確かめるテストを足す（先に足して落ちることを確かめる） [R1, R2, R3, R4, R5, R6]
  - メモ: 既存のテストは、goal・子のテストを消すほかは書き換えて通さない。1 本目の PR に入る commit にする
- [x] T4: README・references・agents・session_start.py・user_prompt.py の目的の spec・子の spec・--goal・親 spec・親の要件を手順として名指しする文を消すか直す [R7]
  - メモ: 2 本目の PR に入る commit にする（T3 の commit と混ぜない）
- [x] T5: 変えた後の行数と goal の参照の件数を同じコマンドで測り、前と並べる [R6]
  - 測定（変えた後。T1 と同じ measure.sh）: goal.py 426 → 0 行、goal 専用テスト 2,114 → 0 行、scripts と hooks の goal を含む行 103 → 0、それ以外のテストの goal を含む行 106 → 14（足した test_remove_goal_children.py の 12 と、等価性・import 層のテストの各 1）。scripts・hooks・tests・文書の差分（f954b079 から）は 56 ファイル、+204 -2,991 行
- [x] T6: 評価役の low 2 件を直す（autopilot.py:1244 の「子のブランチの外」を「この spec のブランチの外」に、test_consent.py:252・test_lineup.py:588-589 の消した「目的の spec の求め・子の承認」の記述を外す。テストの中身は変えない） [R7]
