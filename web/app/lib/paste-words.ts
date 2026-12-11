// Words with a look, pasted and copied (E9.35, D2243). A paste from outside (a web page, Word) keeps five known looks as
// built-in word styles — bold Strong, italic Emphasis, monospace Code, superscript and subscript Raised and Lowered, a
// link's look Link — and drops everything else, counted for the note under the paste; it never makes a word style. A
// paste from a claudia document brings its word styles by id, with what they are, so that the server can add one the
// document lacks. Copying writes both: the elements other programs understand, and claudia's own ids.
//
// The reading works on a small tree (`PasteNode`), so it is tested without a browser; `fromDom` makes one of the page's
// parsed HTML.
import { translate as t } from './i18n'
import { pointOf } from './paragraphs'
import { remember, rememberedText } from './storage'
import { EMPHASIS, LINK_WORD_STYLE, STRONG, wordTag } from './word-styles'
import type { Css, StyleView } from './style-css'

/** An element or a piece of text of pasted HTML, as much of it as the reading needs. */
export type PasteNode = { text: string } | { tag: string; attrs: Readonly<Record<string, string>>; children: readonly PasteNode[] }

/** A word style as another claudia document has it: what the server needs to add it to this one (D2243). */
export interface PastedStyle {
  id: string
  name: string
  purpose: string
  css: Css
}

/** What a paste brings: its words, their word styles (`[length, word style]` one after the other, UTF-16 units, `null`:
 *  none), the word styles of another claudia document it names, and what it kept and dropped, for the note. */
export interface PastedWords {
  text: string
  stretches: [number, string | null][]
  styles: PastedStyle[]
  /** the word styles the words were given, in the order they first came */
  kept: string[]
  dropped: { colours: number; sizes: number; fonts: number; highlights: number }
}

/** The attribute claudia's own copy marks each styled stretch with: the word style's id. */
export const WORD_STYLE_ATTR = 'data-claudia-word-style'
/** The element that carries the word styles a copy names, as JSON (`PastedStyle[]`). */
export const WORD_STYLES_META = 'claudia-word-styles'

const CODE = 'code'
const RAISED = 'raised'
const LOWERED = 'lowered'
const BLOCKS = new Set(['p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'blockquote', 'pre', 'tr', 'section', 'article', 'header', 'footer', 'ul', 'ol', 'table', 'dt', 'dd'])
const HEADINGS = /^h[1-6]$/
const CELLS = new Set(['td', 'th'])

/** The look a stretch of pasted words has so far, from the elements around it. */
interface Look {
  bold: boolean
  italic: boolean
  mono: boolean
  position: 'super' | 'sub' | null
  link: boolean
  own: string | null
  pre: boolean
}
const PLAIN: Look = { bold: false, italic: false, mono: false, position: null, link: false, own: null, pre: false }

/** One word style for a look, as D2243 maps them; a claudia document's own id first. One word style per character
 *  (D2241): a link's look before Code, Raised and Lowered, then Strong before Emphasis. */
function styleOf(look: Look): string | null {
  if (look.own) return look.own
  if (look.link) return LINK_WORD_STYLE
  if (look.mono) return CODE
  if (look.position === 'super') return RAISED
  if (look.position === 'sub') return LOWERED
  if (look.bold) return STRONG
  if (look.italic) return EMPHASIS
  return null
}

/** The declarations of a `style` attribute, names in lower case. */
function declarations(style: string | undefined): Record<string, string> {
  const out: Record<string, string> = {}
  for (const part of (style ?? '').split(';')) {
    const at = part.indexOf(':')
    if (at > 0) out[part.slice(0, at).trim().toLowerCase()] = part.slice(at + 1).trim().toLowerCase()
  }
  return out
}

const isBoldWeight = (v: string) => v === 'bold' || v === 'bolder' || (Number(v) >= 600 && Number(v) <= 1000)
const isClear = (v: string) => /^(transparent|none|initial|inherit|white|#fff(fff)?|rgba?\(255,\s*255,\s*255(,\s*1)?\)|rgba\(.*,\s*0\))$/.test(v)

/** The attribute of that element that says the copy was made in this browser: its token (`copyToken`). A page that
 *  writes claudia's markers itself has no token, so it adds no word style to a document (D2243: a paste from
 *  outside never makes one); the ids still name the word styles a document has. */
export const COPY_TOKEN_ATTR = 'data-claudia-copy'
const TOKEN_KEY = 'claudia.copy-token'

/** This browser's token for its own copies (made once, kept in the browser). */
export function copyToken(): string {
  let token = rememberedText(TOKEN_KEY)
  if (!token) {
    token = globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`
    remember(TOKEN_KEY, token)
  }
  return token
}

/** Read pasted HTML: its words with their word styles, and what was dropped. Word style definitions are kept only from
 *  a copy whose token is `token`, one this browser made. */
export function pastedWords(root: PasteNode, token = ''): PastedWords {
  let text = ''
  const looks: (string | null)[] = []
  const kept: string[] = []
  const dropped = { colours: new Set<string>(), sizes: new Set<string>(), fonts: new Set<string>(), highlights: new Set<string>() }
  let styles: PastedStyle[] = []

  // the last character put, kept apart: reading it off the text being built would copy the whole text each time
  let last = ''
  const put = (chars: string, look: Look) => {
    const style = styleOf(look)
    for (const c of chars) {
      text += c
      last = c
      for (let k = 0; k < c.length; k++) looks.push(c === '\n' ? null : style)
    }
    if (style && chars.trim() && !kept.includes(style)) kept.push(style)
  }
  const newline = () => {
    if (last && last !== '\n') put('\n', PLAIN)
  }

  const walk = (node: PasteNode, look: Look) => {
    if ('text' in node) {
      const lines = node.text.replace(/\r\n?/g, '\n') // (a page served with CRLF line ends)
      const words = look.pre ? lines : lines.replace(/\s+/g, ' ')
      // a space at the start of a line, or after a space, is not a word's
      put(look.pre ? words : last === '' || /\s/.test(last) ? words.replace(/^ /, '') : words, look)
      return
    }
    const tag = node.tag.toLowerCase()
    if (tag === 'meta' && node.attrs.name === WORD_STYLES_META) {
      if (!token || node.attrs[COPY_TOKEN_ATTR] !== token) return // not a copy of this browser's: no word style is added
      try {
        const found = JSON.parse(node.attrs.content ?? '[]') as unknown
        if (Array.isArray(found)) styles = found.filter((x): x is PastedStyle => !!x && typeof x === 'object' && typeof (x as PastedStyle).id === 'string')
      } catch {
        /* a copy that says nothing readable about its word styles brings none */
      }
      return
    }
    if (tag === 'script' || tag === 'style' || tag === 'title') return // (the head is read for claudia's own meta)
    if (tag === 'br') return put('\n', PLAIN)
    const css = declarations(node.attrs.style)
    const next: Look = { ...look }
    if (tag === 'b' || tag === 'strong') next.bold = true
    if (tag === 'i' || tag === 'em' || tag === 'cite' || tag === 'dfn') next.italic = true
    if (tag === 'code' || tag === 'kbd' || tag === 'samp' || tag === 'tt' || tag === 'pre') next.mono = true
    if (tag === 'pre') next.pre = true
    if (tag === 'sup') next.position = 'super'
    if (tag === 'sub') next.position = 'sub'
    if (tag === 'a' && node.attrs.href) next.link = true
    if (css['font-weight']) next.bold = isBoldWeight(css['font-weight']) // (Google Docs wraps all in <b style="font-weight:normal">)
    if (css['font-style']) next.italic = /italic|oblique/.test(css['font-style'])
    if (css['vertical-align'] === 'super' || css['vertical-align'] === 'sub') next.position = css['vertical-align']
    if (css['font-family']) {
      if (/mono|courier|consolas|menlo/.test(css['font-family'])) next.mono = true
      else dropped.fonts.add(css['font-family'])
    }
    const own = node.attrs[WORD_STYLE_ATTR]
    if (own !== undefined) next.own = own || null
    // what a paste does not keep: counted for the note (the link's own colour is the look of a link, kept as Link)
    if (css.color && !next.link && !next.own) dropped.colours.add(css.color)
    if (css['font-size'] && !next.own) dropped.sizes.add(css['font-size'])
    if (HEADINGS.test(tag)) dropped.sizes.add(tag)
    const highlight = css['background-color'] ?? css.background
    if (tag === 'mark') dropped.highlights.add('mark')
    else if (highlight && !isClear(highlight)) dropped.highlights.add(highlight)
    const block = BLOCKS.has(tag)
    if (block) newline()
    // the cells of a table row apart, as the clipboard's own text has them
    if (CELLS.has(tag) && last && last !== '\n' && last !== '\t') put('\t', PLAIN)
    for (const child of node.children) walk(child, next)
    if (block) newline()
  }
  walk(root, PLAIN)

  // no line breaks around the words, no empty lines, and none of the spaces a line ends in
  // which spaces end a line (only spaces up to a line break or the end), found in one pass from the end
  const ending: boolean[] = new Array(text.length).fill(false)
  for (let i = text.length - 1, atEnd = true; i >= 0; i--) {
    if (text[i] === '\n') atEnd = true
    else if (text[i] !== ' ') atEnd = false
    else ending[i] = atEnd
  }
  const keptChars: string[] = []
  const shown: (string | null)[] = []
  for (let i = 0; i < text.length; i++) {
    if (ending[i]) continue
    if (text[i] === '\n' && (keptChars.length === 0 || keptChars.at(-1) === '\n')) continue
    keptChars.push(text[i]!)
    shown.push(looks[i] ?? null)
  }
  while (keptChars.at(-1) === '\n') {
    keptChars.pop()
    shown.pop()
  }
  const words = keptChars.join('')
  return {
    text: words,
    stretches: stretchesOf(shown),
    styles: styles.filter((s) => kept.includes(s.id)),
    kept,
    dropped: { colours: dropped.colours.size, sizes: dropped.sizes.size, fonts: dropped.fonts.size, highlights: dropped.highlights.size },
  }
}

/** One look per character as `[length, look]` one after the other. */
function stretchesOf(looks: readonly (string | null)[]): [number, string | null][] {
  const out: [number, string | null][] = []
  for (const look of looks) {
    const last = out.at(-1)
    if (last && last[1] === look) last[0]++
    else out.push([1, look])
  }
  return out
}

/** Whether a paste brings anything but plain words: then it goes with its word styles, and the note says so. */
export const hasLooks = (p: PastedWords): boolean => p.kept.length > 0 || Object.values(p.dropped).some((n) => n > 0)

/** The page's parsed HTML as a `PasteNode` (the paste's `text/html`, through `DOMParser`). */
export function fromDom(node: Node): PasteNode {
  if (node.nodeType === 3) return { text: node.textContent ?? '' }
  const el = node as Element
  const attrs: Record<string, string> = {}
  for (const a of Array.from(el.attributes ?? [])) attrs[a.name.toLowerCase()] = a.value
  return { tag: el.tagName ?? 'div', attrs, children: Array.from(node.childNodes).filter((c) => c.nodeType === 1 || c.nodeType === 3).map(fromDom) }
}

// ------------------------------------------------------------------------------------------------ copying
const escape = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

/** Words with their word styles as HTML for the clipboard: a paragraph per line; each styled stretch the element other
 *  programs understand (`<strong>`, `<em>`, …) carrying claudia's own id; and what the word styles are, for another
 *  claudia document to add the ones it lacks (D2243). */
export function copiedHtml(text: string, stretches: readonly [number, string | null][], styles: Readonly<Record<string, StyleView>>, token = ''): string {
  const used = [...new Set(stretches.map(([, s]) => s).filter((s): s is string => !!s))]
  const described: PastedStyle[] = used.flatMap((id) => (styles[id] ? [{ id, name: styles[id].name, purpose: styles[id].purpose, css: styles[id].css }] : []))
  const lines: string[] = ['']
  let at = 0
  for (const [length, style] of stretches) {
    const part = text.slice(at, at + length)
    at += length
    part.split('\n').forEach((piece, i) => {
      if (i > 0) lines.push('')
      if (!piece) return
      const tag = style ? wordTag(style) : ''
      lines[lines.length - 1] += style ? `<${tag} ${WORD_STYLE_ATTR}="${escape(style)}">${escape(piece)}</${tag}>` : escape(piece)
    })
  }
  const meta = described.length ? `<meta name="${WORD_STYLES_META}" ${COPY_TOKEN_ATTR}="${escape(token)}" content="${escape(JSON.stringify(described))}">` : ''
  return meta + lines.map((l) => `<p>${l}</p>`).join('')
}

// ------------------------------------------------------------------------------------------------ sending and saying
/** What goes with words to `replace_text` besides them (D2242, D2243). */
export interface WordsWith {
  word_style?: string | false
  word_styles?: [number, string | null][]
  styles?: PastedStyle[]
}

/** Stretches counted in UTF-16 units as the server counts them, in code points. */
export function toPoints(text: string, stretches: readonly [number, string | null][]): [number, string | null][] {
  let at = 0
  return stretches.map(([n, style]) => {
    const points = pointOf(text.slice(at, at + n), n)
    at += n
    return [points, style]
  })
}

/** The note under a paste (ws-4): which word styles it kept, and what it did not keep, counted. */
export function pastedNote(words: PastedWords, nameOf: (id: string) => string): string {
  const kept = words.kept.map(nameOf).join(' · ')
  const { colours, sizes, fonts, highlights } = words.dropped
  const lost = [
    colours && (colours === 1 ? t('1 colour') : t('{count} colours', { count: colours })),
    sizes && (sizes === 1 ? t('1 size') : t('{count} sizes', { count: sizes })),
    fonts && (fonts === 1 ? t('1 font') : t('{count} fonts', { count: fonts })),
    highlights && (highlights === 1 ? t('1 highlight') : t('{count} highlights', { count: highlights })),
  ].filter(Boolean).join(', ')
  if (kept && lost) return t('Pasted. Kept as word styles: {kept}. Not kept: {lost}.', { kept, lost })
  if (kept) return t('Pasted. Kept as word styles: {kept}.', { kept })
  return t('Pasted. Not kept: {lost}.', { lost })
}
