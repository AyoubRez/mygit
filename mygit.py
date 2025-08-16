#!/usr/bin/env python3
import os, sys, hashlib, json, time

MYGIT_DIR = ".mygit"
OBJECTS_DIR = os.path.join(MYGIT_DIR, "objects")
INDEX_FILE = os.path.join(MYGIT_DIR, "index")
HEAD_FILE = os.path.join(MYGIT_DIR, "HEAD")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def init():
    os.makedirs(OBJECTS_DIR, exist_ok=True)
    with open(INDEX_FILE, "w") as f: json.dump({}, f)
    with open(HEAD_FILE, "w") as f: f.write("")
    print("Initialized empty mygit repository")


def add(filename):
    files_to_add = []

    if filename == ".":  # stage all files
        files_to_add = [f for f in os.listdir(".") if os.path.isfile(f) and f != MYGIT_DIR]
    else:
        if not os.path.exists(filename):
            print(f"error file '{filename}' not found")
            return
        files_to_add = [filename]

    index = json.load(open(INDEX_FILE))

    for f in files_to_add:
        with open(f, "rb") as file_data:
            data = file_data.read()
        blob_hash = sha256(data)
        with open(os.path.join(OBJECTS_DIR, blob_hash), "wb") as obj:
            obj.write(data)
        index[f] = blob_hash
        print(f"Staged {f}")
    with open(INDEX_FILE, "w") as f:
        json.dump(index, f)


def commit(message):
    index = json.load(open(INDEX_FILE))
    if not index:
        print("nothing to commit")
        return
    parent = open(HEAD_FILE).read().strip()
    commit_obj = {
        "message": message,
        "parent": parent,
        "timestamp": time.ctime(),
        "files": index
    }

    commit_data = json.dumps(commit_obj).encode()
    commit_hash = sha256(commit_data)
    with open(os.path.join(OBJECTS_DIR, commit_hash), "wb") as f: f.write(commit_data)
    with open(HEAD_FILE, "w") as f: f.write(commit_hash)
    with open(INDEX_FILE, "w") as f: json.dump({}, f)  # clear staging
    print(f"[{commit_hash[:7]}] committed")


def log():
    commit_hash = open(HEAD_FILE).read().strip()
    while commit_hash:
        commit_data = open(os.path.join(OBJECTS_DIR, commit_hash), "rb").read()
        commit_obj = json.loads(commit_data)
        print(f"commit {commit_hash}\nData: {commit_obj['timestamp']}\n   {commit_obj['message']}\n")
        commit_hash = commit_obj['parent']


def status():
    index = json.load(open(INDEX_FILE)) if os.path.exists(INDEX_FILE) else {}
    head_hash = open(HEAD_FILE).read().strip() if os.path.exists(HEAD_FILE) else ""
    committed_files = {}
    if head_hash:
        commit_data = open(os.path.join(OBJECTS_DIR, head_hash), "rb").read()
        commit_obj = json.loads(commit_data)
        committed_files = commit_obj['files']

    working_files = [f for f in os.listdir(".") if f != MYGIT_DIR]
    staged, modified, untracked = [], [], []
    for f in working_files:
        if os.path.isfile(f):
            with open(f, "rb") as ff: data = ff.read()
            blob_hash = sha256(data)

            if f in index:
                if f not in committed_files:
                    staged.append(f)
                elif index[f] != committed_files.get(f):
                    staged.append(f)
                elif blob_hash != index[f]:
                    modified.append(f)
            else:
                if f not in committed_files:
                    untracked.append(f)
                elif blob_hash != committed_files[f]:
                    modified.append(f)
    print("=== Status ===")
    if staged: print("Staged for commit:",", ".join(staged))
    if modified: print("Modified but not staged:",", ".join(modified))
    if untracked: print("Untracked files:",", ".join(untracked))
    if not (staged or modified or untracked):
        print("Nothing to commit, working tree clean")


def main():
    if len(sys.argv) < 2:
        print("Usage: mygit <command> [args]")
        return

    cmd = sys.argv[1]

    if cmd == "init":
        init()
    elif cmd == "add":
        if len(sys.argv)<3:
            print("Usage: mygit add <file>")
        else:
            add(sys.argv[2])
    elif cmd == "commit":
        if "-m" in sys.argv:
            m_index = sys.argv.index("-m")
            if m_index+1 < len(sys.argv):
                message = sys.argv[m_index+1]
                commit(message)
            else:
                print("Error: commit message missing after -m")
        else:
            print("Usage mygit commit -m \"message\"")
    elif cmd == "log":
        log()
    elif cmd == "status":
        status()
    else:
        print(f"Unknown command : {cmd}")

if __name__ == "__main__":
    main()


