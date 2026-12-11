// Word styles on the page (E9.35, D2241, D2242): the element a word style's words are, the CSS they are drawn in inside
// their paragraph, and whether a word style would not stand out from a paragraph it sits in. What a word style may hold
// is the server's (`facets.WORD_PROPERTIES`); the relative slant and weight are resolved as the layout library does,
// so the editor and the printed page agree.
import { scriptOf, WORD_KIND, wordCss } from '@claudia/layout'
import { stretchesOf, wordStyleOf, type Paragraph } from './paragraphs'
import { KEYS } from './menus.generated'
import { hintOf } from './shortcuts'
import { type Css, type StyleView, withDisplayInk } from './style-css'

export { WORD_KIND }

/** The built-in word styles the page itself names: the two the familiar keys mean (D2242), and Foreign word, which
 *  asks for a language. */
export const EMPHASIS = 'emphasis'
export const STRONG = 'strong'
export const FOREIGN_WORD = 'foreign-word'

/** Whether a style is a word style: it goes on some words, never on a paragraph. */
export const isWordStyle = (style: Pick<StyleView, 'kind'> | undefined): boolean => style?.kind === WORD_KIND

/** What one use of a style is called when All styles counts it: a stretch of words for a word style ("5 uses"),
 *  else the host's own noun (a paragraph, a cell, an object). */
export const usesNounOf = (style: Pick<StyleView, 'kind'> | undefined, noun: string): string => (isWordStyle(style) ? 'use' : noun)

/** The built-in word styles drawn as what they mean (D2242); any other word style is a `span`. */
const TAGS: Readonly<Record<string, string>> = { [EMPHASIS]: 'em', [STRONG]: 'strong', code: 'code', raised: 'sup', lowered: 'sub' }

/** The element the words in the word style `id` are. */
export function wordTag(id: string): string {
  return TAGS[id] ?? 'span'
}

/** What a screen reader is told of words in the word style `id`: nothing for a built-in drawn as what it means (the
 *  element says it), the style's name for any other (D2242). */
export function wordDescription(id: string, styles: Readonly<Record<string, StyleView>>): string | undefined {
  return TAGS[id] ? undefined : (styles[id]?.name ?? undefined)
}

/**
 * The CSS words in a word style (`word`, resolved) are drawn in inside a paragraph whose style is `paragraph` (resolved):
 * only what the word style sets, its relative slant and weight turned into what they come to there. Raised and lowered
 * words are made smaller and moved as the layout library makes them, whatever the font has, and keep the line as high
 * as it was.
 */
export function wordStyleCss(word: Css, paragraph: Css): Css {
  const out: Css = wordCss(word, paragraph)
  const script = scriptOf(out['font-variant-position'])
  delete out['font-variant-position']
  if (script) {
    // `em` of `vertical-align` is the words' own, already scaled: the paragraph's em is that over the scale
    const shift = script.rise / script.scale
    Object.assign(out, { 'font-size': `${Math.round(script.scale * 1000) / 10}%`, 'vertical-align': `${Math.round(shift * 1000) / 1000}em`, 'line-height': '0' })
  }
  return withDisplayInk(out)
}

const ACTION = 'format.word-style.'
/** The built-in word styles: each has an entry under Format ▸ Apply Word Style and a key, so the generated key table
 *  lists them (`tests/test_word_styles_agree.py` holds it to the server's built-ins). */
export const BUILTIN_WORD_STYLES: readonly string[] = Object.keys(KEYS)
  .filter((id) => id.startsWith(ACTION) && id !== `${ACTION}none`)
  .map((id) => id.slice(ACTION.length))

/** The menu entry of a word style (`null`: None), when it has one. */
export const wordStyleAction = (id: string | null): string | undefined =>
  id === null ? `${ACTION}none` : BUILTIN_WORD_STYLES.includes(id) ? `${ACTION}${id}` : undefined

/** One choice of the Word style button: a word style (`null`: None), drawn in its own look, never at its size (D300). */
export interface WordStyleChoice {
  id: string | null
  name: string
  purpose: string
  css: Css
  key?: string
}

/** A word style's look in a list: its slant, weight, family, decoration, colour and small caps, never its size or how
 *  high it sits (a list entry is never drawn at a style's size, D300). */
export function wordListCss(resolved: Css): Css {
  const out = wordStyleCss(resolved, {})
  for (const p of ['font-size', 'vertical-align', 'line-height']) delete out[p]
  return out
}

/** What the Word style button offers (D2242): None, then the document's word styles in the order the server lists
 *  them, the hidden ones left out; each with its key, where it has one. */
export function wordStyleChoices(styles: Readonly<Record<string, StyleView>>, none: { name: string; purpose: string }): WordStyleChoice[] {
  const key = (id: string | null) => hintOf(wordStyleAction(id))
  const own = Object.values(styles).filter((s) => isWordStyle(s) && !s.hidden)
  return [
    { id: null, ...none, css: {}, ...(key(null) ? { key: key(null) } : {}) },
    ...own.map((s) => ({ id: s.id, name: s.name, purpose: s.purpose, css: wordListCss(s.resolved), ...(key(s.id) ? { key: key(s.id)! } : {}) })),
  ]
}

/** What makes words look different from the words around them: the properties a word style may set. */
const LOOK = ['font-family', 'font-weight', 'font-style', 'text-decoration', 'color', 'font-variant-caps', 'font-variant-position'] as const

const normal: Readonly<Record<string, string>> = { 'font-weight': '400', 'font-style': 'normal', 'text-decoration': 'none', 'font-variant-caps': 'normal', 'font-variant-position': 'normal' }
/** A weight as a number, as CSS reads `normal` and `bold`. */
const numericWeight = (value: string): string => (value === 'normal' ? '400' : value === 'bold' ? '700' : value)

const plain = (value: string | undefined, property: string): string => {
  let v = (value ?? normal[property] ?? '').trim().toLowerCase()
  if (property === 'font-weight') v = numericWeight(v)
  if (property === 'font-style' && v === 'oblique') v = 'italic'
  return v
}

/** Whether words in the word style `word` look just like the words of a paragraph in `paragraph` (both resolved): the
 *  word style would not show there. */
export function looksTheSame(word: Css, paragraph: Css): boolean {
  const own = { ...paragraph, ...wordCss(word, paragraph) }
  return LOOK.every((p) => plain(own[p], p) === plain(paragraph[p], p))
}

/** The paragraph styles the word style `id` is used in, where its words look like the paragraph's (style editor). */
export function hiddenIn(id: string, paragraphs: readonly Paragraph[], styles: Readonly<Record<string, StyleView>>): StyleView[] {
  const word = styles[id]
  if (!word || !isWordStyle(word)) return []
  const around = new Set<string>()
  for (const b of paragraphs) if (b.runs.some((r) => wordStyleOf(r) === id && r[0] > 0)) around.add(b.style)
  return [...around].flatMap((s) => (styles[s] && looksTheSame(word.resolved, styles[s].resolved) ? [styles[s]] : []))
}

/** The word styles used in paragraphs in the style `id` whose words look like that paragraph's (style editor). */
export function hiddenWords(id: string, paragraphs: readonly Paragraph[], styles: Readonly<Record<string, StyleView>>): StyleView[] {
  const paragraph = styles[id]
  if (!paragraph || isWordStyle(paragraph)) return []
  const used = new Set<string>()
  for (const b of paragraphs) if (b.style === id) for (const { value } of stretchesOf(b.runs, wordStyleOf)) if (value) used.add(value)
  return [...used].flatMap((w) => {
    const word = styles[w]
    return word && isWordStyle(word) && looksTheSame(word.resolved, paragraph.resolved) ? [word] : []
  })
}

// ------------------------------------------------------------------------------------------------ All styles
/** How many places have each word style: one stretch of styled words is one use, as the server counts them. */
export function wordStyleUses(paragraphs: readonly Paragraph[]): Record<string, number> {
  const out: Record<string, number> = {}
  for (const b of paragraphs) for (const { value } of stretchesOf(b.runs, wordStyleOf)) if (value) out[value] = (out[value] ?? 0) + 1
  return out
}

/** Past this many word styles in use, All styles says that documents read better with few (D2242). */
export const WORD_STYLE_CEILING = 6

/** The built-in word style of a link's look: it is the look of words that lead somewhere, not one more emphasis, so
 *  the ceiling does not count it (D2242). */
export const LINK_WORD_STYLE = 'link'

/** A word style in use, as the ceiling counts it. */
export interface UsedWordStyle {
  id: string
  name: string
  uses: number
}

/** What All styles says past the ceiling: how many word styles are in use, the two used least, and the least used
 *  one that can be merged into another, which is a document's own (a built-in can only be hidden, D226). Link and
 *  word styles nothing has are not counted. `null` at or under the ceiling. */
export function wordCeiling(styles: Readonly<Record<string, StyleView>>, uses: Readonly<Record<string, number>>): { count: number; least: UsedWordStyle[]; mergeable: UsedWordStyle | null } | null {
  const used = Object.values(styles)
    .filter((s) => isWordStyle(s) && s.id !== LINK_WORD_STYLE && (uses[s.id] ?? 0) > 0)
    .sort((a, b) => (uses[a.id] ?? 0) - (uses[b.id] ?? 0))
  if (used.length <= WORD_STYLE_CEILING) return null
  const shown = (s: StyleView): UsedWordStyle => ({ id: s.id, name: s.name, uses: uses[s.id] ?? 0 })
  const own = used.find((s) => !s.origin)
  return { count: used.length, least: used.slice(0, 2).map(shown), mergeable: own ? shown(own) : null }
}

/** One row of the word style editor: a property and the few values it may take; `null` is "as the paragraph", the
 *  property unset. Never a size, a spacing or a colour of its own (D2241). */
export interface WordRow {
  property: string
  label: string
  choices: { value: string | null; label: string }[]
}

/** The rows of the word style editor (`ws-3-all-styles.png`), in its order; the colour row comes from the palette. */
export function wordRows(t: (text: string) => string): WordRow[] {
  return [
    { property: 'font-weight', label: t('Weight'), choices: [{ value: null, label: t('Same') }, { value: 'bolder', label: t('Bolder') }, { value: '700', label: t('Bold') }, { value: '400', label: t('Normal') }] },
    { property: 'font-style', label: t('Slant'), choices: [{ value: null, label: t('Same') }, { value: 'opposite', label: t('Opposite') }, { value: 'italic', label: t('Italic') }, { value: 'normal', label: t('Upright') }] },
    { property: 'font-family', label: t('Font'), choices: [{ value: null, label: t("Paragraph's") }, { value: 'monospace', label: t('Monospace') }, { value: 'sans-serif', label: t('Sans') }, { value: 'serif', label: t('Serif') }] },
    { property: 'font-variant-caps', label: t('Letters'), choices: [{ value: null, label: t('As written') }, { value: 'small-caps', label: t('Small caps') }] },
    { property: 'font-variant-position', label: t('Position'), choices: [{ value: null, label: t('On the line') }, { value: 'super', label: t('Raised') }, { value: 'sub', label: t('Lowered') }] },
    { property: 'text-decoration', label: t('Line'), choices: [{ value: null, label: t('None') }, { value: 'underline', label: t('Underline') }, { value: 'line-through', label: t('Strike') }] },
  ]
}

/** The value a row shows for a word style: what it sets itself, `null` for nothing (the weight `bold` is `700`). */
export function rowValue(css: Css, property: string): string | null {
  const v = css[property]
  if (v === undefined) return null
  if (property === 'font-weight') return numericWeight(v)
  return v
}
