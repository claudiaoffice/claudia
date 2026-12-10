// The script of the Linux shell's signing page (E2.14 #914, D2206): the shell calls `claudiaSigning(json)` with a
// request, and the answer comes back through WebKit's script message handler "signing". Everything else is page.ts.
import { handleSigningRequest } from './page.js'

interface SigningWindow {
  claudiaSigning?: (json: string) => void
  webkit: { messageHandlers: { signing: { postMessage(value: string): void } } }
}

const page = globalThis as unknown as SigningWindow

page.claudiaSigning = (json: string) => {
  let request: unknown
  try {
    request = JSON.parse(json)
  } catch {
    request = null // answered as a bad request
  }
  void handleSigningRequest(request).then((reply) => page.webkit.messageHandlers.signing.postMessage(JSON.stringify(reply)))
}
