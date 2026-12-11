/**
 * Shaping words in a look (E9.35, D2241): the paragraph's, or a word style's laid over it, with its own face and
 * size and, where it asks for them, small capitals. Small caps the font has are its own (`smcp`); where it has none,
 * lowercase letters are drawn as capitals at {@link SCRIPT_SCALE}, as browsers make them up, and still stand for the
 * letters typed.
 *
 * @module
 */
import { faceId, type FaceRef, type FontSet } from '../fonts/fontset'
import type { ShapeOptions } from '../fonts/harfbuzz'
import { mulDivRound } from '../units'
import { SCRIPT_SCALE, type WordLook } from './style'

/** Glyphs of a stretch of text, with where each is drawn and how far it advances, in mpt from the stretch's start. */
export interface ShapedRun {
  gids: number[]
  /** the characters each glyph stands for (`''` for the second glyph of a cluster) */
  chars: string[]
  dx: number[]
  adv: number[]
}

/** The stretches `[from, to)` of `0…n` over which `key` stays the same, in order. */
export function spans<T>(n: number, key: (i: number) => T): [number, number][] {
  const out: [number, number][] = []
  let from = 0
  for (let i = 1; i <= n; i++) {
    if (i === n || key(i) !== key(from)) {
      out.push([from, i])
      from = i
    }
  }
  return out
}

const SMALL_CAPS_PROBE = 'abcdefghijklmnopqrstuvwxyz'
const isLower = (c: string) => /\p{Ll}/u.test(c)
/** Whether a font has small capitals of its own, by face: asked once per font set. */
const smallCapsOf = new WeakMap<FontSet, Map<string, boolean>>()

/** Shapes text in the paragraph's look (`base`) or a word look, with the paragraph's shaping options (its language). */
export class LookShaper {
  constructor(
    private readonly fonts: FontSet,
    private readonly base: { face: FaceRef; size: number },
    private readonly options: ShapeOptions,
  ) {}

  /** `text` in `look`, the paragraph's when there is none. */
  inLook(text: string, look: WordLook | undefined): ShapedRun {
    if (!look?.smallCaps) return this.run(text, look?.face ?? this.base.face, look?.size ?? this.base.size)
    if (this.hasSmallCaps(look.face)) return this.run(text, look.face, look.size, ['smcp'])
    // made-up small caps: lowercase letters as smaller capitals (one character for one, or left as they are)
    const out: ShapedRun = { gids: [], chars: [], dx: [], adv: [] }
    for (const [i, j] of spans(text.length, (k) => isLower(text[k]!))) {
      const part = text.slice(i, j)
      const upper = part.toUpperCase()
      const made = isLower(part[0]!) && upper.length === part.length
      const r = made ? this.run(upper, look.face, Math.round(look.size * SCRIPT_SCALE)) : this.run(part, look.face, look.size)
      out.gids.push(...r.gids)
      out.dx.push(...r.dx)
      out.adv.push(...r.adv)
      // the capitals stand for the letters typed
      let k = i
      for (const c of r.chars) {
        out.chars.push(c === '' ? '' : text.slice(k, k + c.length))
        k += c.length
      }
    }
    return out
  }

  /** `text` in `face` at `size` (mpt): offsets from the cumulative advance in font units, rounded once, as a
   *  paragraph without styled words always was. */
  run(text: string, face: FaceRef, size: number, features: string[] = []): ShapedRun {
    const s = this.fonts.shape(face, text, { ...this.options, ...(features.length ? { features } : {}) })
    const upem = this.fonts.metrics(face).unitsPerEm
    const conv = (units: number) => mulDivRound(units, size, upem)
    const dx: number[] = []
    const adv: number[] = []
    let x = 0
    let prev = 0
    for (let i = 0; i < s.gids.length; i++) {
      dx.push(conv(x + s.xOffsets[i]!) - prev)
      x += s.advances[i]!
      const now = conv(x)
      adv.push(now - prev)
      prev = now
    }
    return { gids: s.gids, chars: s.chars, dx, adv }
  }

  /** Whether the font has small capitals of its own: its `smcp` feature changes the lowercase letters. */
  private hasSmallCaps(face: FaceRef): boolean {
    let known = smallCapsOf.get(this.fonts)
    if (!known) smallCapsOf.set(this.fonts, (known = new Map()))
    const key = faceId(face)
    let has = known.get(key)
    if (has === undefined) {
      const plain = this.fonts.shape(face, SMALL_CAPS_PROBE, this.options).gids
      const caps = this.fonts.shape(face, SMALL_CAPS_PROBE, { ...this.options, features: ['smcp'] }).gids
      has = plain.length !== caps.length || plain.some((g, k) => g !== caps[k])
      known.set(key, has)
    }
    return has
  }
}
