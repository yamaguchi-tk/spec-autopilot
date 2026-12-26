# spec-autopilot の開発ルール

## 原則

- 必ず守らせる規則だけをコード（テスト・hook）にし、それも観測した失敗があるときだけ足す。散文の規則は守られないので、増やさない。改善案は、足す案より先に、止めても結果が変わらない仕組みを外す案を検討する
- 念押し（強い言い回し）は書かず、範囲・閾値ははっきり書く
- plugin は、入口の投入文（`commands/autopilot.md`）と出口の評価役（`agents/autopilot-reviewer.md`）、両方が読む種類ごとの playbook（`references/`）だけで保つ。命令・状態の記録・hook・役を足す案は、下の「進め方」の観測した失敗と、足した版と足さない版の比較があるときだけ出す
- 文書の字数は `plugins/spec-autopilot/tests/context-budget.json` の上限をテストが守らせる。上限を上げるときは、PR 本文に理由を書く

## 開発ルール

- 1 PR 1 課題にする。追加が +1,000 行を超えそうなら、先に分割を相談する
- 実装は TDD で進める（テストを先に書き、失敗を確かめてから実装する）。観測した失敗から検査（テスト・lint・hook）を足すときは、その失敗の実例（記録から再現した入力）で直す前に落ちることを確かめ、PR 本文に実例の出どころを書く
- テストは、repo の root で `python3 -m venv .venv` を回し、`source .venv/bin/activate` で有効にし（POSIX のシェルの書き方。fish や Windows では読み替える）、`.github/workflows/test.yml` の `pip install` の行を回して道具を入れてから、`python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto` で回す（版は workflow の 1 か所にだけ書く）。CI も同じコマンドを回す
- 文書（command・agent 定義・README など）に語や文があるかだけを assert するテストは書かない。コードが読む値と文書を突き合わせるテストは書いてよい
- 本文か評価役の文を変えるときは、変える前に困った実例を渡して動かし、結果が変わることを確かめる。確かめた入力と結果を PR 本文に書く
- 実装中に見つけた別の問題は、この PR が変えたファイルの中なら直す（要るリファクタリングは、挙動を変えずに別の commit にする）。変えていないファイルの問題は、再現手順を添えて Issue にする
- 版数は `plugins/spec-autopilot/.claude-plugin/plugin.json` の `version` で、機能の PR のマージの後に、下の 1 段目で上げる。`.claude-plugin/marketplace.json` の `description` は plugin.json と同じにする（テストが突き合わせる）
- この repo は公開している。社外に出せない情報（勤め先の repo 名・社内の計測値・個人のパスやメールアドレス・トークン）を、コード・文書・commit・PR に書かない

## この plugin 自身を直すときの進め方

- 直しは、変える中身で次の 3 つに振り分ける。迷ったら下の段（重い方）にする
  1. 版数だけを上げる（plugin.json の `version` と、`tests/test_spec_autopilot_wiring.py` の版数のテストだけを変える）: レビューも評価役も回さず、テストを回して PR にし、CI が通るまでマージしない
  2. やる内容が依頼文か Issue で決まっていて、リスクが少ない直し: `.md` の文書と、それに合わせた字数の上限だけを変えるもの。`/autopilot` を回さず、テストを回してから debug-and-review の pre-pr-review で PR にする。`commands/`・`agents/`・`references/` の、評価役の判定、人に聞く・自走で回さない操作を決める文、ほかのファイルが名指しする文字列を変えるものは、その会話で人が変える中身を言ったか、人が Issue を番号で名指しして頼んだときだけここに入れ、PR 本文の先頭に、その人の発言（社外に出せない語は伏せる）と、変える文の前と後を書く
  3. それ以外（判定を変える、新しい仕組みを足す、やる内容を人と決める必要がある）: `/autopilot` で、人と投入文を合意して回す。pre-pr-review は重ねない
- pre-pr-review を使えない環境では、差分と規則だけを渡した独立レビューを 1 回回す
- マージは、`/autopilot` の投入文で人がマージまで許可し、評価役の最後の結果が high 0 で、CI が通ったものだけ、返ってきたマージのコマンドで行う。ほかの PR のマージは人の指示を待つ。main へのマージは、marketplace から新しく入れる人に届き、版数を上げたものは入れた人にも届く
- 手元の plugin は GitHub の marketplace から入れた版ごとの写しを読む。更新は人が頼んだときに `claude plugin update spec-autopilot@spec-autopilot` で行い、更新の後に、走っているセッションで `/reload-plugins` を回す。手元が 0.2 系の間は、3 段目もその版の手順で回す。開発中の版は `claude --plugin-dir <worktree>/plugins/spec-autopilot` で試す
- 新しい仕組みや改善を agent が自分で思いついたときは、実際のタスクで観測した失敗（transcript・PR の記録と件数）があるものだけを出す。測っていなければ、先に測る手順を出す。人が頼んだ機能は、この条件で削らない
