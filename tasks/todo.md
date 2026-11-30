# Profile redesign ledger

## Done (2026-11-30)
- [x] README rewritten around the AI infra builder identity
- [x] Self-hosted SVGs: hero, four project cards, telemetry, ledger terminal, sign button (light and dark)
- [x] `refresh-profile` workflow: static cards, live telemetry, recent-work line, daily and on `profile/**` pushes
- [x] Live ARC ledger: `sign-ledger` workflow signs one entry per visitor login with arc-protocol 1.1.4, 8 unit tests
- [x] `ledger/verify_ledger.py` output rendered as the terminal card and rerun after every signature
- [x] Kuhn poker bot card, rendered from the checkpoint published by the github.io repo
- [x] Removed the tic-tac-toe game, its workflow, its issue template and the contribution snake

## Pending, owner: Ram
- [ ] Apply the patch, commit, push to main
- [ ] Settings > Actions > General > Workflow permissions: Read and write
- [ ] Create the repository secret `ARC_SIGNING_KEY_HEX` (64 hex characters, an Ed25519 private key)
- [ ] Confirm the first `Refresh profile` run produced `assets/telemetry-*.svg`
- [ ] Apply `site-kuhn.patch` to RamachandraKulkarni.github.io, push, and confirm the page loads at /kuhn/
- [ ] Site repo: Workflow permissions Read and write, then run `Train Kuhn poker bot` once and confirm Pages redeploys
- [ ] Sign the ledger once yourself to confirm the `Sign ledger` run end to end
- [ ] Profile sidebar: location still says Phoenix, LinkedIn slug differs from the README
- [ ] Re-pin repositories: arc-protocol, gitcontext, codebase-readback
- [ ] Decide: delete root `workflows/`, `snake.html`, `tictactoe.html`
- [ ] Decide: close the open PR and delete the six stale branches
- [ ] ramachandrakulkarni.com currently shows a "coming soon" page; the README links to it

## Deferred
- [ ] Animated before and after card for codebase-readback, from a real example in that repo
- [ ] Leduc poker on the same engine design, if learning that takes days is wanted
- [ ] arc-protocol: `MerkleTree.verify_inclusion` tries every left and right ordering instead of using the leaf index
