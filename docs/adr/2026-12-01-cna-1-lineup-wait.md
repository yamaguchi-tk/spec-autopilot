# ADR: 依る spec の block と載せ替えの失敗で、後の spec を block にせず待たせる

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-cna-1-lineup-wait

## Context

親の spec（docs/specs/2026-12-01-cut-needless-approvals）の R1・R2 を受け持つ子。親の分析では、人が中身を変えていない spec を承認し直した例が 5 件以上あり、その原因の一つが、依る spec の block の連鎖と載せ替えの失敗だった（Issue #208 の 3）。

- `lineup.py next`（scripts/lineup.py:204-240）は、依る spec が block のときと、依る spec を名前で 1 本に引けないときに、後の spec を `block`（scripts/lineup.py:50-64）にする。block は runs.jsonl に行を足し、spec は承認し直さないと戻らない
- 依る spec が人を待つ（wait）間は、後の spec を block にせず queued のまま飛ばしている（scripts/lineup.py:228-229、tests/test_lineup.py:177）。待つ形の手本は既にある
- `put_on`（scripts/lineup.py:82-101）は、作業ツリーに commit していない変更があるまま `git rebase` を打つ。追跡済みのファイルの変更があると、git は `cannot rebase: You have unstaged changes` で止まり、block になる。子は親と同じ worktree に置くので、着手のたびに spec の置き場（docs/specs の下）の state.json が変わっている
- 未追跡のファイルは、載せ替え先と同じパスでなければ rebase を塞がない。同じパスなら git は `untracked working tree files would be overwritten by checkout` で止まる（一時 repo で確かめた）

## 選択肢

1. 依る spec の block と「1 本に引けない」を、block でなく待ち（queued のまま、理由を state.json に 1 回書く）にし、startable で着手できないと数える。載せ替えの前に、追跡済みのファイルの変更が docs/specs の下だけなら 1 つの commit にしてから rebase する
   - 得るもの: 依る spec が戻れば、人も相談役も無しに後の spec に着手する。spec の置き場の変更で載せ替えが止まらない
   - 失うもの: lineup の cmd_next・startable・put_on と、status・朝の報告に手が入る。戻らない待ち（名前の誤りなど）は block ではなく待ちとして残るので、人は status と朝の報告で読む
2. block のまま、依る spec が done になったら後の spec の block を自動で解く
   - 得るもの: 待ちの状態を新しく作らない
   - 失うもの: block の行が runs.jsonl に積まれ、朝の報告に block として出続ける。block を解く経路を別に作ることになり、承認の門の例外が増える
3. 手順書に「依る spec の block の後は、後の spec を承認し直さずに approve し直す」と書く
   - 得るもの: コードを変えない
   - 失うもの: approve は人か相談役の記録を求めるので、承認し直しは減らない

## Decision

1 を選ぶ。待つ形は wait の依る spec で既に使っている（scripts/lineup.py:228-229）ので、block と「1 本に引けない」もそこに寄せる（目的の「無駄な承認を減らす」）。

- 直し方: 設計を変える
- 退けた: 要らなくする（既存の相談役 2 段の承認し直し〔PR 85〕は block の後に spec を直して相談役に聞く道で、依る spec の block・載せ替えの失敗のように spec に直す所の無い block を人なしに戻せない。wait の依る spec を飛ばす既存の分岐〔scripts/lineup.py:228-229〕も、block の依る spec では startable が着手できると数えるので通らない。既存の機能では目的に届かない）
- 退けた: 入力の約束を変える（着手の block は lineup.py が自分で作るので、spec や理由の書き方の約束では減らない）
- 価値観で退けた: 載せ替えに `git rebase --autostash` を使う（この repo の worktree は stash の積み場を共有し、ほかのセッションの stash と混ざる。戻しが衝突しても rebase は終了コード 0 で終わり、失敗を見落とす）
- 価値観で退けた: 未追跡のファイルも commit に含める（同じ worktree に置いたほかの子の spec の置き場が、後の spec のブランチの commit に混ざる。未追跡のファイルは、同じパスでなければ rebase を塞がない）
- 価値観で退けた: 依る spec が done になったら後の spec の block を自動で解く（block の行が積まれ続け、承認の門の例外が増える）

## Consequences

- 依る spec の block を待つ spec は、block として朝の報告に積まれなくなる。待つ理由は state.json に 1 回だけ残り、status とその spec の朝の報告に出る
- 対のファイルか依る spec の state.json が読めない・消えたときは、今のとおり block にする
- 載せ替えのときに、docs/specs の下の追跡済みの変更が 1 つの commit になって後の spec のブランチに残る。未追跡のファイルは commit せず、載せ替え先と同じパスなら今のとおり載せ替えられないとして block にする
- この commit には、ほかの spec の state.json の追跡済みの変更も入る（docs/specs の下を 1 つにまとめるため）
