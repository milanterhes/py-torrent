from collections import OrderedDict
import json
import sys

import bencodepy as bencode
import requests
import hashlib

# json.dumps() can't handle bytes, but bencoded "strings" need to be
# bytestrings since they might contain non utf-8 characters.
#
# Let's convert them to strings for printing to the console.
def convert_bytes_recursive(obj):
    """Recursively convert any byte strings to regular strings in the data structure."""
    if isinstance(obj, bytes):
        try:
            return obj.decode()
        except:
            return "unknown"
    
    if isinstance(obj, dict):
        return {
            (key.decode() if isinstance(key, bytes) else key): convert_bytes_recursive(value)
            for key, value in obj.items()
        }
    elif isinstance(obj, list):
        return [convert_bytes_recursive(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_bytes_recursive(item) for item in obj)
    elif isinstance(obj, set):
        return {convert_bytes_recursive(item) for item in obj}
    
    return obj

def chunks(lst, n):
    """Yield successive n-sized chunks from lst."""
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

def main():
    command = sys.argv[1]

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    if command == "decode":
        bencoded_value = sys.argv[2].encode()
        decoded = convert_bytes_recursive(bencode.decode(bencoded_value))
        print(json.dumps(decoded))
    elif command == "info":
        file_path = sys.argv[2]
        with open(file_path, "rb") as torrent_file:
            decoded = bencode.decode(torrent_file.read())
            info = decoded[b'info']
            pieces = info[b'pieces']
            piece_hashes = []
            for piece in chunks(pieces, 20):
                result = ""
                for c in piece:
                    val = hex(c)[2:]
                    result += val if len(val) == 2 else "0" + val
                piece_hashes.append(result)
            print('Tracker URL:', decoded[b'announce'].decode())
            print('Length:', decoded[b'info'][b'length'])
            print('Info Hash:', hashlib.sha1(bencode.bencode(decoded[b'info'])).hexdigest())
            print("Piece Length:", decoded[b'info'][b'piece length'])
            print("Piece Hashes:")
            for piece in piece_hashes:
                print(piece)
    elif command == "peers":
        file_path = sys.argv[2]
        with open(file_path, "rb") as torrent_file:
            decoded = bencode.decode(torrent_file.read())
            url = decoded[b'announce'].decode()
            info = decoded[b'info']
            info_hash = hashlib.sha1(bencode.bencode(decoded[b'info']))
            params = {
                'info_hash': info_hash.digest(),
                'port': 6881,
                'uploaded': 0,
                'downloaded': 0,
                'left': decoded[b'info'][b'length'],
                'compact': 1,
                'peer_id': ''.join(["x" for _ in range(20)])
            }
            r = requests.get(url, params=params)
            response = bencode.decode(r.content)
            peers = chunks(response[b'peers'], 6)
            for p in peers:
                l = [b for b in p]
                port = int.from_bytes(l[-2:], byteorder='big', signed=False)
                ip = ".".join(str(part) for part in l[:-2])
                print("{}:{}".format(ip, port))
    else:
        raise NotImplementedError(f"Unknown command {command}")


if __name__ == "__main__":
    main()
