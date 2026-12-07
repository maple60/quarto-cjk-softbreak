# cjk-softbreak

A Quarto filter that removes the space left behind when a Chinese, Japanese or Yi sentence is wrapped in the source.

[日本語の説明は下にあります。](#日本語)

## The problem

Markdown turns a line break in the source into a space. English is unaffected, because words are separated by a space anyway. In Japanese the space lands inside the sentence:

```markdown
葉に風が当たると、
表面のよどんだ層ができる。
```

renders as `当たると、 表面の` — with a space that should not be there.

Breaking only after a full stop does not avoid it. The gap after `。` widens the same way, and Japanese typesetting puts no space between sentences: the character's own em box already carries the break.

It cannot be fixed downstream either. Chrome does not implement the CSS Text Level 3 [segment break transformation rules](https://www.w3.org/TR/css-text-3/#line-break-transform), and Quarto passes `wrap: none` to Pandoc, so by the time the HTML is written the break is already a literal U+0020 with nothing left for a browser to collapse.

## Why a filter

Pandoc solves this with the markdown extension `east_asian_line_breaks`. **Quarto ignores reader extensions**, so `from: markdown+east_asian_line_breaks` has no effect — not in the document front matter, not under `format:`, not in `_quarto.yml`.

[quarto-cli#8520](https://github.com/quarto-dev/quarto-cli/issues/8520) tracks this. It is open, milestone Future, and a maintainer states that a Lua filter is the only option for now.

## Install

```sh
quarto add maple60/quarto-cjk-softbreak
```

Then enable it, in `_quarto.yml` for a project or in the front matter for a single document:

```yaml
filters:
  - cjk-softbreak
```

`quarto add` copies the files into `_extensions/` and you commit them, so there is no network dependency at render time and CI is unaffected.

## The rule

Following CSS Text Level 3, and Pandoc's own implementation:

> Remove the line break when the characters on both sides have an East Asian Width of Fullwidth, Wide or Halfwidth, and neither side is Hangul.

These therefore keep their space:

| Kept | Example |
|---|---|
| English wrapping | `word` ⏎ `wrap` → `word wrap` |
| Next to code, links, maths | `。` ⏎ `` `foamToVTK` `` |
| Next to an Ambiguous-width character | curly quotes, em dash, `°`, `±` |
| Next to Hangul | Korean separates words with spaces |

It applies to every inline sequence, so headings, table cells, figure captions and the inside of emphasis are covered, not only paragraphs.

## What it does not do

- **Spaces you typed are left alone.** `**強調。** 続き` and `… [リンク](…) …` keep their space, because removing a deliberate space would change the author's meaning. Pandoc's extension behaves the same way.
- **It does not affect how GitHub renders your Markdown.** Only the Quarto output.
- It runs before `citeproc`, so it does not see the rendered text of a citation.

## Difference from Pandoc: Hangul

Pandoc omits the "neither side is Hangul" clause and joins Korean words across a line break, which erases the word boundary. This filter keeps the space. `test/cases-hangul.md` pins the difference so a change in Pandoc is noticed.

## Testing

Pandoc's own extension is used as the reference. The same input goes through both paths and the HTML is compared byte for byte.

```sh
python test/compare_with_pandoc.py            # the fixtures in test/
python test/compare_with_pandoc.py ../my-site # plus every .qmd there
```

Set `PANDOC` to pick a specific binary; otherwise Quarto's bundled copy is preferred, since that is the one Quarto runs.

## Prior art

[TomBener/quarto-chinese](https://github.com/TomBener/quarto-chinese) contains `ignore-softbreaks` (MIT) for the same purpose. It tests whether either neighbour is non-ASCII, so it also joins across accented Latin letters, em dashes and fullwidth quotes, and it visits only `Para`. This filter uses East Asian Width and covers every inline sequence.

## Licence

MIT.

---

<a id="日本語"></a>

# 日本語

日本語の文を Markdown のソースで折り返したときに入る半角空白を取り除く Quarto フィルタ。

## 何が起きているか

Markdown はソースの改行を半角空白に変換する。
英語は単語の間にもともと空白があるので問題にならないが、日本語では文の途中に空白が入る。

```markdown
葉に風が当たると、
表面のよどんだ層ができる。
```

これは `当たると、 表面の` と表示される。

**句点で改行しても避けられない。** 「。」のあとの間隔も同じだけ広がる。
日本語の組版では句点のあとに空白を置かない。「。」の字幅に含まれる余白が、文の区切りそのものだからである。

**ブラウザ側でも直せない。** Chrome は CSS Text Level 3 の segment break transformation rules を実装しておらず、そもそも Quarto は `wrap: none` で Pandoc を呼ぶので、HTML に書き出された時点で改行は実体の半角空白 U+0020 になっている。

## なぜフィルタなのか

Pandoc には `east_asian_line_breaks` という markdown 拡張があり、これで解決する。
しかし **Quarto は reader 拡張を受け付けない**ので、`from:` に書いても効かない。
文書の front matter、`format:` の下、`_quarto.yml` のいずれでも同じである。

[quarto-cli#8520](https://github.com/quarto-dev/quarto-cli/issues/8520) が追跡しているが open のままで、メンテナも「いまのところ Lua フィルタが唯一の手段」と述べている。

## 導入

```sh
quarto add maple60/quarto-cjk-softbreak
```

プロジェクトなら `_quarto.yml`、単独の文書なら front matter で有効にする。

```yaml
filters:
  - cjk-softbreak
```

`quarto add` はファイルを `_extensions/` に展開するだけなので、それをコミットすればレンダリング時にネットワークは要らない。
CI もそのまま動く。

## 判定規則

CSS Text Level 3、および Pandoc 本体の実装と同じ。

> 改行の前後の文字が両方とも East Asian Width = Fullwidth / Wide / Halfwidth で、どちらもハングルでないとき、その改行を取り除く。

したがって次の空白は残る。

| 残る場面 | 例 |
|---|---|
| 英文の折り返し | `word` ⏎ `wrap` → `word wrap` |
| コード・リンク・数式との境目 | `。` ⏎ `` `foamToVTK` `` |
| Ambiguous 幅の文字との境目 | 全角引用符、em ダッシュ、`°`、`±` |
| ハングルとの境目 | 韓国語は単語の間に空白を置くため |

段落だけでなく、見出し・表のセル・図表の説明文・強調の内側にも効く。

## やらないこと

- **ソースに直接打った空白は触らない。** `**強調。** 続き` やリンクの前後の空白は残る。意図して打った空白を消すと意味が変わるため。Pandoc の拡張も同じ。
- **GitHub 上の Markdown の表示は変わらない。** Quarto の出力だけが対象。
- `citeproc` より前に動くので、引用が展開されたあとの文字列は見ていない。

## Pandoc との違い — ハングル

Pandoc は「どちらもハングルでないとき」という但し書きを実装しておらず、韓国語の単語を改行でつないでしまう。
韓国語は単語の間に空白を置く言語なので、つなぐと語の切れ目が消える。
このフィルタは空白を残す。
`test/cases-hangul.md` がこの差を固定しているので、Pandoc 側が変わったら気づける。

## テスト

Pandoc 本体の拡張を正解として、同じ入力を両方の経路に通し、出力を 1 文字ずつ比べる。

```sh
python test/compare_with_pandoc.py            # test/ の境界例
python test/compare_with_pandoc.py ../my-site # 加えてそこの全 .qmd
```

`PANDOC` 環境変数で実行ファイルを指定できる。
指定がなければ Quarto 同梱のものを優先する（Quarto が実際に使うのがそれだから）。

## 先行例

[TomBener/quarto-chinese](https://github.com/TomBener/quarto-chinese) に同じ目的の `ignore-softbreaks`（MIT）がある。
ただし判定が「前後どちらかが非 ASCII か」なので、アクセント付きラテン文字・em ダッシュ・全角引用符の前後でも改行を消してしまう。
対象も `Para` だけである。
こちらは East Asian Width で判定し、すべての inline 列を対象にする。

## ライセンス

MIT。
