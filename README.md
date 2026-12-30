# Keymat

A small Linux desktop app that generates secure passwords and passphrases. It works entirely offline.

In military signals, *keymat* is keying material: the secrets that keep communications secure.

- **Passwords:** 14 characters by default, with lowercase, uppercase, numbers and special characters. You can change the length (4 to 128), the types included and exactly which special characters are used.
- **Passphrases:** 5 random words by default, such as `these-unskilled-ether-jackknife-wages`. You can change the word count (3 to 12) and separator, capitalise words or add a number.

## Run it

Needs Python 3.10 or later and PyQt6 (`sudo apt install python3-pyqt6` on Ubuntu).

```bash
git clone https://github.com/richardhsmith329/keymat.git
cd keymat
```

Open the app:

```bash
./app/keymat
```

Add it to your applications menu (`--uninstall` removes it):

```bash
./app/install.sh
```

Or use it in a terminal:

```bash
./app/keymat password --length 20 --symbols='!@#'
./app/keymat passphrase --words 6 --capitalise
```

## Security

- Randomness comes from Python's `secrets` module, which uses the operating system's secure source.
- Every password that fits your options is equally likely, and each chosen character type appears at least once.
- Passwords are never saved. Only your options are, in `~/.config/keymat/`.
- Copied passwords are cleared from the clipboard after 45 seconds, or when the window closes. Clipboard managers are asked not to record them; KDE's honours this, but others may not.

## Folders

| Folder | Contents |
| --- | --- |
| `app/` | The app itself |
| `working/` | Development files, including tests |
| `temp/` | Throwaway files, ignored by git |

Run the tests with `python3 -m unittest discover -s working/tests`.

## Licence

© 2026 richardhsmith329. Keymat is free software under the [GNU General Public License v3](LICENSE) or, at your option, any later version. It comes with no warranty.

## Credits

The word list is the [EFF large wordlist](https://www.eff.org/dice), © Electronic Frontier Foundation, [CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/). This is the copy distributed with KeePassXC, which has 7,772 words.
