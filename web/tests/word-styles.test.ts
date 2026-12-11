// Word styles on the page (E9.35, D2241, D2242): what element their words are, the CSS they are drawn in inside their
// paragraph, and when a word style would not stand out from a paragraph style it sits in.
import { describe, expect, it } from 'vitest'
import type { Paragraph } from '~/lib/paragraphs'
import type { StyleView } from '~/lib/style-css'
import { hiddenIn, hiddenWords, looksTheSame, wordDescription, wordStyleCss, wordTag } from '~/lib/word-styles'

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
