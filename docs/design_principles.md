# Design principles

1. **Local-first.** Core features need no network or account.
2. **Privacy-first.** Contents are hashed, never uploaded. Exports omit artifact locations.
3. **Fail closed.** If content could not be hashed, never report it as verified.
4. **Say exactly what is known.** Integrity, authorship and truth are different claims.
5. **Open formats.** Document encodings so others can reimplement them. Claim standards
   compatibility only once tested against the specification.
6. **Developer-first.** A small SDK and CLI with actionable errors.
7. **Small dependencies and no speculative features.** Ship what can be tested.
