# The Mac test build

There's no Mac download on the releases: there's no Mac here to try one on. GitHub's Macs
make a test build instead, for testers who have one.

## Making it

In the repository's **Actions**, choose **Mac build**, then **Run workflow**
(`.github/workflows/mac.yml`; a pull request that changes how the desktop game is built runs
it too). If GitHub has no Mac free within 15 minutes it drops the run: run it again. It keeps
two artifacts:

- **mac-dmg**: `MagicalLocks-<version>-macos-arm64.dmg`, to send to the tester.
- **mac-screenshot**: the screen after the game was opened from the disk image.

## Installing it

For Macs with Apple silicon (M1 and later; Apple menu, **About This Mac** says which), on
macOS 12 or newer.

1. Open the `.dmg` and drag **Magical Locks** onto **Applications**.
2. Open it from Applications. The game isn't signed with an Apple Developer ID, so the first
   time macOS says it can't check it. Close that, open **System Settings**,
   **Privacy & Security**, scroll down to the message about Magical Locks and choose
   **Open Anyway**, then confirm. After that it opens normally.

Updating: drag the newer version onto Applications and replace the old one. The save is in
`~/.local/share/magicallocks`, which neither updating nor deleting the game touches.
