# ADR: 実装の済んだ spec の承認し直しでは、承認の時点の HEAD を残し、dispatch・handoff なしで評価役に確かめ直させる

- 日付: 2026-12-05
- 状態: Accepted
- spec: docs/specs/2026-12-05-reapproval-recheck

## Context
記録の形のずれで blocked になった spec を、spec の文を直して承認し直すと、承認し直しは前の巡の dispatch と handoff を history に移す。持ち越し（docs/adr/2026-11-28-reapproval-carry-dispatch.md）は、最後の handoff の tip と今の HEAD で spec の置き場の外が同じときだけ働く。ほかの spec のマージで HEAD が進んでいると持ち越さず、この巡には dispatch が無い。review の記録と評価役の起動は「最後の dispatch を今の HEAD で handoff が閉じた」ことを求め、handoff は dispatch を求め、dispatch の後の handoff は commit が増えたことを求める。実装の済んだ spec には足す commit が無いので、中身の無い commit を作らない限り done に届かない（別の repo で 4 本が blocked のまま。手元の再現: `test_carry.py` の準備で、外のファイルを変えてから承認し直すと、review は rc 1「最後の dispatch を、今の HEAD で overnight.py handoff が閉じていない」、check は「最後のレビューが記録されていない」）。

## 選択肢
1. 承認し直しで、前の巡の最後の dispatch を handoff が閉じていて、dispatch を持ち越さず、tasks.md が全部 [x] なら、承認の時点の HEAD を `recheck` に残す。この巡に dispatch が無く、spec の置き場の外が承認の時点と同じ間は、review_gate が handoff なしで受ける: 得るもの: 新しい commit なしで評価役・review・check・done に届く。承認の後に main がコードを書けば外が変わって止まるので、handoff の守り（実装役の報告を信じない・main は書かない）は弱めない。失うもの: state.json の鍵が 1 つと、review_gate の分岐が 1 つ増える
2. 持ち越しの条件を「最後の handoff の tip が今の HEAD の祖先」に緩める: 得るもの: 鍵を足さない。失うもの: 持ち越した後の handoff は、閉じた tip の後に変わったファイルを、統合先の ref から見分けられないと拒む（after_close_errors）。HEAD を進めたのが既定のブランチそのもののときは見分けられず、やはり止まる
3. handoff に「commit なしで閉じる」口を足す: 得るもの: 今の review_gate を変えない。失うもの: handoff の「commit が増えたか」の検査に抜け道ができ、実装役の「commit した」を信じない目的を弱める（2026-11-28 の ADR が退けた案 2 と同じ）

## Decision
1 を選ぶ。確かめ直しの巡は、承認のときに機械が条件を見て決め、main の申告では開かない。この巡に dispatch を打ったら（評価役の high の直しなど）、今までどおり dispatch・handoff の道に戻る。

- 直し方: 設計を変える
- 退けた: 要らなくする（review_gate の handoff の要求を外すと、main が書いたコードを実装役を通さずに評価役へ渡せる）
- 退けた: 入力の約束を変える（承認し直しの前に空の commit を作らせるのは、記録のごまかしで、利用者が退けた）
- 価値観で退けた: handoff に commit なしで閉じる口を足す（実装役の報告を信じない守りを弱める。依頼の「今の守りは弱めない」）

## Consequences
- 実装もマージも済んだ spec は、承認し直しの後に評価役から始め、新しい commit なしで done まで届く
- 承認の後に spec の置き場の外を変えたら（rebase で統合先を取り込んだ場合も）、確かめ直しの巡は閉じ、dispatch から進むか承認し直す
- 承認の前（blocked の間）に main が書いた commit は見分けない。評価役が今の HEAD の全体を確かめる
