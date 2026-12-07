--[[
cjk-softbreak.lua — drop the space a wrapped CJK line leaves behind.

Markdown turns a line break in the source into a space. English is
unaffected, because words are separated by a space anyway, but in
Chinese, Japanese and Yi the space lands inside the text.

This is Pandoc's `east_asian_line_breaks` markdown extension, written as
a filter because Quarto does not accept reader extensions
(https://github.com/quarto-dev/quarto-cli/issues/8520).

Rule, following CSS Text Level 3 "segment break transformation rules":

    Remove the line break when the characters on both sides have an
    East Asian Width of Fullwidth, Wide or Halfwidth, and neither side
    is Hangul.

So these keep their space:
  - English wrapping          (`word` NL `wrap` -> `word wrap`)
  - next to code, links, math (`。` NL `` `foamToVTK` ``)
  - next to Ambiguous width   (curly quotes, em dash, °, ±)
  - next to Hangul            (Korean separates words with spaces)

Note that Pandoc itself omits the Hangul clause and joins Korean words.
This filter does not.
]]

--- East Asian Width of F, W or H — Hangul excluded
local function is_wide(cp)
  if not cp then
    return false
  end
  return (cp >= 0x2E80 and cp <= 0x303E) -- CJK radicals, symbols, 、。
    or (cp >= 0x3041 and cp <= 0x312F) -- kana, bopomofo
    -- 0x3130-0x318F is Hangul Compatibility Jamo: skipped on purpose
    or (cp >= 0x3190 and cp <= 0x33FF) -- kanbun, enclosed forms, units
    or (cp >= 0x3400 and cp <= 0x4DBF) -- CJK ext A
    or (cp >= 0x4E00 and cp <= 0x9FFF) -- CJK unified
    or (cp >= 0xA000 and cp <= 0xA4CF) -- Yi
    or (cp >= 0xF900 and cp <= 0xFAFF) -- CJK compatibility
    or (cp >= 0xFE10 and cp <= 0xFE19) -- vertical forms
    or (cp >= 0xFE30 and cp <= 0xFE6F) -- CJK compatibility forms
    or (cp >= 0xFF00 and cp <= 0xFF60) -- fullwidth forms
    or (cp >= 0xFF61 and cp <= 0xFF9F) -- halfwidth katakana (width H)
    or (cp >= 0xFFE0 and cp <= 0xFFE6) -- fullwidth signs
    or (cp >= 0x1F300 and cp <= 0x1F9FF) -- emoji (width W)
    or (cp >= 0x20000 and cp <= 0x3FFFD) -- CJK ext B and later
end

local function last_cp(s)
  local last
  for _, c in utf8.codes(s) do
    last = c
  end
  return last
end

local function first_cp(s)
  for _, c in utf8.codes(s) do
    return c
  end
end

--- Last / first character of an inline. nil means "keep the break".
local function edge_cp(el, which)
  if el == nil then
    return nil
  end
  local t = el.t
  if t == "Space" or t == "SoftBreak" or t == "LineBreak" or t == "Note" then
    return nil
  end
  -- Str, Code, Math and RawInline carry .text
  if el.text ~= nil then
    if el.text == "" then
      return nil
    end
    local ok, cp = pcall(which == "last" and last_cp or first_cp, el.text)
    if ok then
      return cp
    end
    return nil -- invalid UTF-8: leave it alone
  end
  -- Emph, Strong, Link, Span, Quoted, Cite and friends carry .content
  local c = el.content
  if c ~= nil and #c > 0 then
    return edge_cp(c[which == "last" and #c or 1], which)
  end
  return nil
end

--- Every inline list: paragraphs, headings, table cells, captions, emphasis
function Inlines(inlines)
  local dropped = false
  local out = pandoc.Inlines({})
  for i = 1, #inlines do
    local el = inlines[i]
    if
      el.t == "SoftBreak"
      and is_wide(edge_cp(inlines[i - 1], "last"))
      and is_wide(edge_cp(inlines[i + 1], "first"))
    then
      dropped = true
    else
      out:insert(el)
    end
  end
  if dropped then
    return out
  end
  return nil -- unchanged
end
