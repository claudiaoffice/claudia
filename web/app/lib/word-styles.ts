// Word styles on the page (E9.35, D2241, D2242): the element a word style's words are, the CSS they are drawn in inside
// their paragraph, and whether a word style would not stand out from a paragraph it sits in. What a word style may hold
// is the server's (`facets.WORD_PROPERTIES`); the relative slant and weight are resolved as the layout library does,
// so the editor and the printed page agree.
import { LOWER_EM, RAISE_EM, SCRIPT_SCALE, wordCss } from '@claudia/layout'
import type { Paragraph } from './paragraphs'
import { hintOf } from './shortcuts'
import { type Css, type StyleView, withDisplayInk } from './style-css'

/** The built-in word styles drawn as what they mean (D2242); any other word style is a `span`. */
const TAGS: Readonly<Record<string, string>> = { emphasis: 'em', strong: 'strong', code: 'code', raised: 'sup', lowered: 'sub' }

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
  const position = out['font-variant-position']
  delete out['font-variant-position']
  if (position === 'super' || position === 'sub') {
    const shift = (position === 'super' ? RAISE_EM : -LOWER_EM) / SCRIPT_SCALE
    Object.assign(out, { 'font-size': `${Math.round(SCRIPT_SCALE * 1000) / 10}%`, 'vertical-align': `${Math.round(shift * 1000) / 1000}em`, 'line-height': '0' })
  }
  return withDisplayInk(out)
}

/** The built-in word styles, in the order they are offered: each has an entry under Format ▸ Word Style and a key. */
export const BUILTIN_WORD_STYLES = ['emphasis', 'strong', 'code', 'foreign-word', 'small-caps', 'raised', 'lowered', 'link'] as const

/** The menu entry of a word style (`null`: None), when it has one. */
export const wordStyleAction = (id: string | null): string | undefined =>
  id === null ? 'format.word-style.none' : (BUILTIN_WORD_STYLES as readonly string[]).includes(id) ? `format.word-style.${id}` : undefined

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
function listCss(resolved: Css): Css {
  const out = wordStyleCss(resolved, {})
  for (const p of ['font-size', 'vertical-align', 'line-height']) delete out[p]
  return out
}

/** What the Word style button offers (D2242): None, then the document's word styles in the order the server lists
 *  them, the hidden ones left out; each with its key, where it has one. */
export function wordStyleChoices(styles: Readonly<Record<string, StyleView>>, none: { name: string; purpose: string }): WordStyleChoice[] {
  const key = (id: string | null) => hintOf(wordStyleAction(id))
  const own = Object.values(styles).filter((s) => s.kind === 'word' && !s.hidden)
  return [
    { id: null, ...none, css: {}, ...(key(null) ? { key: key(null) } : {}) },
    ...own.map((s) => ({ id: s.id, name: s.name, purpose: s.purpose, css: listCss(s.resolved), ...(key(s.id) ? { key: key(s.id)! } : {}) })),
  ]
}

/** What makes words look different from the words around them: the properties a word style may set. */
const LOOK = ['font-family', 'font-weight', 'font-style', 'text-decoration', 'color', 'font-variant-caps', 'font-variant-position'] as const

const normal: Readonly<Record<string, string>> = { 'font-weight': '400', 'font-style': 'normal', 'text-decoration': 'none', 'font-variant-caps': 'normal', 'font-variant-position': 'normal' }
const plain = (value: string | undefined, property: string): string => {
  let v = (value ?? normal[property] ?? '').trim().toLowerCase()
  if (property === 'font-weight') v = v === 'normal' ? '400' : v === 'bold' ? '700' : v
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
  if (!word || word.kind !== 'word') return []
  const around = new Set<string>()
  for (const b of paragraphs) if (b.runs.some((r) => r[4] === id && r[0] > 0)) around.add(b.style)
  return [...around].flatMap((s) => (styles[s] && looksTheSame(word.resolved, styles[s].resolved) ? [styles[s]] : []))
}

/** The word styles used in paragraphs in the style `id` whose words look like that paragraph's (style editor). */
export function hiddenWords(id: string, paragraphs: readonly Paragraph[], styles: Readonly<Record<string, StyleView>>): StyleView[] {
  const paragraph = styles[id]
  if (!paragraph || paragraph.kind === 'word') return []
  const used = new Set<string>()
  for (const b of paragraphs) if (b.style === id) for (const r of b.runs) if (r[4] && r[0] > 0) used.add(r[4])
  return [...used].flatMap((w) => (styles[w]?.kind === 'word' && looksTheSame(styles[w].resolved, paragraph.resolved) ? [styles[w]] : []))
}
