---
description: 人と合意するのは目的・課題・期待する動作・QA 方法・先に決めること・自走の範囲だけ。承認したら、受入テストの lock・実装・評価・check・マージ・QA を AI が回し、期待する動作が全部 QA で確かめられるまで PR を続ける。
argument-hint: <やりたいこと>
---

# /autopilot

依頼: $ARGUMENTS

`CLI <sub> ...` は `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/autopilot.py" <sub> ...` をそのまま実行することを指す（シェル変数に入れない）。ユーザーの CLAUDE.md の安全規則（インフラ操作の 1 操作ごとの確認など）は、この本文より優先する。

流れ: まず人と合意し（合意の節: 要点・目的・課題・期待する動作 B<n>・QA 方法・先に決めること・自走の範囲）、残り（要件・物差し・設計・実装）は AI が決めて PR ごとに書き換える。承認 → 受入テストの lock → 実装 → 評価 → check → マージ → qa、の 1 周が 1 本の PR。期待する動作が全部 QA で確かめられるまで、次の PR へ進む。出口は check と qa（決定論）が決める。費用・日数・PR の本数では止まらない。止まるのは、ログイン切れ・自動許可の拒否・1 操作ごとの確認が要る操作と、下の 6。承認済みで done でない spec がある間は、Stop hook が turn を終えさせない（進展の無い 2 回目は放す）。

## 1. spec を作る

依頼に合意の節の中身がそろっていなければ、先に `/spec` の壁打ちをする。`docs/specs/<YYYY-MM-DD>-<slug>/spec.md` を `templates/spec.md` から作り、`CLI lint <dir>` が通るまで直す。state.json・advisor.md・qa.md は spec のディレクトリに置き、git に入れない（commit しない）。

## 2. 承認

- 依頼に合意の節の中身（先に決めることの答えを含む）と許す範囲がそろっていれば、人の返事を待たず、人の依頼文をそのまま添えて fable-advisor に見せ（`advisor.md` を書かせる）、`承認: 可` で `CLI approve <dir> --by-advisor`。そろっていなければ、人に spec を示し（lint の表示を先頭に）、返事を受けて `CLI approve <dir> --by human`
- 要る人の操作（ログイン・手での投稿など）は、承認の前にまとめて人に示す
- 承認は合意の節だけに結ぶ。要件・物差し・影響範囲は承認の後に直してよい。合意の節を変えたら承認し直す。人が承認した spec の合意の節の変更は、人だけが承認できる

## 3. 受入テストと実装

autopilot-implementer に、「## 物差し」のコマンドが回すテストだけを書かせて commit させ（実装は書かせない）、実装の前に落ちることを確かめて `CLI lock <dir>`。その後、実装を任せる（spec のディレクトリと範囲を渡す。model は渡さない）。lock の後、守るファイルと skip・`# noqa` などの逃げ道は変えられない。受入テストを直すときは、前の lock からの差分をファイルに書いて fable-advisor に渡し（要件・期待する動作を緩めていないかを見る）、`承認: 可` の後に `CLI lock <dir>` を打ち直す。

## 4. 評価・PR・check

1. 実装が commit されたら push して PR を出す。本文に、AI が決めた設計とその理由を書く
2. autopilot-reviewer を 1 回起動し、最後の行の `high: <件数>` を `CLI review <dir> --high <件数>` に渡す。high があれば実装役に直させて再評価する。同じ PR で high が 2 回になっても blocked にはならない。fable-advisor に相談し、`承認: 可` を得る（check が求める）
3. `CLI check <dir>`。ERROR は要件の番号かパスが出るので、直して commit し、評価と check を回し直す。CI が pending なら rc 3 で終わるので、`gh pr checks --watch` で待って打ち直す
4. 通ったら、範囲が「マージまで」か「マージ・デプロイ・QA まで」なら `CLI merge <dir>`。「PR まで」なら PR を示して終わる

## 5. マージの後

1. 既定のブランチから新しいブランチを切る（state.json は残る）
2. 残りの期待する動作が明らかなら、評価役を起動せず次の PR へ進む。全部できたと見たら、autopilot-reviewer を QA で起動し（spec のディレクトリを渡す。実装の経緯は渡さない）、`qa.md` を書かせて `CLI qa <dir>` を打つ。範囲が「マージ・デプロイ・QA まで」なら、デプロイの workflow を先に待つ（rc 3 は待って打ち直し、失敗は rc 1）
3. 全部満たせば done。残りの番号が出て rc 1 のときは、その動作の要件と受入テストを書いて `CLI lock <dir>`（マージ済みの spec は fable-advisor の可なしで次の PR が始まる）。3 から続ける

## 6. 人に戻るとき

次の 3 つだけ: 合意の節を変えないと進めない（途中で見つかった、先に決めるべき設計を含む）、範囲の外の操作が要る、fable-advisor が `承認: 不可` を返した。`CLI block <dir> --reason "<理由>"`（Stop hook が放す）。人に出す 1 通は、何が問題か・分かった事実・選択肢ごとに何が変わるか・推奨を、内部の呼び名を使わずに書く。

## 7. 再開

状態は state.json が正本（SessionStart が今の状態を出す）。lock・評価・check・qa のどこまで済んだかはそこから続ける。
