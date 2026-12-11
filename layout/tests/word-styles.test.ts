// Words in a word style (E9.35, D2241): shaped and drawn in the look the style gives them over their paragraph's, the
// relative slant and weight resolved against the paragraph's, and the lines kept as high as the paragraph's.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { beforeAll, describe, expect, it } from 'vitest'
import { fontsNeeded, layoutText, type TextDocument, type TextParagraph, type TextStyle } from '../src/apps/composes'
import { walk, type GlyphRun, type PathItem } from '../src/display/list'
import { faceId, type FontSet } from '../src/fonts/fontset'
import type { FontResolver } from '../src/fonts/resolve'
import { relativeWeight, wordCss, wordLookFromCss } from '../src/text/css'
import { layoutParagraph } from '../src/text/paragraph'
import { paragraphStyle, RAISE_EM, SCRIPT_SCALE, type WordLook } from '../src/text/style'
import { here } from './helpers'
import { world } from './world'

let fonts: FontSet
let resolver: FontResolver
beforeAll(async () => ({ fonts, resolver } = await world()))

const STYLES: TextStyle[] = JSON.parse(readFileSync(join(here, 'composes-styles.json'), 'utf8'))
const A4 = { paper: 'a4', width: 595276, height: 841890, orientation: 'portrait' as const, margins: [56693, 56693, 56693, 56693] as [number, number, number, number], page_numbers: false }

const doc = (paragraphs: TextParagraph[], styles: TextStyle[] = STYLES): TextDocument => ({ paragraphs, styles, page: A4, language: 'en' })
const runsOf = (d: TextDocument): GlyphRun[] => layoutText(d, fonts, resolver).list.pages.flatMap((p) => [...walk(p.items)].filter((r): r is GlyphRun => r.kind === 'glyphs'))
const face = (family: string, weight: number, italic: boolean) => resolver.resolve(family, weight, italic, 12000)!.face

describe('a word style over its paragraph', () => {
  it('turns the opposite slant into italic in an upright paragraph and upright in an italic one', () => {
    expect(wordCss({ 'font-style': 'opposite' }, {})).toEqual({ 'font-style': 'italic' })
    expect(wordCss({ 'font-style': 'opposite' }, { 'font-style': 'italic' })).toEqual({ 'font-style': 'normal' })
    expect(wordCss({ color: '#5B4BC4' }, { 'font-style': 'italic' })).toEqual({ color: '#5B4BC4' })
  })

  it('makes bolder one step heavier than the paragraph, as CSS does', () => {
    expect(relativeWeight('bolder', 300)).toBe(400)
    expect(relativeWeight('bolder', 400)).toBe(700)
    expect(relativeWeight('bolder', 700)).toBe(900)
    expect(wordCss({ 'font-weight': 'bolder' }, { 'font-weight': '700' })).toEqual({ 'font-weight': '900' })
  })

  it('draws raised words smaller and higher, in the paragraph colour', () => {
    const around = paragraphStyle(face('Inter', 400, false), 12000)
    const got = wordLookFromCss({ 'font-variant-position': 'super' }, { 'font-family': 'Inter' }, around, resolver)!
    expect(got.look.size).toBe(Math.round(12000 * SCRIPT_SCALE))
    expect(got.look.rise).toBe(Math.round(12000 * RAISE_EM))
    expect(got.look.color).toEqual(around.color)
    const lowered = wordLookFromCss({ 'font-variant-position': 'sub' }, { 'font-family': 'Inter' }, around, resolver)!
    expect(lowered.look.rise).toBeLessThan(0)
  })
})

describe('a paragraph with styled words', () => {
  const upright = () => face('Inter', 400, false)
  const look = (rest: Partial<WordLook> = {}): WordLook => ({ face: face('Inter', 400, true), size: 12000, color: { r: 91, g: 75, b: 196, a: 255 }, underline: false, strike: false, rise: 0, smallCaps: false, ...rest })

  it('lays out the same as before when no word is styled', () => {
    const style = paragraphStyle(upright(), 12000)
    const text = 'The quick brown fox jumps over the lazy dog, again and again and again.'
    expect(layoutParagraph(fonts, style, text, 200000, { styled: [] })).toEqual(layoutParagraph(fonts, style, text, 200000))
  })

  it('places a word styled in part as one word per look, each standing for its own letters', () => {
    const style = paragraphStyle(upright(), 12000)
    const styled = { start: 2, end: 8, look: look() }
    const layout = layoutParagraph(fonts, style, 'unbelievable words', 400000, { styled: [styled] })
    const words = layout.lines[0]!.words
    expect(words.map((w) => [w.text, w.offset, w.length, w.styled === styled])).toEqual([
      ['un', 0, 2, false],
      ['believ', 2, 6, true],
      ['able', 8, 4, false],
      ['words', 13, 5, false],
    ])
    // the pieces touch: one word on the line
    expect(words[1]!.x).toBe(words[0]!.x + words[0]!.w)
    expect(words[2]!.x).toBe(words[1]!.x + words[1]!.w)
  })

  it('keeps the line as high as the paragraph’s, however big the styled words', () => {
    const style = paragraphStyle(upright(), 12000)
    const plain = layoutParagraph(fonts, style, 'one two three', 400000)
    const raised = layoutParagraph(fonts, style, 'one two three', 400000, { styled: [{ start: 4, end: 7, look: look({ rise: 4000, size: 8400 }) }] })
    expect(raised.height).toBe(plain.height)
    expect(raised.lines[0]!.baseline).toBe(plain.lines[0]!.baseline)
  })

  it('keeps the letters typed in made-up small caps', () => {
    const style = paragraphStyle(upright(), 12000)
    const layout = layoutParagraph(fonts, style, 'Nasa said', 400000, { styled: [{ start: 0, end: 4, look: look({ face: upright(), smallCaps: true }) }] })
    const word = layout.lines[0]!.words[0]!
    expect(word.text).toBe('Nasa')
    expect(word.chars.join('')).toBe('Nasa')
    // smaller capitals than a capital N: the word is narrower than "NASA" set in full capitals
    const caps = layoutParagraph(fonts, style, 'NASA', 400000).lines[0]!.words[0]!
    expect(word.w).toBeLessThan(caps.w)
  })
})

describe('styled words in print', () => {
  const words = 'Read this, not that.'
  const emphasis: TextParagraph = { id: 'a', style: 'body', text: words, wordStyles: [{ start: 5, end: 9, style: 'emphasis' }] }

  it('draws Emphasis in the italic face of the paragraph’s family, and the rest upright', () => {
    const runs = runsOf(doc([emphasis]))
    const byText = new Map(runs.map((r) => [r.text, faceId(r.face)]))
    expect(byText.get('this,')).toBeUndefined() // the comma is not styled: a word of its own
    const italic = runs.find((r) => r.text === 'this')!
    const upright = runs.find((r) => r.text === 'Read')!
    expect(faceId(italic.face)).toBe(faceId(face('Inter', 400, true)))
    expect(faceId(upright.face)).toBe(faceId(face('Inter', 400, false)))
  })

  it('draws Emphasis upright inside an italic paragraph', () => {
    const styles = STYLES.map((s) => (s.id === 'body' ? { ...s, resolved: { ...s.resolved, 'font-style': 'italic' } } : s))
    const runs = runsOf(doc([emphasis], styles))
    expect(faceId(runs.find((r) => r.text === 'this')!.face)).toBe(faceId(face('Inter', 400, false)))
    expect(faceId(runs.find((r) => r.text === 'Read')!.face)).toBe(faceId(face('Inter', 400, true)))
  })

  it('asks for the fonts the styled words need', () => {
    const code: TextParagraph = { id: 'b', style: 'body', text: 'Run make now.', wordStyles: [{ start: 4, end: 8, style: 'code' }] }
    const needed = fontsNeeded(doc([emphasis, code]), resolver)
    expect(needed).toContain(face('Inter', 400, true).sha256)
    expect(needed.some((h) => h !== face('Inter', 400, true).sha256 && h !== face('Inter', 400, false).sha256)).toBe(true)
  })

  it('underlines a Link’s words, the space between them too, in its colour, and nothing else', () => {
    const link: TextParagraph = { id: 'c', style: 'body', text: 'See the manual pages here.', wordStyles: [{ start: 8, end: 20, style: 'link' }] }
    const out = layoutText(doc([link]), fonts, resolver)
    const items = out.list.pages.flatMap((p) => [...walk(p.items)])
    const runs = items.filter((r): r is GlyphRun => r.kind === 'glyphs')
    const bars = items.filter((r): r is PathItem => r.kind === 'path' && r.fill !== null && 'b' in r.fill && r.fill.b === 196)
    expect(bars).toHaveLength(1)
    const manual = runs.find((r) => r.text === 'manual')!
    const pages = runs.find((r) => r.text === 'pages')!
    expect(manual.color).toEqual({ r: 91, g: 75, b: 196, a: 255 })
    expect(runs.find((r) => r.text === 'See')!.color).not.toEqual(manual.color)
    const xs = bars[0]!.ops.flatMap((op) => (op[0] === 'Z' ? [] : [op[1] as number]))
    // from the first letter of "manual" to past the start of "pages": the space between them is underlined too
    expect(Math.min(...xs)).toBe(manual.x)
    expect(Math.max(...xs)).toBeGreaterThan(pages.x)
    expect(Math.max(...xs)).toBeLessThan(runs.find((r) => r.text === 'here.')!.x)
  })

  it('draws Raised words higher than the words around them', () => {
    const raised: TextParagraph = { id: 'd', style: 'body', text: 'E = mc2 holds.', wordStyles: [{ start: 6, end: 7, style: 'raised' }] }
    const runs = runsOf(doc([raised]))
    const two = runs.find((r) => r.text === '2')!
    const mc = runs.find((r) => r.text === 'mc')!
    expect(two.y).toBeLessThan(mc.y)
    expect(two.size).toBeLessThan(mc.size)
  })

  it('draws the words of a word style the document lacks as their paragraph’s', () => {
    const lost: TextParagraph = { id: 'e', style: 'body', text: 'Plain words here.', wordStyles: [{ start: 6, end: 11, style: 'gone' }] }
    expect(runsOf(doc([lost])).map((r) => r.text)).toEqual(runsOf(doc([{ id: 'e', style: 'body', text: 'Plain words here.' }])).map((r) => r.text))
  })
})
