// The shell contract, version 1 (E5.12), for the macOS shell: the messages the web page and the shell send each
// other. Port of clients/linux/src/claudia_shell_gtk/contract.py -- the specification is the JSON schema
// clients/contract/shell-contract.v1.schema.json, and tests/contract.test.ts checks that this module and the schema
// accept and refuse the same messages. Plain TypeScript with no Node or browser import, so the shell page (browser)
// and the core (Node) share it.
//
// The page is not trusted to be polite: `parse` checks everything against the contract before anything acts on it.
// Inside a version only additions are made; a message of a type this version does not know is ignored, never
// answered (`UnknownMessageType`).

export const CONTRACT_VERSION = 1
export const SUPPORTED_VERSIONS: readonly number[] = [1]
/** A message longer than this is refused unread. */
export const MAX_MESSAGE_BYTES = 64 * 1024
export const MAX_SERVER_LIST = 64
/** The largest file a transfer carries (D501), and the most base64 one `file_chunk` carries (48 KiB). */
export const MAX_FILE_BYTES = 100 * 1024 * 1024
export const MAX_CHUNK_TEXT = 48 * 1024
/** How many bytes go into one `file_chunk`: 36 KiB are 48 KiB of base64. */
export const FILE_CHUNK_BYTES = 36 * 1024
export const FILE_OUTCOMES = ['picked', 'saved', 'opened', 'cancelled', 'failed'] as const
export type FileOutcome = (typeof FILE_OUTCOMES)[number]
/** What became of a `signing_*` request (E2.14): the answer `signing_state` says one of these. */
export const SIGNING_OUTCOMES = ['done', 'cancelled', 'refused', 'failed'] as const
export type SigningOutcome = (typeof SIGNING_OUTCOMES)[number]
/** What the page may know of the device's signing key (D2209). */
export interface SigningKeyInfo {
  fingerprint: string
  short: string
  created: string
  user_ids: string[]
  public_key: string
}

export const CONNECT_FAILED_CODES = [
  'bad_address',
  'insecure',
  'unreachable',
  'not_claudia',
  'wrong_app',
  'certificate_expired',
  'certificate_invalid',
  'not_trusted',
] as const
export type ConnectFailedCode = (typeof CONNECT_FAILED_CODES)[number]

const ERROR_CODES = ['bad_json', 'bad_message', 'unsupported_contract', 'unknown_action', 'internal'] as const
export type ErrorCode = (typeof ERROR_CODES)[number]

export type Message = { type: string; [key: string]: unknown }

const ACTION_ID = /^[a-z]+(\.[a-z][a-z0-9-]*)+$/
const TOKEN = /^[a-z][a-z0-9-]*$/
const MENU_WORD = /^[a-z]{1,32}$/ // a menu of the bar in 'empty': its word in the definition, lower case (D1645)
const LOCALE = /^[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*$/
const MAX_ACTION_ID = 64
const MAX_TOKEN = 32
const MAX_TEXT = 512
const MAX_ADDRESS = 255
const MAX_LABEL = 128
const EXTENSION = /^[a-z0-9]{1,16}$/
const BASE64 = /^[A-Za-z0-9+/]*={0,2}$/
const FINGERPRINT = /^([0-9A-F]{40}|[0-9A-F]{64})$/
const EMAIL = /^[^@\s]+@[^@\s]+$/
const PROBLEM = /^[a-z][a-z_]*$/

/** A message that cannot be accepted. `code` is one of the schema's `error` codes. */
export class ContractError extends Error {
  constructor(
    readonly code: ErrorCode,
    message: string,
    readonly supported?: readonly number[],
  ) {
    super(message)
    this.name = 'ContractError'
  }
}

/** A well-formed message of a type this version does not know. Receivers ignore it (additive evolution). */
export class UnknownMessageType extends Error {
  constructor(readonly messageType: string) {
    super(`unknown message type '${messageType}'`)
    this.name = 'UnknownMessageType'
  }
}

const bad = (what: string): ContractError => new ContractError('bad_message', what)
const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value)
const isInt = (value: unknown): value is number => typeof value === 'number' && Number.isInteger(value)

function text(message: Record<string, unknown>, key: string, limit: number, required = false): void {
  const value = message[key]
  if (value === undefined || value === null) {
    if (required) throw bad(`'${String(message.type)}' needs '${key}'`)
    return
  }
  if (typeof value !== 'string' || value.length > limit) throw bad(`'${key}' is text of at most ${limit} characters`)
}

function token(value: unknown, what: string): void {
  if (!(typeof value === 'string' && value.length <= MAX_TOKEN && TOKEN.test(value))) {
    throw bad(`${what} is a lower case word (letters, digits, hyphens)`)
  }
}

function actionId(value: unknown, what = 'an action'): void {
  if (!(typeof value === 'string' && value.length <= MAX_ACTION_ID && ACTION_ID.test(value))) {
    throw bad(`${what} is named like 'file.save' (lower case, namespaced)`)
  }
}

function version(message: Record<string, unknown>): void {
  const value = message.contract
  if (!isInt(value) || value < 1) throw bad(`'${String(message.type)}' needs 'contract', a whole number from 1`)
}

function wholeNumber(message: Record<string, unknown>, key: string, most = Number.MAX_SAFE_INTEGER, required = true): void {
  const value = message[key]
  if (value === undefined && !required) return
  if (!isInt(value) || value < 0 || value > most) throw bad(`'${key}' is a whole number from 0 to ${most}`)
}

type Check = (message: Record<string, unknown>) => void

const CHECKS: Record<string, Check> = {
  hello(message) {
    version(message)
    if ('app' in message) token(message.app, "'app'") // a page that does not know its app yet omits it
    text(message, 'frontend', 64)
    if ('view' in message && message.view !== 'start' && message.view !== 'document') throw bad("'view' is 'start' or 'document'")
  },
  welcome(message) {
    version(message)
    const shell = message.shell
    if (!isRecord(shell)) throw bad("'welcome' needs 'shell'")
    token(shell.name, "the shell's name")
    if (!['linux', 'windows', 'macos'].includes(String(shell.platform))) {
      throw bad("the shell's platform is linux, windows or macos")
    }
    text(shell, 'version', 64, true)
    const capabilities = message.capabilities
    if (!Array.isArray(capabilities) || new Set(capabilities.map(String)).size !== capabilities.length) {
      throw bad("'capabilities' is a list of different words")
    }
    for (const capability of capabilities) token(capability, 'a capability')
    const locale = message.locale
    if (locale !== undefined && locale !== null && !(typeof locale === 'string' && locale.length <= 35 && LOCALE.test(locale))) {
      throw bad("'locale' is a BCP-47-ish tag such as 'de' or 'de-DE'")
    }
    if ('app' in message) token(message.app, "'app'")
    if ('ask_administrator' in message) {
      if (message.ask_administrator !== true) throw bad("'ask_administrator' is true when given")
      if ('setup_code' in message) throw bad("'ask_administrator' comes without 'setup_code'")
    }
  },
  action(message) {
    actionId(message.action)
    text(message, 'target', 256)
  },
  action_state(message) {
    const states = message.states
    const empty = message.empty
    if (!isRecord(states) || Object.keys(states).length === 0) {
      throw bad("'action_state' needs 'states' with at least one action")
    }
    for (const [name, state] of Object.entries(states)) {
      actionId(name)
      if (!isRecord(state)) throw bad(`the state of ${name} is an object`)
      for (const flag of ['enabled', 'checked', 'visible']) {
        if (flag in state && typeof state[flag] !== 'boolean') throw bad(`'${flag}' of ${name} is true or false`)
      }
      text(state, 'label', 128)
    }
    if (empty === undefined) return
    if (!isRecord(empty)) throw bad("'empty' names menus")
    for (const [menu, why] of Object.entries(empty)) {
      if (!MENU_WORD.test(menu)) throw bad(`'${menu}' in 'empty' is a menu's word in lower case`)
      if (typeof why !== 'string' || why.length > 256) throw bad(`why '${menu}' is empty is text of at most 256 characters`)
    }
  },
  error(message) {
    if (!ERROR_CODES.includes(message.code as ErrorCode)) throw bad(`'code' is one of ${ERROR_CODES.join(', ')}`)
    text(message, 'message', MAX_TEXT, true)
    const supported = message.supported
    if (supported !== undefined && supported !== null && !(Array.isArray(supported) && supported.every((v) => isInt(v) && v >= 1))) {
      throw bad("'supported' is a list of contract versions")
    }
  },
  connect(message) {
    text(message, 'address', MAX_ADDRESS, true)
    if (!message.address) throw bad("'connect' needs an address")
  },
  connect_failed(message) {
    if (!CONNECT_FAILED_CODES.includes(message.code as ConnectFailedCode)) {
      throw bad(`'code' is one of ${CONNECT_FAILED_CODES.join(', ')}`)
    }
    text(message, 'message', MAX_TEXT, true)
  },
  servers(message) {
    const entries = message.servers
    if (!Array.isArray(entries) || entries.length > MAX_SERVER_LIST) {
      throw bad(`'servers' is a list of at most ${MAX_SERVER_LIST} servers`)
    }
    for (const entry of entries) checkServerEntry(entry)
  },
  pick_file(message) {
    token(message.request, "'request'")
    const accept = message.accept
    if (!Array.isArray(accept) || accept.length > 32 || !accept.every((e) => typeof e === 'string' && EXTENSION.test(e))) {
      throw bad("'accept' is a list of at most 32 extensions such as 'docx'")
    }
    text(message, 'title', MAX_LABEL)
  },
  save_file(message) {
    token(message.request, "'request'")
    const name = message.name
    if (!(typeof name === 'string' && name.length >= 1 && name.length <= MAX_ADDRESS && !/[/\\]/.test(name))) {
      throw bad("'name' is a file name of 1 to 255 characters, without a folder")
    }
    wholeNumber(message, 'size', MAX_FILE_BYTES)
    text(message, 'mime', MAX_LABEL)
    if ('purpose' in message && message.purpose !== 'save' && message.purpose !== 'print') throw bad("'purpose' is 'save' or 'print'")
  },
  file_chunk(message) {
    token(message.request, "'request'")
    wholeNumber(message, 'index')
    const data = message.data
    if (!(typeof data === 'string' && data.length <= MAX_CHUNK_TEXT && BASE64.test(data))) {
      throw bad(`'data' is base64 of at most ${MAX_CHUNK_TEXT} characters`)
    }
  },
  file_done(message) {
    token(message.request, "'request'")
    wholeNumber(message, 'chunks')
  },
  offer_file(message) {
    token(message.request, "'request'")
    const name = message.name
    if (!(typeof name === 'string' && name.length >= 1 && name.length <= MAX_ADDRESS)) throw bad("'name' is a file name of 1 to 255 characters")
    wholeNumber(message, 'size', MAX_FILE_BYTES)
  },
  file_result(message) {
    token(message.request, "'request'")
    if (!FILE_OUTCOMES.includes(message.outcome as FileOutcome)) throw bad(`'outcome' is one of ${FILE_OUTCOMES.join(', ')}`)
    text(message, 'name', MAX_ADDRESS)
    wholeNumber(message, 'size', MAX_FILE_BYTES, false)
    text(message, 'path', 4096)
    text(message, 'message', MAX_TEXT)
  },
  // The signing key on this device (E2.14). The page sends no key file and no passphrase (D2209).
  signing_status(message) {
    token(message.request, "'request'")
  },
  signing_import(message) {
    token(message.request, "'request'")
  },
  signing_create(message) {
    token(message.request, "'request'")
    const { name, email } = message
    if (!(typeof name === 'string' && name.length >= 1 && name.length <= MAX_LABEL)) throw bad(`'name' is text of 1 to ${MAX_LABEL} characters`)
    if (!(typeof email === 'string' && email.length >= 3 && email.length <= 254 && EMAIL.test(email))) {
      throw bad("'email' is an address such as tobi@example.org")
    }
  },
  signing_turn(message) {
    token(message.request, "'request'")
    if (typeof message.on !== 'boolean') throw bad("'on' is true or false")
  },
  signing_state(message) {
    token(message.request, "'request'")
    if (!SIGNING_OUTCOMES.includes(message.outcome as SigningOutcome)) throw bad(`'outcome' is one of ${SIGNING_OUTCOMES.join(', ')}`)
    const problem = message.problem
    if (problem !== undefined && !(typeof problem === 'string' && problem.length <= MAX_TOKEN && PROBLEM.test(problem))) {
      throw bad("'problem' is a word such as 'wrong_passphrase'")
    }
    text(message, 'message', MAX_TEXT)
    if (typeof message.on !== 'boolean') throw bad("'on' is true or false")
    if (message.key !== undefined) checkSigningKey(message.key)
  },
}

function checkSigningKey(key: unknown): void {
  if (!isRecord(key)) throw bad("'key' is an object")
  if (!(typeof key.fingerprint === 'string' && FINGERPRINT.test(key.fingerprint))) throw bad("a key's 'fingerprint' is 40 or 64 upper-case hex digits")
  for (const [field, limit] of [['short', 32], ['created', 40]] as const) {
    const value = key[field]
    if (!(typeof value === 'string' && value.length <= limit)) throw bad(`a key's '${field}' is text of at most ${limit} characters`)
  }
  const ids = key.user_ids
  if (!(Array.isArray(ids) && ids.length <= 16 && ids.every((id) => typeof id === 'string' && id.length <= 256))) {
    throw bad("a key's 'user_ids' is a list of at most 16 texts")
  }
  const publicKey = key.public_key
  if (!(typeof publicKey === 'string' && publicKey.length <= MAX_CHUNK_TEXT && BASE64.test(publicKey))) {
    throw bad(`a key's 'public_key' is base64 of at most ${MAX_CHUNK_TEXT} characters`)
  }
}

function checkServerEntry(entry: unknown): void {
  if (!isRecord(entry)) throw bad('a server is an object')
  const origin = entry.origin
  if (!(typeof origin === 'string' && origin.length > 0 && origin.length <= MAX_ADDRESS)) {
    throw bad(`a server's 'origin' is text of 1 to ${MAX_ADDRESS} characters`)
  }
  const label = entry.label
  if (!(typeof label === 'string' && label.length <= MAX_LABEL)) {
    throw bad(`a server's 'label' is text of at most ${MAX_LABEL} characters`)
  }
  if (typeof entry.custom !== 'boolean') throw bad("a server's 'custom' is true or false")
  for (const flag of ['local', 'shared']) {
    if (flag in entry && typeof entry[flag] !== 'boolean') throw bad(`a server's '${flag}' is true or false`)
  }
}

/** The message in `raw` (one JSON object), checked against the contract. Throws `ContractError` (`bad_json` or
 * `bad_message`) for anything the schema refuses and `UnknownMessageType` for a type it does not define. Unknown
 * extra fields are left in place. */
export function parse(raw: string): Message {
  if (new TextEncoder().encode(raw).length > MAX_MESSAGE_BYTES) {
    throw bad(`message too large (more than ${MAX_MESSAGE_BYTES} bytes)`)
  }
  let message: unknown
  try {
    message = JSON.parse(raw)
  } catch (problem) {
    throw new ContractError('bad_json', `not JSON: ${(problem as Error).message}`)
  }
  if (!isRecord(message)) throw bad('a message is a JSON object')
  const kind = message.type
  if (typeof kind !== 'string') throw bad("a message has a 'type'")
  const check = Object.hasOwn(CHECKS, kind) ? CHECKS[kind] : undefined
  if (check === undefined) throw new UnknownMessageType(kind)
  check(message)
  return message as Message
}

/** The version page and shell will speak, or a `ContractError` (`unsupported_contract`). */
export function negotiate(hello: Message, supported: readonly number[] = SUPPORTED_VERSIONS): number {
  const asked = hello.contract as number
  if (supported.includes(asked)) return asked
  throw new ContractError(
    'unsupported_contract',
    `this shell speaks shell contract version ${supported.join(', ')}; the page asked for ${asked}`,
    supported,
  )
}

// ------------------------------------------------------------------------------------------------ building

export interface ShellInfo {
  name: string
  platform: 'linux' | 'windows' | 'macos'
  version: string
}

export function welcome(options: {
  shell: ShellInfo
  capabilities: readonly string[]
  contract?: number
  locale?: string
  /** The app of this window (D444): the page then shows that app's documents only. */
  app?: string
  /** The setup code of the shell's own server, for a page of that server only (D1373); or of the computer's shared
   * service when this person may read it (D1624). */
  setupCode?: string
  /** A page of the shared service that she may not set up: "ask an administrator of this computer" (D1624). */
  askAdministrator?: boolean
}): Message {
  const built: Message = {
    type: 'welcome',
    contract: options.contract ?? CONTRACT_VERSION,
    shell: { ...options.shell },
    capabilities: [...options.capabilities],
  }
  if (options.locale !== undefined) built.locale = options.locale
  if (options.app !== undefined) built.app = options.app
  if (options.setupCode !== undefined) built.setup_code = options.setupCode
  if (options.askAdministrator === true) built.ask_administrator = true
  return built
}

export function action(actionIdValue: string, target?: string): Message {
  const built: Message = { type: 'action', action: actionIdValue }
  if (target !== undefined) built.target = target
  CHECKS.action?.(built)
  return built
}

export function error(code: ErrorCode, message: string, supported?: readonly number[]): Message {
  const built: Message = { type: 'error', code, message: message.slice(0, MAX_TEXT) }
  if (supported !== undefined) built.supported = [...supported]
  CHECKS.error?.(built)
  return built
}

/** The `error` message that answers a `ContractError`. */
export function errorFor(problem: ContractError): Message {
  return error(problem.code, problem.message, problem.supported)
}

export function connectFailed(code: ConnectFailedCode, message: string): Message {
  const built: Message = { type: 'connect_failed', code, message: message.slice(0, MAX_TEXT) }
  CHECKS.connect_failed?.(built)
  return built
}

export type ServerEntry = { origin: string; label: string; custom: boolean; local?: boolean; shared?: boolean }

export function servers(entries: readonly ServerEntry[]): Message {
  const built: Message = { type: 'servers', servers: entries.map((entry) => ({ ...entry })) }
  CHECKS.servers?.(built)
  return built
}

/** What became of a file transfer (D501, D502). */
export function fileResult(
  request: string,
  outcome: FileOutcome,
  details: { name?: string; size?: number; path?: string; message?: string } = {},
): Message {
  const built: Message = { type: 'file_result', request, outcome }
  if (details.name !== undefined) built.name = details.name.slice(0, MAX_ADDRESS)
  if (details.size !== undefined) built.size = details.size
  if (details.path !== undefined) built.path = details.path.slice(0, 4096)
  if (details.message !== undefined) built.message = details.message.slice(0, MAX_TEXT)
  CHECKS.file_result?.(built)
  return built
}

/** The answer to a `signing_*` request (E2.14): what became of it, and how signing stands now (`on`, and the `key`
 * while one is kept: what the page may know of it, D2209). The message is cut to fit. */
export function signingState(
  request: string,
  outcome: SigningOutcome,
  details: { on: boolean; key?: SigningKeyInfo; problem?: string; message?: string },
): Message {
  const built: Message = { type: 'signing_state', request, outcome, on: details.on }
  if (details.problem !== undefined) built.problem = details.problem
  if (details.message !== undefined) built.message = details.message.slice(0, MAX_TEXT)
  if (details.key !== undefined) built.key = { ...details.key }
  CHECKS.signing_state?.(built)
  return built
}

/** One piece of a file, as base64 (D501). */
export function fileChunk(request: string, index: number, data: string): Message {
  const built: Message = { type: 'file_chunk', request, index, data }
  CHECKS.file_chunk?.(built)
  return built
}

/** Every piece of a file has been sent (D501). */
export function fileDone(request: string, chunks: number): Message {
  const built: Message = { type: 'file_done', request, chunks }
  CHECKS.file_done?.(built)
  return built
}
