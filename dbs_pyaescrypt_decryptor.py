#!/usr/bin/env python3
# bruteforce_pyaescrypt.py
# Usage example:
#   python3 bruteforce_pyaescrypt.py -i web_20250806_120723.zip.aes -w /path/to/rockyou.txt -o web.zip -t 4 --resume resume.pos

import pyAesCrypt, argparse, tempfile, os, sys, shutil
from multiprocessing import Pool, Manager, current_process
import time
import signal

BUF_SIZE = 64 * 1024

def try_password(args):
    """
    Worker attempt: try to decrypt with pw; on success move tmp -> out and record password.
    """
    pw, infile, outpath, bufsize, tmpdir, found_flag, found_pw = args
    if found_flag.value:
        return None
    tmpf = None
    try:
        # create a unique temp filename
        tmpf = os.path.join(tmpdir, f"tmp_{current_process().pid}_{int(time.time()*1000000)}.zip")
        # attempt decryption
        pyAesCrypt.decryptFile(infile, tmpf, pw.strip(), bufsize)
        # if decryptFile returns without exception, we succeeded
        # move temp file to outpath atomically (overwrite if exists)
        try:
            shutil.move(tmpf, outpath)
        except Exception:
            # if move fails, try rename or copy
            shutil.copyfile(tmpf, outpath)
            os.remove(tmpf)
        found_flag.value = True
        found_pw['pw'] = pw
        return pw
    except Exception:
        # decryption failed; remove tmp if created
        try:
            if tmpf and os.path.exists(tmpf):
                os.remove(tmpf)
        except Exception:
            pass
        return None

def worker_generator(wordlist_path, infile, outpath, bufsize, tmpdir, found_flag, resume_line=0):
    # yields tuples consumed by Pool.imap_unordered
    with open(wordlist_path, "r", errors="ignore") as f:
        for idx, line in enumerate(f):
            if idx < resume_line:
                continue
            if found_flag.value:
                break
            pw = line.rstrip("\n\r")
            if pw == "":
                continue
            yield (pw, infile, outpath, bufsize, tmpdir, found_flag)

def init_worker():
    # ignore SIGINT in workers so main can handle Ctrl-C cleanly
    signal.signal(signal.SIGINT, signal.SIG_IGN)

def main():
    parser = argparse.ArgumentParser(description="Bruteforce pyAesCrypt .aes file with a wordlist")
    parser.add_argument("-i", "--input", required=True, help="Encrypted .aes input file")
    parser.add_argument("-w", "--wordlist", required=True, help="Wordlist (one password per line)")
    parser.add_argument("-o", "--output", default="out.zip", help="Output filename for decrypted file")
    parser.add_argument("-t", "--threads", type=int, default=1, help="Number of parallel workers")
    parser.add_argument("--bufsize", type=int, default=64*1024, help="pyAesCrypt buffer size")
    parser.add_argument("--resume", default=None, help="Path to resume position file")
    args = parser.parse_args()

    infile = args.input
    wordlist = args.wordlist
    outpath = args.output
    nproc = max(1, args.threads)
    bufsize = args.bufsize

    if not os.path.exists(infile):
        print("Encrypted file not found:", infile); sys.exit(2)
    if not os.path.exists(wordlist):
        print("Wordlist not found:", wordlist); sys.exit(2)

    resume_line = 0
    if args.resume and os.path.exists(args.resume):
        try:
            resume_line = int(open(args.resume).read().strip())
            print("Resuming from line", resume_line)
        except Exception:
            resume_line = 0

    mgr = Manager()
    found_flag = mgr.Value('b', False)
    found_pw = mgr.dict()  # will store {'pw': 'the_password'} when found

    tmpdir = tempfile.mkdtemp(prefix="pyaes_bruteforce_")
    print("Using temporary directory:", tmpdir)
    print("Workers:", nproc)

    pool = None
    processed = resume_line
    try:
        gen = worker_generator(wordlist, infile, outpath, bufsize, tmpdir, found_flag, resume_line=resume_line)
        pool = Pool(processes=nproc, initializer=init_worker)

        chunk_size = 256
        result = None

        # Use imap_unordered over a generator of args
        # We need to feed tuples, not use generator directly with Pool, so make a small wrapper iterator
        def arg_iter():
            with open(wordlist, "r", errors="ignore") as f:
                for idx, line in enumerate(f):
                    if idx < resume_line:
                        continue
                    if found_flag.value:
                        break
                    pw = line.rstrip("\n\r")
                    if pw == "":
                        continue
                    yield (pw, infile, outpath, bufsize, tmpdir, found_flag, found_pw)

        it = arg_iter()
        for res in pool.imap_unordered(try_password, it, chunksize=chunk_size):
            processed += 1
            # update resume file occasionally
            if args.resume and processed % 1000 == 0:
                try:
                    open(args.resume, "w").write(str(processed))
                except Exception:
                    pass
            if res:
                print("[+] Password found (worker):", res)
                result = res
                break
            if found_flag.value:
                # another worker found it; break out
                break

        # Close/terminate pool gracefully
        try:
            pool.terminate()
            pool.join()
        except Exception:
            pass

        # Finalize resume file with processed count
        if args.resume:
            try:
                open(args.resume, "w").write(str(processed))
            except Exception:
                pass

        # If the decryption produced the output file, prefer filesystem evidence
        if os.path.exists(outpath) and os.path.getsize(outpath) > 0:
            print("[+] Output file exists:", outpath)
            if 'pw' in found_pw:
                print("[+] Password (reported by worker):", found_pw['pw'])
            elif result:
                print("[+] Password (main loop):", result)
            else:
                print("[+] Password: unknown (file created by worker) — you can re-run on a small chunk to capture it or inspect temp dir")
            print("[+] You can inspect with: file", outpath, " && unzip -l", outpath)
        else:
            if result:
                print("[+] Decryption succeeded, output written to:", outpath)
            else:
                print("[-] No password found in wordlist (or process stopped).")
    except KeyboardInterrupt:
        print("\n[!] Interrupted by user.")
        if pool:
            pool.terminate()
            pool.join()
    finally:
        # If outpath was produced, keep it; otherwise remove tmpdir
        try:
            if os.path.exists(tmpdir):
                # If outpath exists and is outside tmpdir, it's safe to remove tmpdir
                # but don't remove decrypted outpath.
                shutil.rmtree(tmpdir)
        except Exception:
            pass

if __name__ == "__main__":
    main()
