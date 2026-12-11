// Word styles on the page (E9.35, D2241, D2242): what element their words are, the CSS they are drawn in inside their
// paragraph, and when a word style would not stand out from a paragraph style it sits in.
import { describe, expect, it } from 'vitest'
import type { Paragraph } from '~/lib/paragraphs'
import type { StyleView } from '~/lib/style-css'
import { hiddenIn, hiddenWords, looksTheSame, rowValue, wordCeiling, wordDescription, wordRows, wordStyleAction, wordStyleChoices, wordStyleCss, wordStyleUses, wordTag } from '~/lib/word-styles'

const style = (id: string, kind: string, resolved: Record<string, string>, name = id): StyleView => ({
  id,
  name,
  purpose: '',
  based_on: null,
  css: resolved,
  computed: resolved,
  resolved,
  to_name: false,
  kind,
})

const STYLES: Record<string, StyleView> = {
  body: style('body', 'paragraph', { 'font-family': 'Inter', 'font-weight': '400' }, 'Body'),
  heading: style('heading', 'paragraph', { 'font-family': 'Inter', 'font-weight': '700' }, 'Heading'),
  aside: style('aside', 'paragraph', { 'font-family': 'Inter', 'font-style': 'italic' }, 'Aside'),
  emphasis: style('emphasis', 'word', { 'font-style': 'opposite' }, 'Emphasis'),
  strong: style('strong', 'word', { 'font-weight': '700' }, 'Strong'),
  product: style('product', 'word', { 'font-variant-caps': 'small-caps' }, 'Product name'),
}

const para = (id: string, styleId: string, runs: Paragraph['runs']): Paragraph => ({ id, style: styleId, text: 'x'.repeat(runs.reduce((n, r) => n + r[0], 0)), runs })

describe('the element of styled words', () => {
  it('draws the built-ins as what they mean, and any other word style as a span a screen reader names', () => {
    expect(['emphasis', 'strong', 'code', 'raised', 'lowered', 'small-caps'].map(wordTag)).toEqual(['em', 'strong', 'code', 'sup', 'sub', 'span'])
    expect(wordDescription('emphasis', STYLES)).toBeUndefined()
    expect(wordDescription('product', STYLES)).toBe('Product name')
  })
})

describe('the CSS of styled words', () => {
  it('turns the opposite slant into what it comes to inside the paragraph', () => {
    expect(wordStyleCss({ 'font-style': 'opposite' }, {})).toEqual({ 'font-style': 'italic' })
    expect(wordStyleCss({ 'font-style': 'opposite' }, { 'font-style': 'italic' })).toEqual({ 'font-style': 'normal' })
  })

  it('draws raised and lowered words as the printed page does, keeping the line as high as it was', () => {
    expect(wordStyleCss({ 'font-variant-position': 'super' }, {})).toEqual({ 'font-size': '70%', 'vertical-align': '0.5em', 'line-height': '0' })
    expect(wordStyleCss({ 'font-variant-position': 'sub' }, {})['vertical-align']).toBe('-0.286em')
  })
})

describe('a word style that would not show', () => {
  it('looks the same where the paragraph already has its look', () => {
    expect(looksTheSame(STYLES.strong!.resolved, STYLES.heading!.resolved)).toBe(true)
    expect(looksTheSame(STYLES.strong!.resolved, STYLES.body!.resolved)).toBe(false)
    // the opposite slant always shows
    expect(looksTheSame(STYLES.emphasis!.resolved, STYLES.aside!.resolved)).toBe(false)
    expect(looksTheSame({ 'font-weight': 'bold' }, { 'font-weight': '700' })).toBe(true)
  })

  it('names the paragraph styles a word style is used in and does not show, and the other way round', () => {
    const paragraphs = [para('a', 'body', [[2, 'ann', null], [3, 'ann', null, null, 'strong']]), para('b', 'heading', [[3, 'ann', null, null, 'strong'], [2, 'ann', null, null, 'emphasis']])]
    expect(hiddenIn('strong', paragraphs, STYLES).map((s) => s.id)).toEqual(['heading'])
    expect(hiddenIn('emphasis', paragraphs, STYLES)).toEqual([])
    expect(hiddenWords('heading', paragraphs, STYLES).map((s) => s.id)).toEqual(['strong'])
    expect(hiddenWords('body', paragraphs, STYLES)).toEqual([])
  })
})

describe('what the Word style button offers', () => {
  it('offers None first, then the word styles the server lists, the hidden ones left out, each in its look and with its key', () => {
    const styles: Record<string, StyleView> = {
      ...STYLES,
      code: style('code', 'word', { 'font-family': 'monospace' }, 'Code'),
      raised: style('raised', 'word', { 'font-variant-position': 'super' }, 'Raised'),
      gone: { ...style('gone', 'word', {}, 'Gone'), hidden: true },
    }
    const choices = wordStyleChoices(styles, { name: 'None', purpose: 'the paragraph’s own look' })
    expect(choices.map((c) => c.id)).toEqual([null, 'emphasis', 'strong', 'product', 'code', 'raised'])
    expect(choices.find((c) => c.id === 'emphasis')).toMatchObject({ css: { 'font-style': 'italic' }, key: expect.stringMatching(/I$/) })
    expect(choices[0]!.key).toBeDefined()
    // a document's own word style has no key, and a raised one is not drawn smaller or higher in the list
    expect(choices.find((c) => c.id === 'product')!.key).toBeUndefined()
    expect(choices.find((c) => c.id === 'raised')!.css).toEqual({})
  })

  it('names the menu entry of each built-in and of None', () => {
    expect([null, 'emphasis', 'foreign-word', 'product'].map(wordStyleAction)).toEqual(['format.word-style.none', 'format.word-style.emphasis', 'format.word-style.foreign-word', undefined])
  })
})

describe('word styles in All styles', () => {
  it('counts one use per stretch of styled words, whoever wrote them', () => {
    const paragraphs = [
      para('a', 'body', [[2, 'ann', null], [3, 'ann', null, null, 'strong'], [2, 'bob', null, null, 'strong'], [1, 'ann', null], [2, 'ann', null, null, 'strong']]),
      para('b', 'body', [[4, 'ann', null, null, 'emphasis']]),
    ]
    expect(wordStyleUses(paragraphs)).toEqual({ strong: 2, emphasis: 1 })
  })

  it('says past six word styles in use which are used least, Link and unused ones not counted', () => {
    const many: Record<string, StyleView> = Object.fromEntries(['a', 'b', 'c', 'd', 'e', 'f', 'g', 'link', 'unused'].map((id) => [id, style(id, 'word', {}, id.toUpperCase())]))
    const uses = { a: 9, b: 1, c: 5, d: 4, e: 3, f: 2, link: 1 }
    expect(wordCeiling(many, uses)).toBeNull() // six in use: a to f
    expect(wordCeiling(many, { ...uses, g: 7 })).toEqual({ count: 7, least: [{ id: 'b', name: 'B', uses: 1 }, { id: 'f', name: 'F', uses: 2 }], mergeable: { id: 'b', name: 'B', uses: 1 } })
    // a built-in can only be hidden, so the least used of the document's own is the one offered to merge
    const builtIns = { ...many, b: { ...many.b!, origin: 'builtin' as const }, f: { ...many.f!, origin: 'builtin' as const } }
    expect(wordCeiling(builtIns, { ...uses, g: 7 })!.mergeable).toEqual({ id: 'e', name: 'E', uses: 3 })
  })

  it('offers each property a word style may set, starting on the paragraph’s, and reads what it sets', () => {
    const rows = wordRows((s) => s)
    expect(rows.map((r) => r.property)).toEqual(['font-weight', 'font-style', 'font-family', 'font-variant-caps', 'font-variant-position', 'text-decoration'])
    expect(rows.every((r) => r.choices[0]!.value === null)).toBe(true)
    expect(rowValue({ 'font-weight': 'bold' }, 'font-weight')).toBe('700')
    expect(rowValue({ 'font-style': 'opposite' }, 'font-style')).toBe('opposite')
    expect(rowValue({}, 'text-decoration')).toBeNull()
  })
})
