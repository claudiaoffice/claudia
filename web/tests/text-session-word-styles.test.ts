// Word styles in a text (E9.35, D2242): what the session asks the server when a person applies a word style, what it
// sends with typed words when a word style was switched on or off with nothing selected, and what it reads as the word
// style under the caret.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { STYLE_MODEL } from './style-model.fixture'
import type { Welcome } from '~/lib/protocol'
import type { Paragraph, Run } from '~/lib/paragraphs'
import { TextSession } from '~/lib/text-session'
import { FakeServer } from './support/fake-server'

const WELCOME: Welcome = {
  user: 'ann',
  role: 'owner',
  doc: 'essay',
  app: 'composes',
  branch: 'main',
  revision: 'main:2',
  id: 1,
  color: '#e6194b',
  people: [],
  presence: [],
  checkpoints: [],
  limits: { max_text: 32767 },
  branches: [{ name: 'main', head: 'main:2', active: true, forked_from: null }],
  proposal: null,
  returned: null,
}

const plain = (id: string, text: string, runs: Run[] = text ? [[text.length, 'ann', null]] : [], language?: string): Paragraph => ({
  id,
  style: 'body',
  text,
  runs,
  ...(language ? { language } : {}),
})

async function opened(paragraphs: Paragraph[]) {
  const link = new FakeServer('composes', { welcome: WELCOME })
  const answer = { revision: 'main:9' }
  link.handlers = {
    paragraphs: () => ({
      revision: 'main:2',
      styles: [
        { id: 'body', name: 'Body text', purpose: '', based_on: null, css: {}, computed: {}, to_name: false, kind: 'paragraph' },
        { id: 'strong', name: 'Strong', purpose: '', based_on: null, css: {}, computed: {}, to_name: false, kind: 'word' },
        { id: 'emphasis', name: 'Emphasis', purpose: '', based_on: null, css: {}, computed: {}, to_name: false, kind: 'word' },
      ],
      lists: [],
      schemes: [],
      paragraphs,
    }),
    proposals: () => [],
    style_model: () => STYLE_MODEL,
    palette: () => ({ type: 'palette', roles: [], readings: [] }),
    log: () => [],
    chat_log: () => [],
    checkpoints: () => [],
    history: () => ({ can_undo: false, can_redo: false, undo_label: '', redo_label: '' }),
    branches: () => [{ name: 'main', head: 'main:2', active: true, forked_from: null }],
    restore_policy: () => ({ policy: 'consensus' }),
    hold: () => ({}),
    look: () => ({}),
    unlock: () => ({}),
    replace_text: () => ({ ...answer, paragraph: 'b1', offset: 0 }),
    apply_word_style: () => answer,
  }
  const session = new TextSession(() => link, { retryDelays: [0] })
  await session.open()
  return { link, session }
}

const at = (offset: number, paragraph = 'b1') => ({ paragraph, offset })

beforeEach(() => vi.useFakeTimers())
afterEach(() => vi.useRealTimers())

describe('applying a word style', () => {
  it('sends the words selected, across paragraphs too, in one request; None is null', async () => {
    const { session, link } = await opened([plain('b1', 'a very warm night'), plain('b2', 'the heat')])
    session.setSelection(at(2), at(3, 'b2'))
    await session.applyWordStyle('strong')
    await session.applyWordStyle(null)
    expect(link.sent('apply_word_style')).toEqual([
      { ranges: [{ paragraph: 'b1', start: 2, end: 17 }, { paragraph: 'b2', start: 0, end: 3 }], style: 'strong', base: 'main:2' },
      { ranges: [{ paragraph: 'b1', start: 2, end: 17 }, { paragraph: 'b2', start: 0, end: 3 }], style: null, base: 'main:2' },
    ])
  })

  it('reads the word style of the words selected, none, or different ones', async () => {
    const { session } = await opened([plain('b1', 'a very warm', [[2, 'ann', null], [4, 'ann', null, null, 'emphasis'], [5, 'ann', null, null, 'strong']])])
    session.setSelection(at(2), at(6))
    expect(session.wordStyle()).toBe('emphasis')
    session.setSelection(at(0), at(2))
    expect(session.wordStyle()).toBeNull()
    session.setSelection(at(2), at(11))
    expect(session.wordStyle()).toBeUndefined()
    // a caret reads the character before it, and at the start the one after it
    session.setSelection(at(6))
    expect(session.wordStyle()).toBe('emphasis')
    session.setSelection(at(0))
    expect(session.wordStyle()).toBeNull()
  })
})

describe('a word style for what is typed next', () => {
  it('switches Strong on with nothing selected: the words typed there take it, and say so', async () => {
    const { session, link } = await opened([plain('b1', 'the heat')])
    session.setSelection(at(8))
    await session.applyWordStyle('strong')
    expect(session.wordStyle()).toBe('strong')
    expect(link.sent('apply_word_style')).toEqual([])
    session.type(' island ')
    await session.flush()
    expect(link.sent('replace_text').at(-1)).toMatchObject({ text: ' island ', word_style: 'strong' })
  })

  it('keeps showing the word style chosen while the words are typed, before they are sent', async () => {
    const { session } = await opened([plain('b1', 'the heat', [[4, 'ann', null], [4, 'ann', null, null, 'strong']])])
    session.setSelection(at(8))
    await session.applyWordStyle('strong')
    expect(session.wordStyle()).toBeNull()
    session.type('ef')
    expect(session.wordStyle()).toBeNull()
    session.setSelection(at(10)) // the page puts the caret behind the letters typed
    expect(session.wordStyle()).toBeNull()
  })

  it('switches Strong off inside Strong words: the next words take none', async () => {
    const { session, link } = await opened([plain('b1', 'the heat', [[4, 'ann', null], [4, 'ann', null, null, 'strong']])])
    session.setSelection(at(8))
    expect(session.wordStyle()).toBe('strong')
    await session.applyWordStyle('strong')
    expect(session.wordStyle()).toBeNull()
    session.type(' effect ')
    await session.flush()
    expect(link.sent('replace_text').at(-1)).toMatchObject({ text: ' effect ', word_style: false })
  })

  it('sends typed words without a word style when none was chosen there', async () => {
    const { session, link } = await opened([plain('b1', 'the heat')])
    session.setSelection(at(4))
    await session.applyWordStyle('strong')
    session.setSelection(at(8)) // the caret moved away: the choice was for the place it was made
    session.type(' x ')
    await session.flush()
    expect(link.sent('replace_text').at(-1)).not.toHaveProperty('word_style')
  })
})

describe('the word at the caret', () => {
  it('is selected from inside a word, as These Words… takes it, and not from between words', async () => {
    const { session } = await opened([plain('b1', 'the Stadtklima  now')])
    session.setSelection(at(7))
    expect(session.selectWordAtCaret()).toBe(true)
    expect(session.state.selection).toEqual({ anchor: at(4), focus: at(14) })
    session.setSelection(at(15))
    expect(session.selectWordAtCaret()).toBe(false)
  })
})

describe('a word style chosen for typing, later', () => {
  it('lapses when the caret goes elsewhere, and does not come back with it', async () => {
    const { session } = await opened([plain('b1', 'the heat')])
    session.setSelection(at(8))
    await session.applyWordStyle('strong')
    expect(session.wordStyle()).toBe('strong')
    session.setSelection(at(2))
    session.setSelection(at(8))
    expect(session.wordStyle()).toBeNull()
  })

  it('is not what the words have: Look… reads the words themselves', async () => {
    const { session } = await opened([plain('b1', 'the heat')])
    session.setSelection(at(8))
    await session.applyWordStyle('strong')
    expect(session.wordStyle()).toBe('strong')
    expect(session.wordsStyle()).toBeNull()
  })

  it('reads, while words are typed with none chosen, the word style they will take', async () => {
    const { session } = await opened([plain('b1', 'the heat', [[4, 'ann', null], [4, 'ann', null, null, 'strong']])])
    session.setSelection(at(4))
    session.type('ab') // into the start of "heat": they take the word style of the space before, none
    session.setSelection(at(6))
    expect(session.wordStyle()).toBeNull()
  })
})

describe('pasting and copying words with their word styles (D2243)', () => {
  it('sends the words with their word styles in code points and the ones another document brings, then says what it kept', async () => {
    const { session, link } = await opened([plain('b1', '')])
    session.setSelection(at(0))
    const words = { text: '😀 bold', stretches: [[3, null], [4, 'strong']] as [number, string | null][], styles: [], kept: ['strong'], dropped: { colours: 2, sizes: 0, fonts: 0, highlights: 0 } }
    await session.pasteWords(words)
    expect(link.sent('replace_text').at(-1)).toMatchObject({ text: '😀 bold', word_styles: [[2, null], [4, 'strong']] })
    expect(link.sent('replace_text').at(-1)).not.toHaveProperty('styles')
    expect(session.state.notice?.text).toBe('Pasted. Kept as word styles: Strong. Not kept: 2 colours.')
    expect(session.state.notice?.actions?.map((a) => a.label)).toEqual(['Undo paste', 'Paste as plain text'])
  })

  it('copies the words selected across paragraphs with their word styles as HTML', async () => {
    const { session } = await opened([plain('b1', 'say it', [[4, 'ann', null], [2, 'ann', null, null, 'strong']]), plain('b2', 'here')])
    session.setSelection(at(4), at(2, 'b2'))
    const html = session.selectedHtml()
    expect(html).toContain('<strong data-claudia-word-style="strong">it</strong>')
    expect(html).toContain('<p>he</p>')
  })
})

describe('the note under a paste', () => {
  it('takes back nothing once something else was done after the paste', async () => {
    const { session, link } = await opened([plain('b1', '')])
    link.handlers.replace_text = () => ({ revision: 'main:9', paragraph: 'b1', offset: 0 })
    session.setSelection(at(0))
    await session.pasteWords({ text: 'bold', stretches: [[4, 'strong']], styles: [], kept: ['strong'], dropped: { colours: 0, sizes: 0, fonts: 0, highlights: 0 } })
    const undo = session.state.notice!.actions![0]!
    session.state.revision = 'main:12' // a later step, by the person or a colleague
    undo.run()
    expect(link.sent('undo')).toEqual([])
    expect(session.state.notice?.text).toBe('Something was done after the paste: take it back with Undo.')
  })
})
