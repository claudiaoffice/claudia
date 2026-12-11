/**
 * How one paragraph's text looks, in resolved form: one face, one size, one colour (claudia keeps one style per
 * paragraph, D300ff), and how some of its words look in a word style laid over it (D2241). Lengths in mpt.
 * {@link paragraphStyleFromCss} and {@link wordLookFromCss} in `css.ts` make them from a style's CSS.
 *
 * @module
 */
import type { FaceRef } from '../fonts/fontset'

/** A colour as 0…255 red, green, blue and alpha. */
export interface Rgba {
  r: number
  g: number
  b: number
  a: number
}

export type TextAlign = 'left' | 'right' | 'center' | 'justify'

export interface ParagraphStyle {
  face: FaceRef
  /** font size, mpt */
  size: number
  /** height of one line box, mpt (CSS `line-height` resolved) */
  lineHeight: number
  align: TextAlign
  indentLeft: number
  indentRight: number
  /** extra indent of the first line (CSS `text-indent`), may be negative */
  firstLine: number
  spaceBefore: number
  spaceAfter: number
  color: Rgba
  /** extra space after every glyph cluster, mpt (CSS `letter-spacing`) */
  letterSpacing: number
  /** extra width of every space, mpt (CSS `word-spacing`) */
  wordSpacing: number
  underline: boolean
  strike: boolean
  /** `nowrap`: the paragraph is one line (it may overflow); `pre-wrap`: spaces are kept as typed */
  whiteSpace: 'normal' | 'nowrap' | 'pre-wrap'
  /** keep the paragraph's last line on the page of the next paragraph's first line (headings) */
  keepWithNext: boolean
  /** the least number of lines left at the foot of a page / carried to the next one */
  orphans: number
  widows: number
  /** BCP 47 language of the text, given to the shaper */
  language?: string
  /**
   * CSS `hyphens`: `none` never breaks a word with a hyphen; `manual` (the default) breaks it only at a soft hyphen
   * (U+00AD) typed into it; `auto` also where the language's patterns allow (D912)
   */
  hyphens?: 'none' | 'manual' | 'auto'
}

/**
 * How some words of a paragraph look, in resolved form: a word style (D2241) laid over the paragraph's style, its
 * relative slant and weight already turned into the face they ask for. Raised and lowered words are drawn smaller and
 * moved off the baseline by `rise` (mpt, up is positive); small caps take the font's own small capitals where it has
 * them, and are made of smaller capitals where it does not. The line keeps the paragraph's height: a word look never
 * moves the lines apart.
 */
export interface WordLook {
  face: FaceRef
  /** font size, mpt */
  size: number
  color: Rgba
  underline: boolean
  strike: boolean
  /** how far the words are moved up off the baseline, mpt (negative: down) */
  rise: number
  smallCaps: boolean
}

/** A stretch of a paragraph's text (`[start, end)`, UTF-16 offsets) in a {@link WordLook}. */
export interface StyledWords {
  start: number
  end: number
  look: WordLook
}

/** Raised and lowered words are this much of the paragraph's size, and so are made-up small capitals (the browsers'
 *  own scale for both). */
export const SCRIPT_SCALE = 0.7
/** How far raised words go up, and lowered words down, in the paragraph's em. */
export const RAISE_EM = 0.35
export const LOWER_EM = 0.2

/** How raised (`super`) or lowered (`sub`) words are made, for `font-variant-position`: their size as a share of the
 *  paragraph's, and how far they move, in the paragraph's em (up is positive). `null` for words on the line. The
 *  layout and the editor both draw them by this, whatever the font has. */
export function scriptOf(position: string | undefined): { scale: number; rise: number } | null {
  const p = (position ?? '').trim().toLowerCase()
  if (p === 'super') return { scale: SCRIPT_SCALE, rise: RAISE_EM }
  if (p === 'sub') return { scale: SCRIPT_SCALE, rise: -LOWER_EM }
  return null
}

export const BLACK: Rgba = { r: 0, g: 0, b: 0, a: 255 }

/** A style with every optional part at its default, for tests and simple callers. */
export function paragraphStyle(face: FaceRef, size: number, rest: Partial<ParagraphStyle> = {}): ParagraphStyle {
  return {
    face,
    size,
    lineHeight: Math.round(size * 1.2),
    align: 'left',
    indentLeft: 0,
    indentRight: 0,
    firstLine: 0,
    spaceBefore: 0,
    spaceAfter: 0,
    color: BLACK,
    letterSpacing: 0,
    wordSpacing: 0,
    underline: false,
    strike: false,
    whiteSpace: 'normal',
    keepWithNext: false,
    orphans: 2,
    widows: 2,
    ...rest,
  }
}
