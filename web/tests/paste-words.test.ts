// Words with a look, pasted and copied (E9.35, D2243): five known looks become built-in word styles, the rest is
// dropped and counted, and a copy from claudia carries its word styles by id with what they are.
import { describe, expect, it } from 'vitest'
import type { StyleView } from '~/lib/style-css'
import { COPY_TOKEN_ATTR, copiedHtml, hasLooks, pastedWords, type PasteNode, WORD_STYLE_ATTR, WORD_STYLES_META } from '~/lib/paste-words'

const el = (tag: string, attrs: Record<string, string>, ...children: (PasteNode | string)[]): PasteNode => ({
  tag,
  attrs,
  children: children.map((c) => (typeof c === 'string' ? { text: c } : c)),
})

/** The words a paste brings, each stretch with its word style. */
const shown = (p: ReturnType<typeof pastedWords>) => {
  let at = 0
  return p.stretches.map(([n, style]) => [p.text.slice(at, (at += n)), style])
}

describe('a paste from a web page (ws-4)', () => {
  const page = el(
    'body',
    {},
    el('h1', { style: 'color: #c0392b; font-size: 28px' }, 'Record nights'),
    el(
      'p',
      {},
      'Frankfurt counted ',
      el('b', {}, '34 tropical nights'),
      ' in 2024, ',
      el('i', {}, 'far'),
      ' more than the CO',
      el('sub', {}, '2'),
      el('span', { style: 'color: #2980b9' }, ' models'),
      ' predicted (',
      el('a', { href: 'https://example.org/data', style: 'color: #2980b9' }, 'see the data'),
      ').',
    ),
    el('p', { style: 'font-family: Georgia; background-color: yellow' }, 'Highlighted in yellow by the editor.'),
  )

  it('keeps bold, italic, subscript and a link’s look as word styles, a paragraph per block', () => {
    const p = pastedWords(page)
    expect(p.text).toBe('Record nights\nFrankfurt counted 34 tropical nights in 2024, far more than the CO2 models predicted (see the data).\nHighlighted in yellow by the editor.')
    expect(shown(p).filter(([, s]) => s)).toEqual([
      ['34 tropical nights', 'strong'],
      ['far', 'emphasis'],
      ['2', 'lowered'],
      ['see the data', 'link'],
    ])
    expect(p.kept).toEqual(['strong', 'emphasis', 'lowered', 'link'])
  })

  it('drops colours, sizes, fonts and highlights, and counts them for the note', () => {
    expect(pastedWords(page).dropped).toEqual({ colours: 2, sizes: 2, fonts: 1, highlights: 1 })
    expect(hasLooks(pastedWords(page))).toBe(true)
  })

  it('keeps no look where a page says normal, as Google Docs wraps everything in <b style="font-weight:normal">', () => {
    const p = pastedWords(el('b', { style: 'font-weight: normal' }, 'plain ', el('span', { style: 'font-weight: 700' }, 'bold'), ' plain'))
    expect(shown(p)).toEqual([
      ['plain ', null],
      ['bold', 'strong'],
      [' plain', null],
    ])
  })

  it('gives each character one word style: Code before Strong, a link before both', () => {
    const p = pastedWords(el('p', {}, el('b', {}, el('code', {}, 'make'), ' it'), ' ', el('a', { href: '#x' }, el('b', {}, 'here'))))
    expect(shown(p)).toEqual([
      ['make', 'code'],
      [' it', 'strong'],
      [' ', null],
      ['here', 'link'],
    ])
  })

  it('keeps the cells of a table row apart, as the clipboard’s own text does', () => {
    const p = pastedWords(el('table', {}, el('tr', {}, el('th', {}, el('b', {}, 'Name')), el('td', {}, 'Age')), el('tr', {}, el('td', {}, 'Ann'), el('td', {}, '42'))))
    expect(p.text).toBe('Name\tAge\nAnn\t42')
    expect(shown(p)[0]).toEqual(['Name', 'strong'])
  })

  it('turns the line ends of a page served with CRLF into line breaks, in a code block too', () => {
    expect(pastedWords(el('pre', {}, 'one\r\ntwo')).text).toBe('one\ntwo')
  })

  it('reads a long paste in one pass', () => {
    const long = el('p', {}, ...Array.from({ length: 20000 }, (_, i) => (i % 2 ? el('b', {}, 'bold ') : 'plain words  ')))
    const started = performance.now()
    pastedWords(long)
    expect(performance.now() - started).toBeLessThan(1000)
  })

  it('brings plain words as they are, with nothing to say', () => {
    const p = pastedWords(el('p', {}, 'just   words\n here '))
    expect(p.text).toBe('just words here')
    expect(hasLooks(p)).toBe(false)
  })
})

describe('copying and pasting between claudia documents', () => {
  const style = (id: string, name: string, css: Record<string, string>): StyleView => ({ id, name, purpose: 'a term', based_on: null, css, computed: css, resolved: css, to_name: false, kind: 'word' })
  const styles = { strong: style('strong', 'Strong', { 'font-weight': 'bolder' }), 'key-term': style('key-term', 'Key term', { color: '@accent' }) }

  it('writes the elements other programs read and claudia’s own ids, and reads them back the same', () => {
    const html = copiedHtml('a Key term\nis strong', [[2, null], [8, 'key-term'], [4, null], [6, 'strong']], styles, 'this-browser')
    expect(html).toContain(`<strong ${WORD_STYLE_ATTR}="strong">strong</strong>`)
    expect(html).toContain(`<span ${WORD_STYLE_ATTR}="key-term">Key term</span>`)
    expect(html).toContain(`<meta name="${WORD_STYLES_META}"`)
    // the page parses it into nodes; here by hand, as the copy wrote it
    const meta = JSON.parse(html.match(/content="([^"]*)"/)![1]!.replace(/&quot;/g, '"')) as unknown[]
    const back = pastedWords(
      el(
        'body',
        {},
        el('meta', { name: WORD_STYLES_META, [COPY_TOKEN_ATTR]: 'this-browser', content: JSON.stringify(meta) }),
        el('p', {}, 'a ', el('span', { [WORD_STYLE_ATTR]: 'key-term' }, 'Key term')),
        el('p', {}, 'is ', el('strong', { [WORD_STYLE_ATTR]: 'strong' }, 'strong')),
      ),
      'this-browser',
    )
    expect(shown(back)).toEqual([
      ['a ', null],
      ['Key term', 'key-term'],
      ['\nis ', null],
      ['strong', 'strong'],
    ])
    expect(back.styles.map((s) => s.id)).toEqual(['key-term', 'strong'])
    expect(back.styles[0]).toMatchObject({ name: 'Key term', css: { color: '@accent' } })
  })
})

describe('a page that writes claudia’s markers itself', () => {
  it('brings no word style definitions: they are kept only from a copy this browser made', () => {
    const page = el('body', {}, el('meta', { name: WORD_STYLES_META, [COPY_TOKEN_ATTR]: 'forged', content: JSON.stringify([{ id: 'x', name: 'X', purpose: '', css: {} }]) }), el('span', { [WORD_STYLE_ATTR]: 'x' }, 'words'))
    expect(pastedWords(page, 'this-browser').styles).toEqual([])
    expect(pastedWords(page).styles).toEqual([])
  })
})
