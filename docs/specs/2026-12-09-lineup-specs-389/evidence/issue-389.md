# Stop hook・見回り役・approve --queue が、state.json の無い記録済みの spec で止まる

## 何が起きるか

記録した spec の state.json が無いか読めないとき、`lineup.py next` は（Issue #375 の直しで）その spec を飛ばして次へ進む。ところが、行列を進める側の次の読み手は、今も記録したすべての spec の state.json を読んで、その spec で止まる。

- Stop hook（`hooks/stop.py` の judge・`lineup_demand`・`goal_demand`）: 読めない spec があると「`lineup.py next` で次の spec に着手する」の求めを出さない
- 見回り役（`scripts/watch.py` の `reasons`）: `lineup_demand` の例外を握りつぶすので、セッションを起こさない
- `autopilot.py approve --queue` の `ahead_minutes`（autopilot.py:1005 付近）: 全件を `load_state` で読み、traceback になる

飛ばした spec はセッションの記録から外れない（外れるのは done・block のときだけ）ので、この状態は続く。人のいない夜の間の行列が止まったままになる。

## 再現の手順

1. spec を 2 本 `autopilot.py approve <dir> --by .. --queue` で並べる
2. 1 本目の spec の state.json を消す
3. `autopilot.py approve <3 本目> --by .. --queue` が traceback で落ちる。Stop hook も `lineup.py next` を求めない

## 直し方の案

記録した spec を読む処理を `lineup.specs`（state.json の無い・読めない spec を飛ばす）に寄せ、Stop hook・見回り役・`ahead_minutes` から使う。

## 出どころ

Issue #375 の直しの PR の独立レビューが挙げた（前からある形）。


## コメント

#375 の直しの独立レビューが、同じ種類の前からある形をあと 2 つ挙げたので、ここに足します。

1. `scripts/after.py` の `pairs()` は `(OSError, ValueError)` しか受けません。`lineup.py` の `released` が「対のファイルが壊れているときは ValueError を上げる」と書いているのに、ほかの例外（版によっては深い入れ子の JSON の RecursionError）はすり抜け、`lineup.py next` が traceback で終わります。依る spec の state.json を読む `autopilot.py` の `dependency_dirs`、`waits.py` の読みも同じ狭い受け口です。
2. `lineup.py` の `cmd_next` で、レビュー待ちを再開する 2 つのループ（先頭と末尾）は、1 回目に読んだ行のまま回ります。1 回目の読みの後に state.json が消えたレビュー待ちの spec でも `resume` が呼ばれ、ディレクトリが残っていれば古い中身で state.json を phase=building として書き戻します。消えていれば traceback になります。

直し方の案: 記録した spec と依る spec の state.json を読む処理を 1 つにまとめ、「無い」と「読めない」を同じ集合で分ける（本文の案と同じ）。

