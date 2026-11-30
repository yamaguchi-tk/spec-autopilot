# ADR: 承認の門は、動いた transcript を session id で引き直し、目的の spec の lint を `--goal` で回す

- 日付: 2026-11-30
- 状態: Accepted
- spec: docs/specs/2026-11-30-approval-record-gaps

## Context
approve は、UserPromptSubmit hook が記録した transcript_path を開いて人の発言を確かめる。EnterWorktree で transcript が別の project のディレクトリへ移ると、記録のパスにファイルが無く止まる（Issue 102・93）。lint の CLI は目的の spec の判定（goal）を渡せないので、L の目的の spec の承認の中身を記録できない（Issue 121）。consent.record は、ディレクトリを開けないと traceback で終わる（Issue 120）。目的の spec の手順の文書は、申告を L に上げると書いていない（Issue 124）。

## 選択肢
1. 記録のパスが無いとき、同じ session id の transcript を設定の置き場から 1 つだけ引き直す。lint の CLI に `--goal` を足す。record の os.open の失敗を NOTE にする。文書に `--goal` と申告の L を書く
2. 止まるときの文に「記録した worktree に戻って打ち直す」を書くだけにする: 往復は減らず、人の返事が済んでいるのに承認を遅らせる
3. 目的の spec の lint で、L の ERROR だけが残るときにも記録する: lint の判定と記録の条件が食い違い、`approve --goal` で通らない中身も記録しうる
- 価値観で退けた: `approve --goal` で申告の小ささの ERROR を外す（数えた大きさを人の発言で小さくしない決まり〔references/existing-repo.md の大きさの数え方〕に反する）

## Decision
1 を選ぶ。session id はセッションの間変わらず、transcript のファイル名になっているので、引き直しても別のセッションの発言を数えない。lint は approve と同じ goal の判定で記録する。

- 直し方: 入力の約束を変える
- 退けた: 要らなくする（人の発言の門は承認に要り、記録のパスは hook が人の発言のたびにしか書き直さないので、門に引き直しを足さなければ worktree を移った後の往復は消えない）

## Consequences
- worktree を移った後も、人の返事は 1 回で承認に届く
- 目的の spec では、示す前に `lint --goal` を通せば、連番だけの直しで OK を求め直さない
- 同じ session id の transcript が 2 つ以上あるときは止まる（止める側）
