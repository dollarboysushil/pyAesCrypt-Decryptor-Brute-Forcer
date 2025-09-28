# pyAesCrypt Brute-forcer

A simple, robust wordlist-based brute-forcer for **pyAesCrypt** `.aes` files.  
Designed for offline recovery of encrypted files you _own_ or are _authorized_ to test (CTF targets, backups, etc.). Supports multi-process workers, resume capability, safe temporary output handling, and periodic resume checkpoints.

> **Legal & ethical:** Only use this tool on files you own or have explicit permission to attack. Unauthorized brute-forcing or attempting to access others’ files is illegal. Use responsibly.

---

## Features

- Brute-force `.aes` files produced by **pyAesCrypt** (pyAesCrypt v6+ compatible).
- Multi-process workers to utilize multiple cores.
- Safe temporary output files and atomic move to final output on success.
- Resume support via a simple line-number file.
- Periodic resume updates to survive long runs / interruptions.
- Keeps decrypted output if found (doesn’t delete a successful result).

---

## Requirements

- Python 3.7+
- [pyAesCrypt](https://pypi.org/project/pyAesCrypt/)
- (Optional) Large wordlists such as `rockyou.txt`

Install Python dependency:

```bash
pip3 install --user pyAesCrypt
```

---

## Quick install

Clone the repo and make the script executable:

```bash
git clone https://github.com/dollarboysushil/pyAesCrypt-Decryptor-Brute-Forcer
cd <repo>
chmod +x dbs_pyaescrypt_decryptor.py
```

---

## Usage

Basic usage:

```bash
python3 dbs_pyaescrypt_decryptor.py -i encrypted.aes -w /path/to/wordlist.txt -o decrypted.zip -t 4 --resume resume.pos
```

Arguments:

- `-i, --input` : Path to input `.aes` file (required)
- `-w, --wordlist` : Wordlist (one password per line) (required)
- `-o, --output` : Output filename for decrypted file (default: `out.zip`)
- `-t, --threads` : Number of parallel worker processes (default: 1)
- `--bufsize` : Buffer size for pyAesCrypt (default: `65536`)
- `--resume` : Path to resume file (line number). The script periodically writes progress here.

Example single-threaded:

```bash
python3 dbs_pyaescrypt_decryptor.py -i web_20250806_120723.zip.aes -w ~/wordlists/rockyou.txt -o web.zip -t 1 --resume resume.pos
```

Example multi-threaded:

```bash
python3 dbs_pyaescrypt_decryptor.py -i web_20250806_120723.zip.aes -w ~/wordlists/rockyou.txt -o web.zip -t 4 --resume resume.pos
```

![alt text](images/image.png)

---

## Tips & best practices

- **Resume file:** Provide `--resume resume.pos` to persist progress. If the script restarts, it will resume from the last recorded line if `resume.pos` exists.
- **Wordlist format:** Ensure your wordlist is plain text (not gzipped). On Kali, decompress `rockyou.txt.gz` first:
  ```bash
  gunzip -c /usr/share/wordlists/rockyou.txt.gz > ~/wordlists/rockyou.txt
  ```
- **Choosing threads:** Use `-t` approximately equal to the number of CPU cores (or fewer). Too many workers can cause contention and reduce throughput.
- **Small test run:** Test the setup with a tiny subset to verify behavior:
  ```bash
  head -n 1000 ~/wordlists/rockyou.txt > small.txt
  python3 bruteforce_pyaescrypt.py -i file.aes -w small.txt -o small.zip -t 2
  ```
- **Splitting work:** To distribute across multiple machines, split the wordlist:
  ```bash
  split -n l/4 ~/wordlists/rockyou.txt rock.part.
  ```
  Run one instance per part.

---

## How the script behaves on success

- On successful decryption a temporary file is atomically moved to the `-o` path and the script sets a shared flag.
- The script prints the discovered password if available. If a race causes the worker to create the output file before the main process observed the return value, the filesystem existence check still reports success — you can then rerun a focused brute-force job on a smaller chunk to capture the actual password string.

---

## Troubleshooting

- **No password found:** The password may not be in the provided wordlist. Try targeted lists, rule-based mutations, or custom wordlists.
- **Script exits early / no output but zip created in tempdir:** Check the printed temporary directory at start and inspect it; the script is conservative about cleanup to avoid deleting a successful result.
- **Performance too slow:** Decryption + PBKDF2 is CPU-bound. Use fewer/higher-quality guesses first, or try distributed runs.
- **Permission errors:** Ensure you have read access to the `.aes` input and write access to the output directory.

---

## Example workflow

1. Decompress rockyou (if needed):
   ```bash
   gunzip -c /usr/share/wordlists/rockyou.txt.gz > ~/wordlists/rockyou.txt
   ```
2. Start brute force:
   ```bash
   python3 dbs_pyaescrypt_decryptor.py -i web_20250806_120723.zip.aes -w ~/wordlists/rockyou.txt -o web_20250806_120723.zip -t 4 --resume resume.pos
   ```
3. If found: verify and extract:
   ```bash
   file web_20250806_120723.zip
   unzip web_20250806_120723.zip -d extracted_files
   ```

---

## Contributing

Contributions, bug reports, and feature requests are welcome. Please open an issue or submit a PR. Suggested improvements:

- GPU-accelerated cracking backend (if a compatible format can be supported).
- More robust resume state (byte-offset based).
- Support for common wordlist transforms (mangling rules).

---

## Acknowledgements

Built for CTF and recovery use-cases. Inspired by common needs when recovering pyAesCrypt-protected backups and capture-the-flag challenges.
