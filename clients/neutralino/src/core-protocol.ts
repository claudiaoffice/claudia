// What the shell page and the native core say to each other, and the names they say it under. Shared by both ends
// (core-entry.ts, the Node extension, and shell-page.ts, the page) so the two cannot drift apart. The messages
// travel through Neutralino: page -> core with `Neutralino.extensions.dispatch`, core -> page with `app.broadcast`.
// Both sides check what they receive: the core does not trust the page (a framed web app cannot reach this channel,
// but the checks cost nothing), and the page does not trust a stray broadcast.

import type { CoreMessage, CoreRequest } from './core.js'
import { isFileMessage, isFileRequest } from './file-protocol.js'

/** The extension's id in neutralino.config.json. */
export const CORE_ID = 'de.claudiaoffice.core'
/** The event the page dispatches to the core. */
export const TO_CORE = 'claudia.core'
/** The event the core broadcasts to the page. */
export const FROM_CORE = 'claudiaCore'

/** A setup code as the server writes it (D1371): three groups of four of Crockford's base32. */
export const SETUP_CODE = /^[0-9A-HJKMNP-TV-Z]{4}-[0-9A-HJKMNP-TV-Z]{4}-[0-9A-HJKMNP-TV-Z]{4}$/

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value)

/** Is `value` a request that the core understands? */
export function isRequest(value: unknown): value is CoreRequest {
  if (!isRecord(value)) return false
  switch (value.kind) {
    case 'start':
    case 'want_servers':
      return true
    case 'connect':
      return typeof value.address === 'string' && value.address.length <= 255
    case 'servers':
      return Array.isArray(value.servers)
    case 'signing':
      return isSigningRequest(value.message)
    default:
      return isFileRequest(value)
  }
}

/** Is `value` a message that the page understands? */
export function isCoreMessage(value: unknown): value is CoreMessage {
  if (!isRecord(value)) return false
  switch (value.kind) {
    case 'show':
      return (
        typeof value.origin === 'string' &&
        value.origin.length > 0 &&
        (value.setupCode === undefined || (typeof value.setupCode === 'string' && SETUP_CODE.test(value.setupCode))) &&
        (value.askAdministrator === undefined || (value.askAdministrator === true && value.setupCode === undefined))
      )
    case 'status':
      return (
        typeof value.title === 'string' &&
        typeof value.error === 'boolean' &&
        (value.details === undefined || typeof value.details === 'string')
      )
    case 'servers':
      return Array.isArray(value.servers)
    case 'connect_failed':
      return typeof value.code === 'string' && typeof value.message === 'string'
    case 'signing_state':
      return isRecord(value.answer) && typeof value.answer.request === 'string' && typeof value.answer.outcome === 'string' && typeof value.answer.on === 'boolean'
    default:
      return isFileMessage(value)
  }
}

/** A `signing_*` request as the bridge passes it on (the contract's checks were made there). It carries no key file
 * and no passphrase (D2209), and nothing else of the page is passed. */
function isSigningRequest(value: unknown): boolean {
  if (!isRecord(value) || typeof value.request !== 'string' || value.request.length > 64) return false
  switch (value.type) {
    case 'signing_status':
    case 'signing_import':
      return Object.keys(value).length === 2
    case 'signing_create':
      return typeof value.name === 'string' && typeof value.email === 'string' && Object.keys(value).length === 4
    case 'signing_turn':
      return typeof value.on === 'boolean' && Object.keys(value).length === 3
    default:
      return false
  }
}
