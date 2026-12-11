// The rule for a new signing key's passphrase (E2.14 #914): what the desktop app's passphrase window checks before it
// lets the person go on, with the words of the Linux shell (clients/linux/src/claudia_shell_gtk/passphrases.py). An
// imported key's passphrase is not checked here: the key itself says whether it opens.

/** The shortest passphrase a new key gets. The key is also locked by the keychain; this keeps a lost copy of the key
 * from being opened by trying short words. */
export const MIN_LENGTH = 8

/** Why `first` (typed again as `second`) cannot lock a new key, or `null` if it can. */
export function newPassphraseProblem(first: string, second: string): string | null {
  if (!first) return 'Choose a passphrase.'
  if ([...first].length < MIN_LENGTH) return `A passphrase has at least ${MIN_LENGTH} characters.`
  if (first !== second) return 'The two passphrases are not the same.'
  return null
}
